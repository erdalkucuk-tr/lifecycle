//! Trade execution engine

use crate::exchange::BinanceClient;
use crate::orderbook::OrderBookManager;
use rust_decimal::Decimal;
use std::sync::Arc;
use tokio::sync::RwLock;
use tracing::{info, warn, error};

/// Execution strategy
#[derive(Debug, Clone, Copy)]
pub enum ExecutionStrategy {
    /// Execute immediately at market price
    Immediate,
    /// Use TWAP (Time-Weighted Average Price)
    Twap { duration_seconds: u64, slices: u32 },
    /// Use VWAP (Volume-Weighted Average Price)
    Vwap { participation_rate: f64 },
    /// Iceberg order - hide large orders
    Iceberg { visible_qty: Decimal },
}

/// Execution result
#[derive(Debug, Clone)]
pub struct ExecutionResult {
    pub order_id: String,
    pub filled_qty: Decimal,
    pub avg_price: Decimal,
    pub total_cost: Decimal,
    pub slippage_bps: Decimal,
    pub execution_time_ms: u64,
}

/// Smart order executor
pub struct Executor {
    exchange: Arc<BinanceClient>,
    orderbook_manager: Arc<OrderBookManager>,
    max_slippage_bps: Decimal,
}

impl Executor {
    pub fn new(
        exchange: Arc<BinanceClient>,
        orderbook_manager: Arc<OrderBookManager>,
        max_slippage_bps: Decimal,
    ) -> Self {
        Self {
            exchange,
            orderbook_manager,
            max_slippage_bps,
        }
    }

    /// Execute an order with the specified strategy
    pub async fn execute(
        &self,
        symbol: &str,
        side: &str,
        quantity: Decimal,
        strategy: ExecutionStrategy,
    ) -> Result<ExecutionResult, Box<dyn std::error::Error + Send + Sync>> {
        let start = std::time::Instant::now();
        
        info!(
            symbol = symbol,
            side = side,
            quantity = %quantity,
            strategy = ?strategy,
            "Starting execution"
        );

        // Check slippage before executing
        if let Some(book) = self.orderbook_manager.get(symbol).await {
            let book = book.read().await;
            let is_buy = side.to_uppercase() == "BUY";
            
            if let Some(slippage) = book.calculate_slippage(quantity, is_buy) {
                if slippage > self.max_slippage_bps {
                    warn!(
                        expected_slippage = %slippage,
                        max_allowed = %self.max_slippage_bps,
                        "Slippage exceeds threshold"
                    );
                    return Err("Slippage too high".into());
                }
            }
        }

        let result = match strategy {
            ExecutionStrategy::Immediate => {
                self.execute_immediate(symbol, side, quantity).await?
            }
            ExecutionStrategy::Twap { duration_seconds, slices } => {
                self.execute_twap(symbol, side, quantity, duration_seconds, slices).await?
            }
            ExecutionStrategy::Vwap { participation_rate } => {
                self.execute_vwap(symbol, side, quantity, participation_rate).await?
            }
            ExecutionStrategy::Iceberg { visible_qty } => {
                self.execute_iceberg(symbol, side, quantity, visible_qty).await?
            }
        };

        info!(
            order_id = %result.order_id,
            filled_qty = %result.filled_qty,
            avg_price = %result.avg_price,
            slippage_bps = %result.slippage_bps,
            execution_time_ms = result.execution_time_ms,
            "Execution completed"
        );

        Ok(result)
    }

    async fn execute_immediate(
        &self,
        symbol: &str,
        side: &str,
        quantity: Decimal,
    ) -> Result<ExecutionResult, Box<dyn std::error::Error + Send + Sync>> {
        let start = std::time::Instant::now();
        
        let result = self.exchange
            .place_order(symbol, side, "MARKET", quantity, None)
            .await?;

        let avg_price = if result.executed_qty > Decimal::ZERO {
            result.cumulative_quote_qty / result.executed_qty
        } else {
            Decimal::ZERO
        };

        Ok(ExecutionResult {
            order_id: result.order_id.to_string(),
            filled_qty: result.executed_qty,
            avg_price,
            total_cost: result.cumulative_quote_qty,
            slippage_bps: Decimal::ZERO, // TODO: Calculate actual slippage
            execution_time_ms: start.elapsed().as_millis() as u64,
        })
    }

    async fn execute_twap(
        &self,
        symbol: &str,
        side: &str,
        quantity: Decimal,
        duration_seconds: u64,
        slices: u32,
    ) -> Result<ExecutionResult, Box<dyn std::error::Error + Send + Sync>> {
        let start = std::time::Instant::now();
        let slice_qty = quantity / Decimal::from(slices);
        let interval_ms = (duration_seconds * 1000) / slices as u64;
        
        let mut total_filled = Decimal::ZERO;
        let mut total_cost = Decimal::ZERO;
        let mut last_order_id = String::new();

        for i in 0..slices {
            info!(slice = i + 1, total = slices, "Executing TWAP slice");
            
            let result = self.exchange
                .place_order(symbol, side, "MARKET", slice_qty, None)
                .await?;

            total_filled += result.executed_qty;
            total_cost += result.cumulative_quote_qty;
            last_order_id = result.order_id.to_string();

            if i < slices - 1 {
                tokio::time::sleep(tokio::time::Duration::from_millis(interval_ms)).await;
            }
        }

        let avg_price = if total_filled > Decimal::ZERO {
            total_cost / total_filled
        } else {
            Decimal::ZERO
        };

        Ok(ExecutionResult {
            order_id: last_order_id,
            filled_qty: total_filled,
            avg_price,
            total_cost,
            slippage_bps: Decimal::ZERO,
            execution_time_ms: start.elapsed().as_millis() as u64,
        })
    }

    async fn execute_vwap(
        &self,
        symbol: &str,
        side: &str,
        quantity: Decimal,
        participation_rate: f64,
    ) -> Result<ExecutionResult, Box<dyn std::error::Error + Send + Sync>> {
        // VWAP requires volume data - simplified implementation
        // In production, this would track market volume and participate accordingly
        warn!("VWAP execution not fully implemented, falling back to immediate");
        self.execute_immediate(symbol, side, quantity).await
    }

    async fn execute_iceberg(
        &self,
        symbol: &str,
        side: &str,
        quantity: Decimal,
        visible_qty: Decimal,
    ) -> Result<ExecutionResult, Box<dyn std::error::Error + Send + Sync>> {
        let start = std::time::Instant::now();
        let mut remaining = quantity;
        let mut total_filled = Decimal::ZERO;
        let mut total_cost = Decimal::ZERO;
        let mut last_order_id = String::new();

        while remaining > Decimal::ZERO {
            let slice = remaining.min(visible_qty);
            
            info!(
                remaining = %remaining,
                slice = %slice,
                "Executing iceberg slice"
            );

            let result = self.exchange
                .place_order(symbol, side, "LIMIT", slice, None) // In production, use proper limit price
                .await?;

            total_filled += result.executed_qty;
            total_cost += result.cumulative_quote_qty;
            remaining -= result.executed_qty;
            last_order_id = result.order_id.to_string();

            // Small delay between slices to not spam the exchange
            tokio::time::sleep(tokio::time::Duration::from_millis(100)).await;
        }

        let avg_price = if total_filled > Decimal::ZERO {
            total_cost / total_filled
        } else {
            Decimal::ZERO
        };

        Ok(ExecutionResult {
            order_id: last_order_id,
            filled_qty: total_filled,
            avg_price,
            total_cost,
            slippage_bps: Decimal::ZERO,
            execution_time_ms: start.elapsed().as_millis() as u64,
        })
    }
}
