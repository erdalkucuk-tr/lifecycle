use serde::{Deserialize, Serialize};

// -------------------------------------------------------------------------
// REPLICATED ENUMS
// -------------------------------------------------------------------------

#[derive(Debug, Serialize, Deserialize, Clone, PartialEq)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum OrderSide {
    Buy,
    Sell,
}

#[derive(Debug, Serialize, Deserialize, Clone, PartialEq)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum OrderType {
    Market,
    Limit,
}

#[derive(Debug, Serialize, Deserialize, Clone, PartialEq)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum BalanceType {
    Free,
    Locked,
}

// -------------------------------------------------------------------------
// DATA STRUCTS
// -------------------------------------------------------------------------

/// Normalized Signal sent from Python Core to Rust Engine.
/// Channel: SIGNALS
#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct EngineSignal {
    pub signal_id: String,
    pub symbol: String,
    pub side: OrderSide,
    pub order_type: OrderType,
    
    // Monetary values as Option<String> to parse safely into rust_decimal or keep as string for APIs
    pub quantity: Option<String>, 
    pub price: Option<String>,
    
    // Risk Management
    pub stop_loss: Option<String>,
    pub take_profit: Option<String>,
    pub trailing_stop_pct: Option<f64>,  // Trailing stop as percentage (e.g., 0.02 = 2%)
    
    pub confidence_score: f64,
    pub created_at: i64,
}

/// Report sent from Rust Engine to Python Core after execution.
/// Channel: EXECUTIONS
#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct ExecutionReport {
    #[serde(rename = "type")]
    pub event_type: String,
    pub execution_id: String,
    pub order_id: String,
    pub symbol: String,
    pub side: OrderSide,
    
    // Monetary values as String to ensure precision when sending back to Python
    pub filled_quantity: String,
    pub filled_price: String,
    pub commission: String,
    pub commission_asset: String,
    
    pub status: String,
    pub timestamp: i64,
}

// -------------------------------------------------------------------------
// DATABASE MIRRORS (Optional - if Rust needs direct DB access later)
// -------------------------------------------------------------------------

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct User {
    pub id: i32,
    pub email: String,
    pub is_active: bool,
    pub created_at: String, // ISO String
}
