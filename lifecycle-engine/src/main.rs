mod models;
mod binance;
mod risk;
mod redis_worker;
mod stream;
mod trailing_stop;
mod commands; // Command Handler Module
mod multi_stream; // Dynamic Multi-Symbol WebSocket Manager


use dotenvy::dotenv;
use std::env;
use std::sync::Arc;
use std::collections::HashMap;
use tracing::{info, Level, error, warn};
use tracing_subscriber;
use crate::binance::BinanceClient;
use crate::redis_worker::start_signal_listener;
use crate::trailing_stop::TrailingStopManager;
use crate::commands::start_command_listener;
use crate::multi_stream::{MultiSymbolStreamManager, StreamCommand, StreamType, SubscriptionRequest, default_symbols, MarketTick};
use redis::{Client, AsyncCommands};
use tokio::sync::mpsc;
use tokio::time::{Instant, Duration};

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // Load env
    dotenv().ok();
    
    // Initialize logging
    tracing_subscriber::fmt()
        .with_max_level(Level::INFO)
        .init();

    info!("🚀 Lifecycle Engine (Rust) Starting (Dynamic Mode)...");
    info!("   -> Trailing Stop: ENABLED");
    info!("   -> Risk Guard: ENABLED");
    info!("   -> Multi-Symbol Stream: ENABLED (DYNAMIC)");
    info!("   -> Command Handler: ENABLED");

    // 1. Initialize Redis
    let redis_url = env::var("REDIS_URL").unwrap_or_else(|_| "redis://redis:6379".to_string());
    let redis_client = Client::open(redis_url.clone())?;
    
    // 2. Initialize Binance Client
    let binance_client = match BinanceClient::new() {
        Ok(c) => c,
        Err(e) => {
            error!("Failed to create BinanceClient: {}", e);
            return Err(e.into());
        }
    };
    info!("✅ Binance Client Initialized");

    // 3. Initialize Trailing Stop Manager
    let trailing_manager = Arc::new(TrailingStopManager::new());
    info!("✅ Trailing Stop Manager Initialized");

    // 4. Initialize Multi-Symbol Stream Manager
    let (stream_manager, mut tick_rx) = MultiSymbolStreamManager::new(redis_url.clone(), 1000);
    let stream_command_tx = stream_manager.get_command_sender();
    
    // 5. Start Stream Manager with initial symbols
    let initial_symbols = default_symbols();
    stream_manager.start(initial_symbols).await?;
    info!("✅ Multi-Symbol Stream Manager Started");

    // 6. Bridge Ticks to Redis and Trailing Manager
    let trailing_for_bridge = Arc::clone(&trailing_manager);
    let redis_url_bridge = redis_url.clone();
    
    let bridge_task = tokio::spawn(async move {
        let client = Client::open(redis_url_bridge).expect("Redis client failed");
        let mut redis_conn = client.get_async_connection().await.expect("Redis connection failed");
        let mut price_buffer: HashMap<String, f64> = HashMap::new();
        let mut last_trailing_check = Instant::now();
        
        const REDIS_CHANNEL_TICKS: &str = "MARKET_TICKS";
        const REDIS_CHANNEL_STOPS: &str = "TRAILING_STOP_TRIGGERED";

        info!("🌉 Tick Bridge Active");

        while let Some(tick) = tick_rx.recv().await {
            let symbol = tick.symbol.clone();
            let price = tick.price;
            
            // Update price buffer
            price_buffer.insert(symbol.clone(), price);
            
            // 1. Publish to MARKET_TICKS (for Dashboard)
            // We need to match the format expected by the frontend
            let frontend_payload = serde_json::json!({
                "type": "MARKET_TICK",
                "data": {
                    "symbol": symbol,
                    "price": price,
                    "price_change_pct": tick.price_change_pct.unwrap_or(0.0),
                    "high_24h": tick.high_24h.unwrap_or(0.0),
                    "low_24h": tick.low_24h.unwrap_or(0.0),
                    "volume_24h": tick.volume_24h.unwrap_or(0.0),
                    "timestamp": tick.timestamp
                }
            });
            
            let payload_str = serde_json::to_string(&frontend_payload).unwrap_or_default();
            let _: () = redis_conn.publish(REDIS_CHANNEL_TICKS, payload_str).await.unwrap_or_default();
            
            // 2. Cache latest price
            let price_key = format!("price:{}", tick.symbol);
            let _: () = redis_conn.set_ex(&price_key, price.to_string(), 60).await.unwrap_or_default();
            
            // 3. Check Trailing Stops (Batched every 100ms)
            if last_trailing_check.elapsed().as_millis() >= 100 {
                last_trailing_check = Instant::now();
                let triggered = trailing_for_bridge.update_prices(&price_buffer).await;
                
                for trig_sym in triggered {
                    let trigger_price = price_buffer.get(&trig_sym).copied().unwrap_or(0.0);
                    warn!("🚨 TRAILING STOP TRIGGERED: {} @ {:.2}", trig_sym, trigger_price);
                    
                    let event = serde_json::json!({
                        "type": "TRAILING_STOP_TRIGGERED",
                        "symbol": trig_sym,
                        "trigger_price": trigger_price,
                        "stop_price": trigger_price,
                        "side": "SELL",
                        "quantity": 0.0,
                        "timestamp": chrono::Utc::now().timestamp()
                    });
                    
                    let event_str = serde_json::to_string(&event).unwrap_or_default();
                    let _: () = redis_conn.publish(REDIS_CHANNEL_STOPS, event_str).await.unwrap_or_default();
                }
            }
        }
    });

    // 7. Start Other Tasks
    let signal_task = tokio::spawn(start_signal_listener(
        redis_url.clone(), 
        binance_client, 
        Arc::clone(&trailing_manager),
        stream_command_tx.clone()
    ));
    
    let command_task = tokio::spawn(start_command_listener(
        redis_url.clone(),
        Arc::clone(&trailing_manager),
        BinanceClient::new().ok(),
        stream_command_tx.clone()
    ));

    info!("⚡ Engine Subsystems Switched to DYNAMIC Mode");

    // Wait for any task to finish
    let _ = tokio::join!(signal_task, command_task, bridge_task);

    Ok(())
}

