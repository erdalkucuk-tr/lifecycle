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
use tracing::{info, warn, error, Level};
use tracing_subscriber::{layer::SubscriberExt, util::SubscriberInitExt};
use uuid::Uuid;
use chrono::{DateTime, Utc};

mod exchange;
mod orderbook;
mod executor;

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
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "UPPERCASE")]
pub enum OrderSide {
    Buy,
    Sell,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "UPPERCASE")]
pub enum OrderType {
    Market,
    Limit,
    StopLoss,
    TakeProfit,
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
}

// ============================================================================
// Application State
// ============================================================================

pub struct AppState {
    pub start_time: std::time::Instant,
    pub orders_processed: RwLock<u64>,
    pub total_latency_ms: RwLock<u64>,
}

impl AppState {
    pub fn new() -> Self {
        Self {
            start_time: std::time::Instant::now(),
            orders_processed: RwLock::new(0),
            total_latency_ms: RwLock::new(0),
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
        .unwrap_or_else(|| Uuid::new_v4().to_string());

    // TODO: Actual exchange execution via exchange module
    // For now, simulate execution
    let response = OrderResponse {
        order_id,
        client_order_id,
        symbol: request.symbol,
        side: request.side,
        order_type: request.order_type,
        quantity: request.quantity,
        price: request.price,
        status: OrderStatus::Filled,
        created_at: Utc::now(),
        executed_qty: request.quantity,
        avg_price: request.price,
        latency_ms: start.elapsed().as_millis() as u64,
    };

    // Record metrics
    state.record_order(response.latency_ms).await;

    info!(
        order_id = %response.order_id,
        latency_ms = response.latency_ms,
        "Order executed"
    );

    Ok((StatusCode::CREATED, Json(response)))
}

async fn cancel_order(
    State(_state): State<Arc<AppState>>,
    Json(order_id): Json<String>,
) -> Result<impl IntoResponse, (StatusCode, String)> {
    info!(order_id = %order_id, "Canceling order");
    
    // TODO: Actual cancel via exchange
    Ok((StatusCode::OK, Json(serde_json::json!({
        "order_id": order_id,
        "status": "CANCELED"
    }))))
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

    // Create app state
    let state = Arc::new(AppState::new());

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
    
    info!("🚀 Lifecycle Executor starting on {}", addr);

    let listener = tokio::net::TcpListener::bind(addr).await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
