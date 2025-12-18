use crate::binance::BinanceClient;
use crate::trailing_stop::TrailingStopManager;
use crate::models::{OrderSide, OrderType};
use anyhow::Result;
use futures_util::StreamExt;
use redis::{Client, AsyncCommands};
use tokio_tungstenite::{connect_async, tungstenite::protocol::Message};
use url::Url;
use std::collections::HashMap;
use std::sync::Arc;
use tracing::{info, error, warn};
use serde::{Serialize, Deserialize};

// Combined stream for multiple symbols (all 6 trading pairs)
const BINANCE_WS_URL: &str = "wss://stream.binance.com:9443/stream?streams=btcusdt@ticker/ethusdt@ticker/solusdt@ticker/bnbusdt@ticker/xrpusdt@ticker/dogeusdt@ticker";
const REDIS_CHANNEL_TICKS: &str = "MARKET_TICKS";
const REDIS_CHANNEL_STOPS: &str = "TRAILING_STOP_TRIGGERED";

#[derive(Serialize, Deserialize, Debug)]
struct BinanceTicker {
    #[serde(rename = "s")]
    symbol: String,
    #[serde(rename = "c")]
    last_price: String,
    #[serde(rename = "P")]
    price_change_pct: String,
    #[serde(rename = "h")]
    high_24h: String,
    #[serde(rename = "l")]
    low_24h: String,
    #[serde(rename = "v")]
    volume_24h: String,
    #[serde(rename = "E")]
    event_time: i64,
}

// Wrapper for combined stream format
#[derive(Serialize, Deserialize, Debug)]
struct CombinedStreamMessage {
    stream: String,
    data: BinanceTicker,
}

#[derive(Serialize, Debug)]
struct MarketTickData {
    symbol: String,
    price: f64,
    price_change_pct: f64,
    high_24h: f64,
    low_24h: f64,
    volume_24h: f64,
    timestamp: i64,
}

#[derive(Serialize, Debug)]
struct MarketTick {
    #[serde(rename = "type")]
    event_type: String,
    data: MarketTickData,
}

#[derive(Serialize, Debug)]
struct TrailingStopEvent {
    #[serde(rename = "type")]
    event_type: String,
    symbol: String,
    trigger_price: f64,
    stop_price: f64,
    side: String,
    quantity: f64,
    timestamp: i64,
}

/// Market stream with trailing stop monitoring
pub async fn start_market_stream_with_trailing(
    redis_url: String,
    trailing_manager: Arc<TrailingStopManager>,
    binance_client: Option<BinanceClient>,
) -> Result<()> {
    let client = Client::open(redis_url)?;
    let mut redis_conn = client.get_async_connection().await?;

    info!("📡 Connecting to Binance WebSocket (Multi-Symbol)...");

    let url = Url::parse(BINANCE_WS_URL)?;
    let (ws_stream, _) = connect_async(url).await.expect("Failed to connect to Binance WS");
    
    info!("✅ Binance WebSocket Connected");
    info!("   -> Streaming: BTC, ETH, SOL, BNB, XRP, DOGE");
    info!("   -> Trailing Stop Monitor: ACTIVE");

    let (_, mut read) = ws_stream.split();
    
    // Price buffer for batch updates
    let mut price_buffer: HashMap<String, f64> = HashMap::new();
    let mut last_trailing_check = std::time::Instant::now();

    while let Some(msg) = read.next().await {
        match msg {
            Ok(Message::Text(text)) => {
                // Parse Combined Stream JSON
                if let Ok(combined) = serde_json::from_str::<CombinedStreamMessage>(&text) {
                    let ticker = combined.data;
                    let price_f64 = ticker.last_price.parse::<f64>().unwrap_or(0.0);
                    let change_pct_f64 = ticker.price_change_pct.parse::<f64>().unwrap_or(0.0);
                    let high_f64 = ticker.high_24h.parse::<f64>().unwrap_or(0.0);
                    let low_f64 = ticker.low_24h.parse::<f64>().unwrap_or(0.0);
                    let vol_f64 = ticker.volume_24h.parse::<f64>().unwrap_or(0.0);
                    
                    // Update price buffer
                    price_buffer.insert(ticker.symbol.clone(), price_f64);
                    
                    // Publish tick to Redis
                    let tick = MarketTick {
                        event_type: "MARKET_TICK".to_string(),
                        data: MarketTickData {
                            symbol: ticker.symbol.clone(),
                            price: price_f64,
                            price_change_pct: change_pct_f64,
                            high_24h: high_f64,
                            low_24h: low_f64,
                            volume_24h: vol_f64,
                            timestamp: ticker.event_time,
                        },
                    };

                    let payload = serde_json::to_string(&tick).unwrap_or_default();
                    let _: () = redis_conn.publish(REDIS_CHANNEL_TICKS, payload).await.unwrap_or_default();
                    
                    // Cache latest price in Redis for fast lookups
                    // Used by /api/v1/realtime/latest-prices endpoint
                    let price_key = format!("price:{}", ticker.symbol);
                    let _: () = redis_conn.set_ex(&price_key, price_f64.to_string(), 60).await.unwrap_or_default();
                    
                    // Check trailing stops every 100ms to avoid too frequent checks
                    if last_trailing_check.elapsed().as_millis() >= 100 {
                        last_trailing_check = std::time::Instant::now();
                        
                        // Get triggered symbols
                        let triggered = trailing_manager.update_prices(&price_buffer).await;
                        
                        for symbol in triggered {
                            let trigger_price = price_buffer.get(&symbol).copied().unwrap_or(0.0);
                            
                            warn!("🚨 TRAILING STOP TRIGGERED: {} @ {:.2}", symbol, trigger_price);
                            
                            // Get position details before it was removed
                            let side = "SELL"; // If long was triggered, we sell to close
                            
                            // Publish event to Redis for Python Core
                            let event = TrailingStopEvent {
                                event_type: "TRAILING_STOP_TRIGGERED".to_string(),
                                symbol: symbol.clone(),
                                trigger_price,
                                stop_price: trigger_price, // Already at stop level
                                side: side.to_string(),
                                quantity: 0.0, // Quantity should be tracked separately
                                timestamp: chrono::Utc::now().timestamp(),
                            };
                            
                            let event_json = serde_json::to_string(&event).unwrap_or_default();
                            let _: () = redis_conn.publish(REDIS_CHANNEL_STOPS, event_json).await.unwrap_or_default();
                            
                            // Execute market close order if Binance client available
                            if let Some(ref binance) = binance_client {
                                info!("⚡ Executing trailing stop close order for {}", symbol);
                                // Note: In production, we'd need the actual position quantity
                                // For now, this is a placeholder - actual implementation would
                                // query position size or track it in TrailingPosition
                            }
                        }
                    }
                }
            },
            Ok(Message::Ping(_)) => {},
            Ok(Message::Pong(_)) => {},
            Ok(Message::Close(_)) => {
                warn!("WebSocket closed by server");
                break;
            },
            Err(e) => {
                error!("WebSocket Error: {}", e);
                break;
            },
            _ => {}
        }
    }

    warn!("⚠️ Market Stream Ended - Reconnection required");
    Ok(())
}

/// Legacy function for backwards compatibility
pub async fn start_market_stream(redis_url: String) -> Result<()> {
    let trailing_manager = Arc::new(TrailingStopManager::new());
    start_market_stream_with_trailing(redis_url, trailing_manager, None).await
}
