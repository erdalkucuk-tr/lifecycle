use std::collections::HashMap;
use std::sync::Arc;
use tokio::sync::RwLock;
use tracing::{info, warn};

/// Trailing Stop Manager
/// Tracks open positions and adjusts stop-loss dynamically as price moves in favor.
/// 
/// Example: If trailing_stop_pct = 0.02 (2%), and price rises from $100 to $110,
/// the stop-loss moves from $98 to $107.80 (2% below the peak).

#[derive(Debug, Clone)]
pub struct TrailingPosition {
    pub symbol: String,
    pub side: String,           // "BUY" or "SELL"
    pub entry_price: f64,
    pub current_stop: f64,
    pub trailing_pct: f64,      // e.g., 0.02 = 2%
    pub peak_price: f64,        // Highest (for BUY) or lowest (for SELL) price seen
    pub quantity: f64,
    pub created_at: i64,
}

impl TrailingPosition {
    pub fn new(
        symbol: String,
        side: String,
        entry_price: f64,
        trailing_pct: f64,
        quantity: f64,
    ) -> Self {
        let current_stop = if side == "BUY" {
            entry_price * (1.0 - trailing_pct)
        } else {
            entry_price * (1.0 + trailing_pct)
        };

        Self {
            symbol,
            side,
            entry_price,
            current_stop,
            trailing_pct,
            peak_price: entry_price,
            quantity,
            created_at: chrono::Utc::now().timestamp(),
        }
    }

    /// Update the trailing stop based on new price
    /// Returns true if stop was triggered
    pub fn update(&mut self, current_price: f64) -> bool {
        if self.side == "BUY" {
            // For long positions, track the peak and trail below it
            if current_price > self.peak_price {
                self.peak_price = current_price;
                self.current_stop = current_price * (1.0 - self.trailing_pct);
                info!(
                    "[{}] Trailing Stop RAISED to {:.2} (peak: {:.2})",
                    self.symbol, self.current_stop, self.peak_price
                );
            }
            // Check if stop triggered
            if current_price <= self.current_stop {
                warn!(
                    "[{}] TRAILING STOP TRIGGERED! Price {:.2} <= Stop {:.2}",
                    self.symbol, current_price, self.current_stop
                );
                return true;
            }
        } else {
            // For short positions, track the trough and trail above it
            if current_price < self.peak_price {
                self.peak_price = current_price;
                self.current_stop = current_price * (1.0 + self.trailing_pct);
                info!(
                    "[{}] Trailing Stop LOWERED to {:.2} (trough: {:.2})",
                    self.symbol, self.current_stop, self.peak_price
                );
            }
            // Check if stop triggered
            if current_price >= self.current_stop {
                warn!(
                    "[{}] TRAILING STOP TRIGGERED! Price {:.2} >= Stop {:.2}",
                    self.symbol, current_price, self.current_stop
                );
                return true;
            }
        }
        false
    }
}

/// Thread-safe manager for all trailing stop positions
pub struct TrailingStopManager {
    positions: Arc<RwLock<HashMap<String, TrailingPosition>>>,
}

impl TrailingStopManager {
    pub fn new() -> Self {
        Self {
            positions: Arc::new(RwLock::new(HashMap::new())),
        }
    }

    /// Add a new trailing stop position
    pub async fn add_position(
        &self,
        symbol: String,
        side: String,
        entry_price: f64,
        trailing_pct: f64,
        quantity: f64,
    ) {
        let position = TrailingPosition::new(
            symbol.clone(),
            side.clone(),
            entry_price,
            trailing_pct,
            quantity,
        );
        
        info!(
            "[{}] New trailing stop position: {} @ {:.2}, stop: {:.2}, trail: {:.1}%",
            symbol,
            side,
            entry_price,
            position.current_stop,
            trailing_pct * 100.0
        );

        let mut positions = self.positions.write().await;
        positions.insert(symbol, position);
    }

    /// Update all positions with new prices and return symbols that triggered
    pub async fn update_prices(&self, prices: &HashMap<String, f64>) -> Vec<String> {
        let mut triggered = Vec::new();
        let mut positions = self.positions.write().await;

        for (symbol, price) in prices {
            if let Some(position) = positions.get_mut(symbol) {
                if position.update(*price) {
                    triggered.push(symbol.clone());
                }
            }
        }

        // Remove triggered positions
        for symbol in &triggered {
            positions.remove(symbol);
        }

        triggered
    }

    /// Get current position info
    pub async fn get_position(&self, symbol: &str) -> Option<TrailingPosition> {
        let positions = self.positions.read().await;
        positions.get(symbol).cloned()
    }

    /// Remove a position (e.g., when manually closed)
    pub async fn remove_position(&self, symbol: &str) -> Option<TrailingPosition> {
        let mut positions = self.positions.write().await;
        positions.remove(symbol)
    }

    /// Get all active positions
    pub async fn get_all_positions(&self) -> Vec<TrailingPosition> {
        let positions = self.positions.read().await;
        positions.values().cloned().collect()
    }

    /// Get total position count
    pub async fn position_count(&self) -> usize {
        let positions = self.positions.read().await;
        positions.len()
    }
}

impl Default for TrailingStopManager {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_trailing_stop_buy_rises() {
        let mut pos = TrailingPosition::new(
            "BTCUSDT".to_string(),
            "BUY".to_string(),
            100.0,
            0.02, // 2%
            0.1,
        );
        
        assert_eq!(pos.current_stop, 98.0); // 100 - 2%
        
        // Price rises to 110
        assert!(!pos.update(110.0));
        assert_eq!(pos.peak_price, 110.0);
        assert!((pos.current_stop - 107.8).abs() < 0.01); // 110 - 2%
        
        // Price drops to 108, stop shouldn't move
        assert!(!pos.update(108.0));
        assert_eq!(pos.peak_price, 110.0); // Peak unchanged
        
        // Price drops below stop
        assert!(pos.update(107.0)); // Should trigger
    }

    #[test]
    fn test_trailing_stop_sell_falls() {
        let mut pos = TrailingPosition::new(
            "ETHUSDT".to_string(),
            "SELL".to_string(),
            100.0,
            0.02, // 2%
            1.0,
        );
        
        assert_eq!(pos.current_stop, 102.0); // 100 + 2%
        
        // Price falls to 90
        assert!(!pos.update(90.0));
        assert_eq!(pos.peak_price, 90.0);
        assert!((pos.current_stop - 91.8).abs() < 0.01); // 90 + 2%
        
        // Price rises above stop
        assert!(pos.update(92.0)); // Should trigger
    }
}
