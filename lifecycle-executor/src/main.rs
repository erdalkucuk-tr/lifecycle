use axum::{
    extract::{Json, State},
    http::StatusCode,
    response::IntoResponse,
    routing::{get, post},
    Router,
};
use serde::{Deserialize, Serialize};
use rust_decimal::Decimal;
use std::sync::Arc;
use tokio::sync::RwLock;
use tracing::{info, warn, error};
use tracing_subscriber::{layer::SubscriberExt, util::SubscriberInitExt};
use uuid::Uuid;
use chrono::{DateTime, Utc};

mod exchange;
mod orderbook;
mod executor;
mod redis_pubsub;
mod kline_stream;

use exchange::BinanceClient;
use redis_pubsub::{RedisPublisher, health_broadcast_task};
use kline_stream::{KlineStore, start_kline_stream_task};

// ============================================================================
// Types
// ============================================================================

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct OrderRequest {
    pub symbol: String,
    pub side: OrderSide,
    pub order_type: OrderType,
    pub quantity: Decimal,
    pub price: Option<Decimal>,
    pub client_order_id: Option<String>,
    pub api_key: Option<String>,
    pub api_secret: Option<String>,
    pub use_testnet: Option<bool>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "UPPERCASE")]
pub enum OrderSide {
    Buy,
    Sell,
}

impl std::fmt::Display for OrderSide {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            OrderSide::Buy => write!(f, "BUY"),
            OrderSide::Sell => write!(f, "SELL"),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "UPPERCASE")]
pub enum OrderType {
    Market,
    Limit,
    StopLoss,
    TakeProfit,
}

impl std::fmt::Display for OrderType {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            OrderType::Market => write!(f, "MARKET"),
            OrderType::Limit => write!(f, "LIMIT"),
            OrderType::StopLoss => write!(f, "STOP_LOSS"),
            OrderType::TakeProfit => write!(f, "TAKE_PROFIT"),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct OrderResponse {
    pub order_id: String,
    pub client_order_id: String,
    pub symbol: String,
    pub side: OrderSide,
    pub order_type: OrderType,
    pub quantity: Decimal,
    pub price: Option<Decimal>,
    pub status: OrderStatus,
    pub created_at: DateTime<Utc>,
    pub executed_qty: Decimal,
    pub avg_price: Option<Decimal>,
    pub latency_ms: u64,
    pub execution_mode: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "UPPERCASE")]
pub enum OrderStatus {
    New,
    PartiallyFilled,
    Filled,
    Canceled,
    Rejected,
    Expired,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HealthResponse {
    pub status: String,
    pub version: String,
    pub uptime_seconds: u64,
    pub orders_processed: u64,
    pub avg_latency_ms: f64,
    pub redis_connected: bool,
}

// ============================================================================
// Application State
// ============================================================================

pub struct AppState {
    pub start_time: std::time::Instant,
    pub orders_processed: RwLock<u64>,
    pub total_latency_ms: RwLock<u64>,
    pub redis_publisher: Option<Arc<RedisPublisher>>,
}

impl AppState {
    pub fn new(redis_publisher: Option<Arc<RedisPublisher>>) -> Self {
        Self {
            start_time: std::time::Instant::now(),
            orders_processed: RwLock::new(0),
            total_latency_ms: RwLock::new(0),
            redis_publisher,
        }
    }

    pub async fn record_order(&self, latency_ms: u64) {
        let mut processed = self.orders_processed.write().await;
        let mut total_latency = self.total_latency_ms.write().await;
        *processed += 1;
        *total_latency += latency_ms;
    }

    pub async fn get_stats(&self) -> (u64, f64) {
        let processed = *self.orders_processed.read().await;
        let total_latency = *self.total_latency_ms.read().await;
        let avg = if processed > 0 {
            total_latency as f64 / processed as f64
        } else {
            0.0
        };
        (processed, avg)
    }
}

// ============================================================================
// Handlers
// ============================================================================

async fn health_check(State(state): State<Arc<AppState>>) -> impl IntoResponse {
    let (orders_processed, avg_latency_ms) = state.get_stats().await;
    
    Json(HealthResponse {
        status: "healthy".to_string(),
        version: env!("CARGO_PKG_VERSION").to_string(),
        uptime_seconds: state.start_time.elapsed().as_secs(),
        orders_processed,
        avg_latency_ms,
        redis_connected: state.redis_publisher.is_some(),
    })
}

async fn execute_order(
    State(state): State<Arc<AppState>>,
    Json(request): Json<OrderRequest>,
) -> Result<impl IntoResponse, (StatusCode, String)> {
    let start = std::time::Instant::now();
    
    info!(
        symbol = %request.symbol,
        side = ?request.side,
        order_type = ?request.order_type,
        quantity = %request.quantity,
        "Executing order"
    );

    // Generate order IDs
    let order_id = Uuid::new_v4().to_string();
    let client_order_id = request.client_order_id
        .clone()
        .unwrap_or_else(|| Uuid::new_v4().to_string());

    // Determine execution mode
    let execution_mode: String;
    let (final_status, executed_qty, avg_price): (OrderStatus, Decimal, Option<Decimal>);

    // Try real Binance execution if API keys provided
    if let (Some(api_key), Some(api_secret)) = (&request.api_key, &request.api_secret) {
        let use_testnet = request.use_testnet.unwrap_or(false);
        let client = BinanceClient::new(api_key.clone(), api_secret.clone(), use_testnet);
        
        let side_str = request.side.to_string();
        let order_type_str = request.order_type.to_string();
        
        match client.place_order(
            &request.symbol,
            &side_str,
            &order_type_str,
            request.quantity,
            request.price,
        ).await {
            Ok(result) => {
                execution_mode = if use_testnet { "BINANCE_TESTNET".to_string() } else { "BINANCE_LIVE".to_string() };
                final_status = match result.status.as_str() {
                    "FILLED" => OrderStatus::Filled,
                    "PARTIALLY_FILLED" => OrderStatus::PartiallyFilled,
                    "NEW" => OrderStatus::New,
                    "CANCELED" => OrderStatus::Canceled,
                    _ => OrderStatus::New,
                };
                executed_qty = result.executed_qty;
                avg_price = if result.executed_qty > Decimal::ZERO && result.cumulative_quote_qty > Decimal::ZERO {
                    Some(result.cumulative_quote_qty / result.executed_qty)
                } else {
                    request.price
                };
                
                info!(
                    binance_order_id = result.order_id,
                    status = %result.status,
                    "Binance order executed"
                );
            }
            Err(e) => {
                error!(error = %e, "Binance order failed");
                
                // Publish failure to Redis
                if let Some(ref publisher) = state.redis_publisher {
                    let _ = publisher.publish_order_failed(
                        &request.symbol,
                        &request.side.to_string(),
                        &e.to_string(),
                    ).await;
                }
                
                return Err((StatusCode::BAD_REQUEST, e.to_string()));
            }
        }
    } else {
        // Simulation mode (no API keys)
        execution_mode = "SIMULATION".to_string();
        final_status = OrderStatus::Filled;
        executed_qty = request.quantity;
        avg_price = request.price;
        
        info!("Simulated order execution (no API keys provided)");
    }

    let latency_ms = start.elapsed().as_millis() as u64;

    let response = OrderResponse {
        order_id: order_id.clone(),
        client_order_id: client_order_id.clone(),
        symbol: request.symbol.clone(),
        side: request.side.clone(),
        order_type: request.order_type.clone(),
        quantity: request.quantity,
        price: request.price,
        status: final_status,
        created_at: Utc::now(),
        executed_qty,
        avg_price,
        latency_ms,
        execution_mode: execution_mode.clone(),
    };

    // Record metrics
    state.record_order(latency_ms).await;

    // Publish to Redis
    if let Some(ref publisher) = state.redis_publisher {
        let _ = publisher.publish_order_executed(
            &order_id,
            &request.symbol,
            &request.side.to_string(),
            &request.quantity.to_string(),
            avg_price.as_ref().map(|p| p.to_string()).as_deref(),
            &executed_qty.to_string(),
            &response.status.to_string(),
            latency_ms,
        ).await;
    }

    info!(
        order_id = %response.order_id,
        latency_ms = latency_ms,
        mode = %execution_mode,
        "Order executed"
    );

    Ok((StatusCode::CREATED, Json(response)))
}

impl std::fmt::Display for OrderStatus {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            OrderStatus::New => write!(f, "NEW"),
            OrderStatus::PartiallyFilled => write!(f, "PARTIALLY_FILLED"),
            OrderStatus::Filled => write!(f, "FILLED"),
            OrderStatus::Canceled => write!(f, "CANCELED"),
            OrderStatus::Rejected => write!(f, "REJECTED"),
            OrderStatus::Expired => write!(f, "EXPIRED"),
        }
    }
}

async fn cancel_order(
    State(state): State<Arc<AppState>>,
    Json(cancel_req): Json<CancelOrderRequest>,
) -> Result<impl IntoResponse, (StatusCode, String)> {
    info!(order_id = %cancel_req.order_id, symbol = %cancel_req.symbol, "Canceling order");
    
    // Try real cancel if API keys provided
    if let (Some(api_key), Some(api_secret)) = (&cancel_req.api_key, &cancel_req.api_secret) {
        let use_testnet = cancel_req.use_testnet.unwrap_or(false);
        let client = BinanceClient::new(api_key.clone(), api_secret.clone(), use_testnet);
        
        if let Ok(order_id_num) = cancel_req.order_id.parse::<i64>() {
            match client.cancel_order(&cancel_req.symbol, order_id_num).await {
                Ok(_) => {
                    info!("Order cancelled on Binance");
                }
                Err(e) => {
                    error!(error = %e, "Cancel failed");
                    return Err((StatusCode::BAD_REQUEST, e.to_string()));
                }
            }
        }
    }
    
    Ok((StatusCode::OK, Json(serde_json::json!({
        "order_id": cancel_req.order_id,
        "status": "CANCELED"
    }))))
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CancelOrderRequest {
    pub order_id: String,
    pub symbol: String,
    pub api_key: Option<String>,
    pub api_secret: Option<String>,
    pub use_testnet: Option<bool>,
}

// ============================================================================
// Main
// ============================================================================

#[tokio::main]
async fn main() {
    // Initialize logging
    tracing_subscriber::registry()
        .with(tracing_subscriber::EnvFilter::try_from_default_env()
            .unwrap_or_else(|_| "lifecycle_executor=debug,tower_http=debug".into()))
        .with(tracing_subscriber::fmt::layer())
        .init();

    // Load environment
    dotenvy::dotenv().ok();

    // Initialize Redis publisher
    let redis_url = std::env::var("REDIS_URL")
        .unwrap_or_else(|_| "redis://redis:6379".to_string());
    
    let redis_publisher = match RedisPublisher::new(&redis_url) {
        Ok(publisher) => {
            info!("✅ Redis connected: {}", redis_url);
            Some(Arc::new(publisher))
        }
        Err(e) => {
            warn!("⚠️ Redis not available: {} - running without pub/sub", e);
            None
        }
    };

    // Create app state
    let state = Arc::new(AppState::new(redis_publisher.clone()));

    // Start health broadcast task if Redis is available
    if let Some(ref publisher) = redis_publisher {
        let publisher_clone = publisher.clone();
        let state_clone = state.clone();
        tokio::spawn(async move {
            health_broadcast_task(publisher_clone, state_clone).await;
        });
    }

    // Start Kline WebSocket stream task
    // Get initial symbols from environment or use defaults
    let kline_symbols: Vec<String> = std::env::var("KLINE_SYMBOLS")
        .unwrap_or_else(|_| "BTCUSDT,ETHUSDT,BNBUSDT,SOLUSDT,XRPUSDT,DOGEUSDT,ADAUSDT,AVAXUSDT,SHIBUSDT,DOTUSDT".to_string())
        .split(',')
        .map(|s| s.trim().to_uppercase())
        .collect();

    let kline_store = Arc::new(KlineStore::new(200)); // Keep last 200 candles per symbol/interval
    let redis_url_clone = redis_url.clone();
    let kline_store_clone = kline_store.clone();
    
    tokio::spawn(async move {
        info!("📊 Starting Kline WebSocket stream for {} symbols", kline_symbols.len());
        start_kline_stream_task(kline_store_clone, redis_url_clone, kline_symbols).await;
    });

    // Build router
    let app = Router::new()
        .route("/health", get(health_check))
        .route("/api/v1/order", post(execute_order))
        .route("/api/v1/order/cancel", post(cancel_order))
        .layer(tower_http::cors::CorsLayer::permissive())
        .layer(tower_http::trace::TraceLayer::new_for_http())
        .with_state(state);

    // Get port from env or default
    let port: u16 = std::env::var("PORT")
        .ok()
        .and_then(|p| p.parse().ok())
        .unwrap_or(8080);

    let addr = std::net::SocketAddr::from(([0, 0, 0, 0], port));
    
    info!("🚀 Lifecycle Executor v{} starting on {}", env!("CARGO_PKG_VERSION"), addr);
    info!("📡 Redis: {}", if redis_publisher.is_some() { "Connected" } else { "Disabled" });
    info!("📊 Kline Streaming: Enabled");

    let listener = tokio::net::TcpListener::bind(addr).await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
