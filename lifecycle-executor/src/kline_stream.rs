// Kline (Candlestick) WebSocket Stream Handler
// Subscribes to Binance kline streams and stores data in Redis
// NO REST API CALLS - Uses WebSocket only (no rate limits)

use futures_util::{SinkExt, StreamExt};
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::sync::Arc;
use tokio::sync::RwLock;
use tokio_tungstenite::{connect_async, tungstenite::protocol::Message};
use tracing::{info, warn, error, debug};

// ============================================================================
// Types
// ============================================================================

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Kline {
    pub symbol: String,
    pub interval: String,
    pub open_time: i64,
    pub open: f64,
    pub high: f64,
    pub low: f64,
    pub close: f64,
    pub volume: f64,
    pub close_time: i64,
    pub quote_volume: f64,
    pub trades: i64,
    pub is_closed: bool,
}

#[derive(Debug, Deserialize)]
struct BinanceKlineEvent {
    #[serde(rename = "e")]
    event_type: String,
    #[serde(rename = "E")]
    event_time: i64,
    #[serde(rename = "s")]
    symbol: String,
    #[serde(rename = "k")]
    kline: BinanceKlineData,
}

#[derive(Debug, Deserialize)]
struct BinanceKlineData {
    #[serde(rename = "t")]
    open_time: i64,
    #[serde(rename = "T")]
    close_time: i64,
    #[serde(rename = "s")]
    symbol: String,
    #[serde(rename = "i")]
    interval: String,
    #[serde(rename = "o")]
    open: String,
    #[serde(rename = "c")]
    close: String,
    #[serde(rename = "h")]
    high: String,
    #[serde(rename = "l")]
    low: String,
    #[serde(rename = "v")]
    volume: String,
    #[serde(rename = "n")]
    trades: i64,
    #[serde(rename = "x")]
    is_closed: bool,
    #[serde(rename = "q")]
    quote_volume: String,
}

// ============================================================================
// Kline Store (In-Memory Cache)
// ============================================================================

pub struct KlineStore {
    // Map: symbol -> interval -> Vec<Kline> (last N candles)
    data: RwLock<HashMap<String, HashMap<String, Vec<Kline>>>>,
    max_candles: usize,
}

impl KlineStore {
    pub fn new(max_candles: usize) -> Self {
        Self {
            data: RwLock::new(HashMap::new()),
            max_candles,
        }
    }

    pub async fn update(&self, kline: Kline) {
        let mut data = self.data.write().await;
        
        let symbol_data = data.entry(kline.symbol.clone()).or_insert_with(HashMap::new);
        let interval_data = symbol_data.entry(kline.interval.clone()).or_insert_with(Vec::new);
        
        // If candle exists (same open_time), update it; otherwise add
        if let Some(existing) = interval_data.iter_mut().find(|k| k.open_time == kline.open_time) {
            *existing = kline;
        } else {
            interval_data.push(kline);
            // Keep only last N candles
            if interval_data.len() > self.max_candles {
                interval_data.remove(0);
            }
        }
    }

    pub async fn get(&self, symbol: &str, interval: &str) -> Option<Vec<Kline>> {
        let data = self.data.read().await;
        data.get(symbol)
            .and_then(|s| s.get(interval))
            .cloned()
    }

    pub async fn get_all_symbols(&self) -> Vec<String> {
        let data = self.data.read().await;
        data.keys().cloned().collect()
    }
}

// ============================================================================
// Kline Stream Manager
// ============================================================================

pub struct KlineStreamManager {
    store: Arc<KlineStore>,
    redis_url: String,
    symbols: Vec<String>,
    intervals: Vec<String>,
}

impl KlineStreamManager {
    pub fn new(
        store: Arc<KlineStore>,
        redis_url: String,
        symbols: Vec<String>,
        intervals: Vec<String>,
    ) -> Self {
        Self {
            store,
            redis_url,
            symbols,
            intervals,
        }
    }

    /// Subscribe to kline streams for all symbols and intervals
    pub async fn start(&self) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
        // Build combined stream URL
        // Format: wss://stream.binance.com:9443/stream?streams=btcusdt@kline_1h/ethusdt@kline_1h
        let streams: Vec<String> = self.symbols.iter()
            .flat_map(|symbol| {
                self.intervals.iter().map(move |interval| {
                    format!("{}@kline_{}", symbol.to_lowercase(), interval)
                })
            })
            .collect();

        if streams.is_empty() {
            warn!("No kline streams to subscribe to");
            return Ok(());
        }

        let stream_param = streams.join("/");
        let ws_url = format!("wss://stream.binance.com:9443/stream?streams={}", stream_param);
        
        info!("📊 Connecting to Binance Kline WebSocket with {} streams", streams.len());

        // Connect to WebSocket
        let (ws_stream, _) = connect_async(&ws_url).await
            .map_err(|e| format!("WebSocket connection failed: {}", e))?;

        info!("✅ Connected to Binance Kline WebSocket");

        let (mut _write, mut read) = ws_stream.split();

        // Connect to Redis for publishing
        let redis_client = redis::Client::open(self.redis_url.clone())?;
        let mut redis_conn = redis_client.get_async_connection().await?;

        // Process messages
        while let Some(msg) = read.next().await {
            match msg {
                Ok(Message::Text(text)) => {
                    self.process_message(&text, &mut redis_conn).await;
                }
                Ok(Message::Ping(data)) => {
                    debug!("Received ping, sending pong");
                    // Pong is handled automatically by tungstenite
                }
                Ok(Message::Close(_)) => {
                    warn!("WebSocket closed by server");
                    break;
                }
                Err(e) => {
                    error!("WebSocket error: {}", e);
                    break;
                }
                _ => {}
            }
        }

        Ok(())
    }

    async fn process_message(&self, text: &str, redis_conn: &mut redis::aio::Connection) {
        // Binance combined stream format: {"stream":"btcusdt@kline_1h","data":{...}}
        #[derive(Deserialize)]
        struct CombinedStream {
            stream: String,
            data: BinanceKlineEvent,
        }

        match serde_json::from_str::<CombinedStream>(text) {
            Ok(combined) => {
                let event = combined.data;
                let kline_data = event.kline;

                let kline = Kline {
                    symbol: kline_data.symbol.clone(),
                    interval: kline_data.interval.clone(),
                    open_time: kline_data.open_time,
                    open: kline_data.open.parse().unwrap_or(0.0),
                    high: kline_data.high.parse().unwrap_or(0.0),
                    low: kline_data.low.parse().unwrap_or(0.0),
                    close: kline_data.close.parse().unwrap_or(0.0),
                    volume: kline_data.volume.parse().unwrap_or(0.0),
                    close_time: kline_data.close_time,
                    quote_volume: kline_data.quote_volume.parse().unwrap_or(0.0),
                    trades: kline_data.trades,
                    is_closed: kline_data.is_closed,
                };

                // Update local store
                self.store.update(kline.clone()).await;

                // Publish to Redis for Python to consume
                let redis_key = format!("kline:{}:{}", kline.symbol, kline.interval);
                let kline_json = serde_json::to_string(&kline).unwrap_or_default();
                
                // Store in Redis hash (symbol:interval -> kline JSON)
                let _: Result<(), _> = redis::cmd("SET")
                    .arg(&redis_key)
                    .arg(&kline_json)
                    .arg("EX")
                    .arg(3600) // 1 hour expiry
                    .query_async(redis_conn)
                    .await;

                // Also publish for real-time subscribers
                if kline.is_closed {
                    let channel = format!("KLINE_CLOSED:{}", kline.symbol);
                    let _: Result<(), _> = redis::cmd("PUBLISH")
                        .arg(&channel)
                        .arg(&kline_json)
                        .query_async(redis_conn)
                        .await;
                    
                    debug!("📊 Kline closed: {} {} @ {}", kline.symbol, kline.interval, kline.close);
                }
            }
            Err(e) => {
                debug!("Failed to parse kline message: {}", e);
            }
        }
    }
}

// ============================================================================
// Historical Kline Loader (One-time REST API call on startup)
// ============================================================================

/// Fetch historical klines from Binance REST API and store in Redis
/// This is called ONCE on startup to populate the cache before WebSocket takes over
pub async fn load_historical_klines(
    store: Arc<KlineStore>,
    redis_url: &str,
    symbols: &[String],
    intervals: &[String],
    limit: usize,
) -> Result<usize, Box<dyn std::error::Error + Send + Sync>> {
    info!("📥 Loading historical klines for {} symbols...", symbols.len());
    
    let redis_client = redis::Client::open(redis_url)?;
    let mut redis_conn = redis_client.get_async_connection().await?;
    let http_client = reqwest::Client::new();
    
    let mut total_loaded = 0;
    
    for symbol in symbols {
        for interval in intervals {
            match fetch_klines_from_api(&http_client, symbol, interval, limit).await {
                Ok(klines) => {
                    let count = klines.len();
                    
                    // Store each kline in local store and Redis
                    for kline in klines {
                        store.update(kline.clone()).await;
                        
                        // Store in Redis as list
                        let redis_key = format!("klines:{}:{}:history", symbol, interval);
                        let kline_json = serde_json::to_string(&kline).unwrap_or_default();
                        
                        let _: Result<(), _> = redis::cmd("RPUSH")
                            .arg(&redis_key)
                            .arg(&kline_json)
                            .query_async(&mut redis_conn)
                            .await;
                    }
                    
                    // Set TTL for the history key (24 hours)
                    let redis_key = format!("klines:{}:{}:history", symbol, interval);
                    let _: Result<(), _> = redis::cmd("EXPIRE")
                        .arg(&redis_key)
                        .arg(86400)
                        .query_async(&mut redis_conn)
                        .await;
                    
                    total_loaded += count;
                    debug!("✅ Loaded {} klines for {}:{}", count, symbol, interval);
                }
                Err(e) => {
                    warn!("⚠️ Failed to load klines for {}:{}: {}", symbol, interval, e);
                }
            }
            
            // Small delay to avoid rate limiting (100ms between requests)
            tokio::time::sleep(tokio::time::Duration::from_millis(100)).await;
        }
    }
    
    info!("📥 Historical kline loading complete: {} total candles", total_loaded);
    Ok(total_loaded)
}

/// Fetch klines from Binance REST API
async fn fetch_klines_from_api(
    client: &reqwest::Client,
    symbol: &str,
    interval: &str,
    limit: usize,
) -> Result<Vec<Kline>, Box<dyn std::error::Error + Send + Sync>> {
    let url = format!(
        "https://api.binance.com/api/v3/klines?symbol={}&interval={}&limit={}",
        symbol.to_uppercase(),
        interval,
        limit
    );
    
    let response = client.get(&url).send().await?;
    let data: Vec<Vec<serde_json::Value>> = response.json().await?;
    
    let klines: Vec<Kline> = data.iter().filter_map(|row| {
        if row.len() < 11 {
            return None;
        }
        
        Some(Kline {
            symbol: symbol.to_uppercase(),
            interval: interval.to_string(),
            open_time: row[0].as_i64().unwrap_or(0),
            open: row[1].as_str().and_then(|s| s.parse().ok()).unwrap_or(0.0),
            high: row[2].as_str().and_then(|s| s.parse().ok()).unwrap_or(0.0),
            low: row[3].as_str().and_then(|s| s.parse().ok()).unwrap_or(0.0),
            close: row[4].as_str().and_then(|s| s.parse().ok()).unwrap_or(0.0),
            volume: row[5].as_str().and_then(|s| s.parse().ok()).unwrap_or(0.0),
            close_time: row[6].as_i64().unwrap_or(0),
            quote_volume: row[7].as_str().and_then(|s| s.parse().ok()).unwrap_or(0.0),
            trades: row[8].as_i64().unwrap_or(0),
            is_closed: true, // Historical candles are always closed
        })
    }).collect();
    
    Ok(klines)
}

// ============================================================================
// Start Kline Stream Task
// ============================================================================

pub async fn start_kline_stream_task(
    store: Arc<KlineStore>,
    redis_url: String,
    symbols: Vec<String>,
) {
    let intervals = vec!["1h".to_string(), "15m".to_string(), "1d".to_string()];
    
    // STEP 1: Load historical data ONCE on startup
    match load_historical_klines(
        store.clone(),
        &redis_url,
        &symbols,
        &intervals,
        100, // Load last 100 candles per symbol/interval
    ).await {
        Ok(count) => {
            info!("✅ Historical klines loaded: {} candles", count);
        }
        Err(e) => {
            error!("❌ Failed to load historical klines: {}", e);
        }
    }
    
    // STEP 2: Start WebSocket for real-time updates
    loop {
        let manager = KlineStreamManager::new(
            store.clone(),
            redis_url.clone(),
            symbols.clone(),
            intervals.clone(),
        );

        match manager.start().await {
            Ok(_) => {
                warn!("Kline stream ended, reconnecting in 5s...");
            }
            Err(e) => {
                error!("Kline stream error: {}, reconnecting in 5s...", e);
            }
        }

        tokio::time::sleep(tokio::time::Duration::from_secs(5)).await;
    }
}
