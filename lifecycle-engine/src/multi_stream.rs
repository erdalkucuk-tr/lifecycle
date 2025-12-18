// ============================================================================
//                    🔄 LIFECYCLE MULTI-SYMBOL WEBSOCKET
//                    Dynamic Symbol Subscription Manager
// ============================================================================
//  Features:
//  - Dynamic symbol addition/removal at runtime
//  - Multiple concurrent WebSocket connections
//  - Automatic reconnection with exponential backoff
//  - Graceful degradation - continues working if some streams fail
//  - Configurable via Redis commands
// ============================================================================

use std::collections::{HashMap, HashSet};
use std::sync::Arc;
use std::time::Duration;
use tokio::sync::{mpsc, RwLock, Mutex};
use tokio::time::{sleep, Instant};
use futures_util::{StreamExt, SinkExt};
use tokio_tungstenite::{connect_async, tungstenite::protocol::Message};
use url::Url;
use serde::{Serialize, Deserialize};
use tracing::{info, error, warn, debug};
use anyhow::{Result, anyhow};

// ============================================================================
// CONSTANTS
// ============================================================================
const BINANCE_WS_BASE: &str = "wss://stream.binance.com:9443";
const MAX_STREAMS_PER_CONNECTION: usize = 200; // Binance limit is 1024, we use 200 for safety
const RECONNECT_BASE_DELAY_MS: u64 = 1000;
const RECONNECT_MAX_DELAY_MS: u64 = 60000;
const HEALTH_CHECK_INTERVAL_MS: u64 = 30000;
const STREAM_TIMEOUT_MS: u64 = 300000; // 5 minutes without data = reconnect

// ============================================================================
// DATA STRUCTURES
// ============================================================================

/// Stream type for subscription
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum StreamType {
    Trade,
    Kline,
    Depth,
    Ticker,
    BookTicker,
    AggTrade,
}

impl StreamType {
    fn to_stream_name(&self, symbol: &str, interval: Option<&str>) -> String {
        let sym = symbol.to_lowercase();
        match self {
            StreamType::Trade => format!("{}@trade", sym),
            StreamType::AggTrade => format!("{}@aggTrade", sym),
            StreamType::Kline => {
                let int = interval.unwrap_or("1m");
                format!("{}@kline_{}", sym, int)
            }
            StreamType::Depth => format!("{}@depth@100ms", sym),
            StreamType::Ticker => format!("{}@ticker", sym),
            StreamType::BookTicker => format!("{}@bookTicker", sym),
        }
    }
}

/// Subscription request
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SubscriptionRequest {
    pub symbol: String,
    pub stream_type: StreamType,
    pub interval: Option<String>,  // For kline streams
}

/// Market tick data (normalized output)
#[derive(Debug, Clone, Serialize)]
pub struct MarketTick {
    #[serde(rename = "type")]
    pub event_type: String,
    pub symbol: String,
    pub price: f64,
    pub quantity: Option<f64>,
    pub price_change_pct: Option<f64>,
    pub high_24h: Option<f64>,
    pub low_24h: Option<f64>,
    pub volume_24h: Option<f64>,
    pub timestamp: i64,
    pub stream: String,
}

/// Connection health status
#[derive(Debug, Clone, Serialize)]
pub struct ConnectionHealth {
    pub connection_id: usize,
    pub streams: Vec<String>,
    pub is_connected: bool,
    pub last_message_at: i64,
    pub reconnect_count: u32,
    pub error: Option<String>,
}

/// Command to control the stream manager
#[derive(Debug)]
pub enum StreamCommand {
    Subscribe(SubscriptionRequest),
    Unsubscribe { symbol: String, stream_type: StreamType },
    HealthCheck,
    Shutdown,
}

// ============================================================================
// INTERNAL STRUCTURES
// ============================================================================

/// Single WebSocket connection state
struct WsConnection {
    id: usize,
    streams: HashSet<String>,
    is_connected: bool,
    last_message: Instant,
    reconnect_count: u32,
    shutdown_tx: Option<mpsc::Sender<()>>,
}

// ============================================================================
// MULTI-SYMBOL STREAM MANAGER
// ============================================================================

/// Manages multiple WebSocket connections for real-time market data
pub struct MultiSymbolStreamManager {
    connections: Arc<RwLock<HashMap<usize, WsConnection>>>,
    active_subscriptions: Arc<RwLock<HashMap<String, usize>>>, // stream -> connection_id
    tick_tx: mpsc::Sender<MarketTick>,
    command_rx: Arc<Mutex<mpsc::Receiver<StreamCommand>>>,
    command_tx: mpsc::Sender<StreamCommand>,
    next_connection_id: Arc<RwLock<usize>>,
    redis_url: String,
    is_running: Arc<RwLock<bool>>,
}

impl MultiSymbolStreamManager {
    /// Create a new stream manager
    pub fn new(redis_url: String, tick_buffer_size: usize) -> (Self, mpsc::Receiver<MarketTick>) {
        let (tick_tx, tick_rx) = mpsc::channel(tick_buffer_size);
        let (command_tx, command_rx) = mpsc::channel(100);
        
        let manager = Self {
            connections: Arc::new(RwLock::new(HashMap::new())),
            active_subscriptions: Arc::new(RwLock::new(HashMap::new())),
            tick_tx,
            command_rx: Arc::new(Mutex::new(command_rx)),
            command_tx,
            next_connection_id: Arc::new(RwLock::new(0)),
            redis_url,
            is_running: Arc::new(RwLock::new(false)),
        };
        
        (manager, tick_rx)
    }
    
    /// Get command sender for external control
    pub fn get_command_sender(&self) -> mpsc::Sender<StreamCommand> {
        self.command_tx.clone()
    }
    
    /// Subscribe to a symbol stream
    pub async fn subscribe(&self, request: SubscriptionRequest) -> Result<()> {
        let stream_name = request.stream_type.to_stream_name(
            &request.symbol, 
            request.interval.as_deref()
        );
        
        // Check if already subscribed
        let subs = self.active_subscriptions.read().await;
        if subs.contains_key(&stream_name) {
            debug!("Already subscribed to {}", stream_name);
            return Ok(());
        }
        drop(subs);
        
        // Find a connection with capacity or create new one
        let conn_id = self.find_or_create_connection().await?;
        
        // Add stream to connection
        let mut conns = self.connections.write().await;
        if let Some(conn) = conns.get_mut(&conn_id) {
            conn.streams.insert(stream_name.clone());
        }
        drop(conns);
        
        // Update subscription mapping
        let mut subs = self.active_subscriptions.write().await;
        subs.insert(stream_name.clone(), conn_id);
        
        info!("📡 Subscribed to {} on connection {}", stream_name, conn_id);
        Ok(())
    }
    
    /// Unsubscribe from a stream
    pub async fn unsubscribe(&self, symbol: &str, stream_type: &StreamType) -> Result<()> {
        let stream_name = stream_type.to_stream_name(symbol, None);
        
        let mut subs = self.active_subscriptions.write().await;
        if let Some(conn_id) = subs.remove(&stream_name) {
            let mut conns = self.connections.write().await;
            if let Some(conn) = conns.get_mut(&conn_id) {
                conn.streams.remove(&stream_name);
            }
            info!("🔌 Unsubscribed from {}", stream_name);
        }
        
        Ok(())
    }
    
    /// Find a connection with capacity or create a new one
    async fn find_or_create_connection(&self) -> Result<usize> {
        let conns = self.connections.read().await;
        
        // Find existing connection with capacity
        for (id, conn) in conns.iter() {
            if conn.streams.len() < MAX_STREAMS_PER_CONNECTION {
                return Ok(*id);
            }
        }
        drop(conns);
        
        // Create new connection
        let mut next_id = self.next_connection_id.write().await;
        let id = *next_id;
        *next_id += 1;
        drop(next_id);
        
        let (shutdown_tx, _) = mpsc::channel(1);
        
        let conn = WsConnection {
            id,
            streams: HashSet::new(),
            is_connected: false,
            last_message: Instant::now(),
            reconnect_count: 0,
            shutdown_tx: Some(shutdown_tx),
        };
        
        let mut conns = self.connections.write().await;
        conns.insert(id, conn);
        
        info!("🆕 Created new WebSocket connection {}", id);
        Ok(id)
    }
    
    /// Start all stream connections
    pub async fn start(&self, initial_symbols: Vec<String>) -> Result<()> {
        let mut running = self.is_running.write().await;
        if *running {
            return Err(anyhow!("Stream manager already running"));
        }
        *running = true;
        drop(running);
        
        info!("🚀 Starting Multi-Symbol Stream Manager");
        info!("   Initial symbols: {:?}", initial_symbols);
        
        // Subscribe to initial symbols
        for symbol in initial_symbols {
            self.subscribe(SubscriptionRequest {
                symbol,
                stream_type: StreamType::Trade,
                interval: None,
            }).await?;
        }
        
        // Start connection workers
        self.spawn_connection_workers().await?;
        
        // Start command processor
        self.spawn_command_processor().await;
        
        // Start health checker
        self.spawn_health_checker().await;
        
        Ok(())
    }
    
    /// Spawn workers for each connection
    async fn spawn_connection_workers(&self) -> Result<()> {
        let conns = self.connections.read().await;
        
        for (id, _) in conns.iter() {
            self.spawn_single_connection_worker(*id).await;
        }
        
        Ok(())
    }
    
    /// Spawn a worker for a single connection
    async fn spawn_single_connection_worker(&self, conn_id: usize) {
        let connections = self.connections.clone();
        let active_subs = self.active_subscriptions.clone();
        let tick_tx = self.tick_tx.clone();
        let is_running = self.is_running.clone();
        
        tokio::spawn(async move {
            loop {
                // Check if manager is still running
                if !*is_running.read().await {
                    break;
                }
                
                // Get streams for this connection
                let streams: Vec<String> = {
                    let conns = connections.read().await;
                    match conns.get(&conn_id) {
                        Some(conn) => conn.streams.iter().cloned().collect(),
                        None => break, // Connection removed
                    }
                };
                
                if streams.is_empty() {
                    // No streams, wait and check again
                    sleep(Duration::from_secs(1)).await;
                    continue;
                }
                
                // Build WebSocket URL
                let streams_param = streams.join("/");
                let ws_url = format!("{}/stream?streams={}", BINANCE_WS_BASE, streams_param);
                
                info!("🔗 Connection {} connecting to {} streams", conn_id, streams.len());
                
                match Self::run_connection(
                    conn_id,
                    &ws_url,
                    connections.clone(),
                    tick_tx.clone(),
                ).await {
                    Ok(_) => {
                        info!("Connection {} closed normally", conn_id);
                    }
                    Err(e) => {
                        error!("Connection {} error: {}", conn_id, e);
                    }
                }
                
                // Update reconnect count
                {
                    let mut conns = connections.write().await;
                    if let Some(conn) = conns.get_mut(&conn_id) {
                        conn.is_connected = false;
                        conn.reconnect_count += 1;
                        
                        // Calculate exponential backoff
                        let delay = std::cmp::min(
                            RECONNECT_BASE_DELAY_MS * 2u64.pow(conn.reconnect_count),
                            RECONNECT_MAX_DELAY_MS
                        );
                        
                        warn!("⏳ Connection {} reconnecting in {}ms (attempt {})", 
                              conn_id, delay, conn.reconnect_count);
                        
                        drop(conns);
                        sleep(Duration::from_millis(delay)).await;
                    }
                }
            }
        });
    }
    
    /// Run a single WebSocket connection
    async fn run_connection(
        conn_id: usize,
        ws_url: &str,
        connections: Arc<RwLock<HashMap<usize, WsConnection>>>,
        tick_tx: mpsc::Sender<MarketTick>,
    ) -> Result<()> {
        let url = Url::parse(ws_url)?;
        let (ws_stream, _) = connect_async(url).await?;
        
        // Mark as connected
        {
            let mut conns = connections.write().await;
            if let Some(conn) = conns.get_mut(&conn_id) {
                conn.is_connected = true;
                conn.reconnect_count = 0;
            }
        }
        
        info!("✅ Connection {} established", conn_id);
        
        let (_, mut read) = ws_stream.split();
        
        while let Some(msg) = read.next().await {
            match msg {
                Ok(Message::Text(text)) => {
                    // Update last message time
                    {
                        let mut conns = connections.write().await;
                        if let Some(conn) = conns.get_mut(&conn_id) {
                            conn.last_message = Instant::now();
                        }
                    }
                    
                    // Parse and forward tick
                    if let Some(tick) = Self::parse_message(&text) {
                        if tick_tx.send(tick).await.is_err() {
                            warn!("Tick receiver dropped");
                            break;
                        }
                    }
                }
                Ok(Message::Ping(data)) => {
                    debug!("Received ping on connection {}", conn_id);
                }
                Ok(Message::Pong(_)) => {}
                Ok(Message::Close(_)) => {
                    warn!("Connection {} closed by server", conn_id);
                    break;
                }
                Err(e) => {
                    error!("Connection {} WebSocket error: {}", conn_id, e);
                    break;
                }
                _ => {}
            }
        }
        
        Ok(())
    }
    
    /// Parse incoming WebSocket message to MarketTick
    fn parse_message(text: &str) -> Option<MarketTick> {
        // Combined stream format: {"stream":"btcusdt@trade","data":{...}}
        #[derive(Deserialize)]
        struct CombinedMessage {
            stream: String,
            data: serde_json::Value,
        }
        
        let combined: CombinedMessage = serde_json::from_str(text).ok()?;
        
        // Extract based on stream type
        if combined.stream.contains("@trade") {
            #[derive(Deserialize)]
            struct TradeData {
                #[serde(rename = "s")]
                symbol: String,
                #[serde(rename = "p")]
                price: String,
                #[serde(rename = "q")]
                quantity: String,
                #[serde(rename = "T")]
                trade_time: i64,
            }
            
            let trade: TradeData = serde_json::from_value(combined.data).ok()?;
            
            Some(MarketTick {
                event_type: "TRADE".to_string(),
                symbol: trade.symbol,
                price: trade.price.parse().ok()?,
                quantity: trade.quantity.parse().ok(),
                price_change_pct: None,
                high_24h: None,
                low_24h: None,
                volume_24h: None,
                timestamp: trade.trade_time,
                stream: combined.stream,
            })
        } else if combined.stream.contains("@ticker") {
            #[derive(Deserialize)]
            struct TickerData {
                #[serde(rename = "s")]
                symbol: String,
                #[serde(rename = "c")]
                price: String,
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
            
            let ticker: TickerData = serde_json::from_value(combined.data).ok()?;
            
            Some(MarketTick {
                event_type: "TICKER".to_string(),
                symbol: ticker.symbol,
                price: ticker.price.parse().ok()?,
                quantity: None,
                price_change_pct: ticker.price_change_pct.parse().ok(),
                high_24h: ticker.high_24h.parse().ok(),
                low_24h: ticker.low_24h.parse().ok(),
                volume_24h: ticker.volume_24h.parse().ok(),
                timestamp: ticker.event_time,
                stream: combined.stream,
            })
        } else {
            // Generic parsing for other stream types
            let symbol = combined.data.get("s")
                .and_then(|v| v.as_str())
                .unwrap_or("UNKNOWN");
            let price = combined.data.get("p")
                .or_else(|| combined.data.get("c"))
                .and_then(|v| v.as_str())
                .and_then(|s| s.parse::<f64>().ok())
                .unwrap_or(0.0);
            let timestamp = combined.data.get("E")
                .or_else(|| combined.data.get("T"))
                .and_then(|v| v.as_i64())
                .unwrap_or(chrono::Utc::now().timestamp_millis());
            
            Some(MarketTick {
                event_type: "DATA".to_string(),
                symbol: symbol.to_string(),
                price,
                quantity: None,
                price_change_pct: None,
                high_24h: None,
                low_24h: None,
                volume_24h: None,
                timestamp,
                stream: combined.stream,
            })
        }
    }
    
    /// Spawn command processor
    async fn spawn_command_processor(&self) {
        let command_rx = self.command_rx.clone();
        let connections = self.connections.clone();
        let active_subs = self.active_subscriptions.clone();
        let is_running = self.is_running.clone();
        
        // Clone self for subscription handling
        let manager_connections = self.connections.clone();
        let manager_subs = self.active_subscriptions.clone();
        let manager_next_id = self.next_connection_id.clone();
        
        tokio::spawn(async move {
            let mut rx = command_rx.lock().await;
            
            while let Some(cmd) = rx.recv().await {
                match cmd {
                    StreamCommand::Subscribe(request) => {
                        let stream_name = request.stream_type.to_stream_name(
                            &request.symbol,
                            request.interval.as_deref()
                        );
                        
                        // Check if already subscribed
                        let subs = manager_subs.read().await;
                        if subs.contains_key(&stream_name) {
                            debug!("Already subscribed to {}", stream_name);
                            continue;
                        }
                        drop(subs);
                        
                        // Find connection with capacity
                        let mut conns = manager_connections.write().await;
                        let mut target_conn_id = None;
                        
                        for (id, conn) in conns.iter() {
                            if conn.streams.len() < MAX_STREAMS_PER_CONNECTION {
                                target_conn_id = Some(*id);
                                break;
                            }
                        }
                        
                        // Create new connection if needed
                        if target_conn_id.is_none() {
                            let mut next_id = manager_next_id.write().await;
                            let id = *next_id;
                            *next_id += 1;
                            
                            let conn = WsConnection {
                                id,
                                streams: HashSet::new(),
                                is_connected: false,
                                last_message: Instant::now(),
                                reconnect_count: 0,
                                shutdown_tx: None,
                            };
                            conns.insert(id, conn);
                            target_conn_id = Some(id);
                            info!("Created new connection {} for subscription", id);
                        }
                        
                        if let Some(conn_id) = target_conn_id {
                            if let Some(conn) = conns.get_mut(&conn_id) {
                                conn.streams.insert(stream_name.clone());
                            }
                            drop(conns);
                            
                            let mut subs = manager_subs.write().await;
                            subs.insert(stream_name.clone(), conn_id);
                            
                            info!("📡 Subscribed to {} on connection {}", stream_name, conn_id);
                        }
                    }
                    StreamCommand::Unsubscribe { symbol, stream_type } => {
                        let stream_name = stream_type.to_stream_name(&symbol, None);
                        
                        let mut subs = manager_subs.write().await;
                        if let Some(conn_id) = subs.remove(&stream_name) {
                            let mut conns = manager_connections.write().await;
                            if let Some(conn) = conns.get_mut(&conn_id) {
                                conn.streams.remove(&stream_name);
                            }
                            info!("🔌 Unsubscribed from {}", stream_name);
                        }
                    }
                    StreamCommand::HealthCheck => {
                        let conns = manager_connections.read().await;
                        for (id, conn) in conns.iter() {
                            let status = if conn.is_connected { "✅" } else { "❌" };
                            info!("{} Connection {}: {} streams, last msg {}s ago", 
                                  status, id, conn.streams.len(),
                                  conn.last_message.elapsed().as_secs());
                        }
                    }
                    StreamCommand::Shutdown => {
                        info!("🛑 Shutting down stream manager");
                        let mut running = is_running.write().await;
                        *running = false;
                        break;
                    }
                }
            }
        });
    }
    
    /// Spawn health checker
    async fn spawn_health_checker(&self) {
        let connections = self.connections.clone();
        let is_running = self.is_running.clone();
        
        tokio::spawn(async move {
            loop {
                sleep(Duration::from_millis(HEALTH_CHECK_INTERVAL_MS)).await;
                
                if !*is_running.read().await {
                    break;
                }
                
                let conns = connections.read().await;
                let mut stale_count = 0;
                
                for (id, conn) in conns.iter() {
                    let elapsed = conn.last_message.elapsed().as_millis() as u64;
                    if elapsed > STREAM_TIMEOUT_MS && conn.is_connected {
                        warn!("⚠️ Connection {} appears stale ({} ms since last message)", 
                              id, elapsed);
                        stale_count += 1;
                    }
                }
                
                if stale_count > 0 {
                    warn!("Health check: {} stale connections detected", stale_count);
                }
            }
        });
    }
    
    /// Get health status of all connections
    pub async fn get_health(&self) -> Vec<ConnectionHealth> {
        let conns = self.connections.read().await;
        let mut health = Vec::new();
        
        for (id, conn) in conns.iter() {
            health.push(ConnectionHealth {
                connection_id: *id,
                streams: conn.streams.iter().cloned().collect(),
                is_connected: conn.is_connected,
                last_message_at: (Instant::now() - conn.last_message).as_secs() as i64,
                reconnect_count: conn.reconnect_count,
                error: None,
            });
        }
        
        health
    }
    
    /// Shutdown the stream manager
    pub async fn shutdown(&self) {
        let _ = self.command_tx.send(StreamCommand::Shutdown).await;
    }
}

// ============================================================================
// HELPER FUNCTIONS
// ============================================================================

/// Create default symbol list
pub fn default_symbols() -> Vec<String> {
    vec![
        "BTCUSDT".to_string(),
        "ETHUSDT".to_string(),
        "SOLUSDT".to_string(),
        "BNBUSDT".to_string(),
        "XRPUSDT".to_string(),
        "DOGEUSDT".to_string(),
    ]
}

/// Parse symbols from environment or config
pub fn parse_symbols_from_env() -> Vec<String> {
    std::env::var("TRADING_SYMBOLS")
        .map(|s| s.split(',').map(|sym| sym.trim().to_uppercase()).collect())
        .unwrap_or_else(|_| default_symbols())
}

// ============================================================================
// TESTS
// ============================================================================

#[cfg(test)]
mod tests {
    use super::*;
    
    #[test]
    fn test_stream_name_generation() {
        assert_eq!(
            StreamType::Trade.to_stream_name("BTCUSDT", None),
            "btcusdt@trade"
        );
        assert_eq!(
            StreamType::Kline.to_stream_name("ETHUSDT", Some("1h")),
            "ethusdt@kline_1h"
        );
        assert_eq!(
            StreamType::Ticker.to_stream_name("SOLUSDT", None),
            "solusdt@ticker"
        );
    }
    
    #[test]
    fn test_parse_trade_message() {
        let msg = r#"{"stream":"btcusdt@trade","data":{"s":"BTCUSDT","p":"50000.00","q":"0.1","T":1699999999999,"m":false}}"#;
        let tick = MultiSymbolStreamManager::parse_message(msg).unwrap();
        
        assert_eq!(tick.symbol, "BTCUSDT");
        assert_eq!(tick.price, 50000.0);
        assert_eq!(tick.event_type, "TRADE");
    }
}
