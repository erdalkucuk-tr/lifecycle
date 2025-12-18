use crate::models::{EngineSignal, OrderSide};
use anyhow::Result;
use std::collections::HashMap;
use std::sync::atomic::{AtomicI64, Ordering};
use std::sync::RwLock;
use tracing::{warn, info, error};

// -------------------------------------------------------------------------
// HARD-CODED RISK LIMITS (NON-NEGOTIABLE)
// -------------------------------------------------------------------------
const MAX_ORDER_VALUE_USDT: f64 = 10_000.00;
const MAX_DAILY_LOSS_USDT: f64 = 500.00;
const MAX_LEVERAGE: f64 = 3.0;
const MIN_CONFIDENCE_SCORE: f64 = 0.60;
const MAX_POSITION_SIZE_USDT: f64 = 25_000.00;  // Max total exposure per symbol
const MAX_TOTAL_EXPOSURE_USDT: f64 = 50_000.00; // Max total portfolio exposure

// Trailing Stop Limits
const MIN_TRAILING_STOP_PCT: f64 = 0.005;  // Minimum 0.5%
const MAX_TRAILING_STOP_PCT: f64 = 0.10;   // Maximum 10%
const DEFAULT_TRAILING_STOP_PCT: f64 = 0.02; // Default 2% if not specified

// Whitelisted assets (all supported trading pairs)
const ALLOWED_ASSETS: [&str; 6] = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"];

// -------------------------------------------------------------------------
// RISK METRICS (Thread-safe tracking)
// -------------------------------------------------------------------------
lazy_static::lazy_static! {
    static ref DAILY_LOSS: RwLock<f64> = RwLock::new(0.0);
    static ref POSITION_EXPOSURE: RwLock<HashMap<String, f64>> = RwLock::new(HashMap::new());
    static ref LAST_RESET_DAY: AtomicI64 = AtomicI64::new(0);
}

/// Risk check result with detailed feedback
#[derive(Debug, Clone)]
pub struct RiskCheckResult {
    pub passed: bool,
    pub reason: Option<String>,
    pub suggested_trailing_stop: Option<f64>,
    pub adjusted_quantity: Option<f64>,
}

impl RiskCheckResult {
    pub fn pass() -> Self {
        Self { passed: true, reason: None, suggested_trailing_stop: None, adjusted_quantity: None }
    }

    pub fn reject(reason: impl Into<String>) -> Self {
        Self { passed: false, reason: Some(reason.into()), suggested_trailing_stop: None, adjusted_quantity: None }
    }
}

pub struct RiskGuard;

impl RiskGuard {
    /// Simple boolean check for backwards compatibility
    pub fn check_risk(signal: &EngineSignal, current_price_guess: f64) -> bool {
        Self::check_risk_detailed(signal, current_price_guess).passed
    }

    /// Detailed risk check with feedback
    pub fn check_risk_detailed(signal: &EngineSignal, current_price_guess: f64) -> RiskCheckResult {
        // Reset daily metrics if new day
        Self::maybe_reset_daily_metrics();

        // 1. Check Symbol Whitelist
        if !ALLOWED_ASSETS.contains(&signal.symbol.as_str()) {
            warn!("⛔ RISK REJECT: Symbol {} not in whitelist.", signal.symbol);
            return RiskCheckResult::reject(format!("Symbol {} not whitelisted", signal.symbol));
        }

        // 2. Check Confidence Score
        if signal.confidence_score < MIN_CONFIDENCE_SCORE {
            warn!("⛔ RISK REJECT: Confidence {:.2} < {:.2}", signal.confidence_score, MIN_CONFIDENCE_SCORE);
            return RiskCheckResult::reject(format!(
                "Confidence score {:.2} below minimum {:.2}", 
                signal.confidence_score, MIN_CONFIDENCE_SCORE
            ));
        }

        // 3. Parse price and quantity
        let price = match &signal.price {
            Some(p) => p.parse::<f64>().unwrap_or(current_price_guess),
            None => current_price_guess,
        };

        let quantity = match &signal.quantity {
            Some(q) => q.parse::<f64>().unwrap_or(0.0),
            None => {
                warn!("⛔ RISK REJECT: Quantity missing.");
                return RiskCheckResult::reject("Quantity missing");
            }
        };

        if quantity <= 0.0 {
            warn!("⛔ RISK REJECT: Invalid quantity {}", quantity);
            return RiskCheckResult::reject("Invalid quantity");
        }

        // 4. Check Order Value
        let est_value = price * quantity;
        if est_value > MAX_ORDER_VALUE_USDT {
            warn!("⛔ RISK REJECT: Order value ${:.2} > limit ${:.2}", est_value, MAX_ORDER_VALUE_USDT);
            return RiskCheckResult::reject(format!(
                "Order value ${:.2} exceeds limit ${:.2}", 
                est_value, MAX_ORDER_VALUE_USDT
            ));
        }

        // 5. Check Daily Loss Limit
        {
            let daily_loss = DAILY_LOSS.read().unwrap();
            if *daily_loss >= MAX_DAILY_LOSS_USDT {
                error!("🚨 RISK REJECT: Daily loss limit ${:.2} reached!", MAX_DAILY_LOSS_USDT);
                return RiskCheckResult::reject(format!(
                    "Daily loss limit ${:.2} reached", MAX_DAILY_LOSS_USDT
                ));
            }
        }

        // 6. Check Position Exposure
        {
            let exposures = POSITION_EXPOSURE.read().unwrap();
            let current_exposure = exposures.get(&signal.symbol).copied().unwrap_or(0.0);
            let new_exposure = current_exposure + est_value;

            if new_exposure > MAX_POSITION_SIZE_USDT {
                warn!("⛔ RISK REJECT: Position ${:.2} would exceed limit ${:.2}", 
                    new_exposure, MAX_POSITION_SIZE_USDT);
                return RiskCheckResult::reject(format!(
                    "Position exposure ${:.2} exceeds limit ${:.2}",
                    new_exposure, MAX_POSITION_SIZE_USDT
                ));
            }

            // Check total portfolio exposure
            let total_exposure: f64 = exposures.values().sum::<f64>() + est_value;
            if total_exposure > MAX_TOTAL_EXPOSURE_USDT {
                warn!("⛔ RISK REJECT: Total exposure ${:.2} would exceed ${:.2}", 
                    total_exposure, MAX_TOTAL_EXPOSURE_USDT);
                return RiskCheckResult::reject(format!(
                    "Total exposure ${:.2} exceeds limit ${:.2}",
                    total_exposure, MAX_TOTAL_EXPOSURE_USDT
                ));
            }
        }

        // 7. Validate Trailing Stop (if specified)
        let mut result = RiskCheckResult::pass();
        
        if let Some(trailing_pct) = signal.trailing_stop_pct {
            if trailing_pct < MIN_TRAILING_STOP_PCT {
                warn!("⚠️ Trailing stop {:.2}% too tight, adjusting to {:.2}%", 
                    trailing_pct * 100.0, MIN_TRAILING_STOP_PCT * 100.0);
                result.suggested_trailing_stop = Some(MIN_TRAILING_STOP_PCT);
            } else if trailing_pct > MAX_TRAILING_STOP_PCT {
                warn!("⚠️ Trailing stop {:.2}% too wide, adjusting to {:.2}%", 
                    trailing_pct * 100.0, MAX_TRAILING_STOP_PCT * 100.0);
                result.suggested_trailing_stop = Some(MAX_TRAILING_STOP_PCT);
            }
        } else {
            // Suggest default trailing stop for risk management
            result.suggested_trailing_stop = Some(DEFAULT_TRAILING_STOP_PCT);
        }

        // 8. Log success with trailing stop info
        let trailing_info = signal.trailing_stop_pct
            .map(|t| format!(", trail: {:.1}%", t * 100.0))
            .unwrap_or_default();
            
        info!("✅ RISK PASS: {} {:?} {} @ ~${:.2}. Value: ${:.2}{}", 
            signal.symbol, signal.side, quantity, price, est_value, trailing_info);
        
        result
    }

    /// Record a realized loss for daily tracking
    pub fn record_loss(amount: f64) {
        if amount > 0.0 {
            let mut daily_loss = DAILY_LOSS.write().unwrap();
            *daily_loss += amount;
            warn!("📉 Daily loss updated: ${:.2} / ${:.2}", *daily_loss, MAX_DAILY_LOSS_USDT);
        }
    }

    /// Update position exposure after trade execution
    pub fn update_exposure(symbol: &str, delta: f64) {
        let mut exposures = POSITION_EXPOSURE.write().unwrap();
        let current = exposures.entry(symbol.to_string()).or_insert(0.0);
        *current = (*current + delta).max(0.0);
        info!("📊 {} exposure: ${:.2}", symbol, *current);
    }

    /// Get current risk metrics
    pub fn get_metrics() -> RiskMetrics {
        let daily_loss = *DAILY_LOSS.read().unwrap();
        let exposures = POSITION_EXPOSURE.read().unwrap();
        let total_exposure: f64 = exposures.values().sum();
        
        RiskMetrics {
            daily_loss,
            daily_loss_limit: MAX_DAILY_LOSS_USDT,
            daily_loss_pct: (daily_loss / MAX_DAILY_LOSS_USDT * 100.0).min(100.0),
            total_exposure,
            max_exposure: MAX_TOTAL_EXPOSURE_USDT,
            exposure_pct: (total_exposure / MAX_TOTAL_EXPOSURE_USDT * 100.0).min(100.0),
            positions: exposures.clone(),
        }
    }

    /// Reset daily metrics (called automatically at midnight UTC)
    fn maybe_reset_daily_metrics() {
        let today = chrono::Utc::now().date_naive().and_hms_opt(0, 0, 0)
            .unwrap().and_utc().timestamp();
        let last_reset = LAST_RESET_DAY.load(Ordering::Relaxed);
        
        if today > last_reset {
            LAST_RESET_DAY.store(today, Ordering::Relaxed);
            *DAILY_LOSS.write().unwrap() = 0.0;
            info!("🔄 Daily risk metrics reset");
        }
    }
}

/// Risk metrics snapshot
#[derive(Debug, Clone)]
pub struct RiskMetrics {
    pub daily_loss: f64,
    pub daily_loss_limit: f64,
    pub daily_loss_pct: f64,
    pub total_exposure: f64,
    pub max_exposure: f64,
    pub exposure_pct: f64,
    pub positions: HashMap<String, f64>,
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::models::{OrderType, OrderSide};

    fn mock_signal(symbol: &str, quantity: &str, price: Option<&str>) -> EngineSignal {
        EngineSignal {
            signal_id: "test".to_string(),
            symbol: symbol.to_string(),
            side: OrderSide::Buy,
            order_type: OrderType::Market,
            quantity: Some(quantity.to_string()),
            price: price.map(|p| p.to_string()),
            stop_loss: None,
            take_profit: None,
            trailing_stop_pct: None,
            confidence_score: 0.9,
            created_at: 1234567890,
        }
    }

    fn mock_signal_with_trailing(symbol: &str, quantity: &str, trailing_pct: f64) -> EngineSignal {
        let mut signal = mock_signal(symbol, quantity, None);
        signal.trailing_stop_pct = Some(trailing_pct);
        signal
    }

    #[test]
    fn test_risk_pass_valid_order() {
        let signal = mock_signal("BTCUSDT", "0.1", None);
        assert!(RiskGuard::check_risk(&signal, 40_000.0));
    }

    #[test]
    fn test_risk_reject_max_value() {
        let signal = mock_signal("BTCUSDT", "1.0", None); // $40,000 value > $10k limit
        assert!(!RiskGuard::check_risk(&signal, 40_000.0));
    }

    #[test]
    fn test_risk_reject_low_confidence() {
        let mut signal = mock_signal("BTCUSDT", "0.01", None);
        signal.confidence_score = 0.5; // Below 0.60 threshold
        assert!(!RiskGuard::check_risk(&signal, 40_000.0));
    }

    #[test]
    fn test_trailing_stop_validation() {
        // Too tight trailing stop should be adjusted
        let signal = mock_signal_with_trailing("BTCUSDT", "0.01", 0.001); // 0.1%
        let result = RiskGuard::check_risk_detailed(&signal, 40_000.0);
        assert!(result.passed);
        assert_eq!(result.suggested_trailing_stop, Some(MIN_TRAILING_STOP_PCT));
    }

    #[test]
    fn test_trailing_stop_too_wide() {
        // Too wide trailing stop should be adjusted
        let signal = mock_signal_with_trailing("BTCUSDT", "0.01", 0.15); // 15%
        let result = RiskGuard::check_risk_detailed(&signal, 40_000.0);
        assert!(result.passed);
        assert_eq!(result.suggested_trailing_stop, Some(MAX_TRAILING_STOP_PCT));
    }

    #[test]
    fn test_valid_trailing_stop() {
        // Valid trailing stop should pass without adjustment
        let signal = mock_signal_with_trailing("BTCUSDT", "0.01", 0.02); // 2%
        let result = RiskGuard::check_risk_detailed(&signal, 40_000.0);
        assert!(result.passed);
        assert!(result.suggested_trailing_stop.is_none());
    }
}

