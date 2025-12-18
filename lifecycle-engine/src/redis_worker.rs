use crate::models::{EngineSignal, ExecutionReport, OrderSide};
use crate::binance::BinanceClient;
use crate::risk::RiskGuard;
use crate::trailing_stop::TrailingStopManager;
use crate::commands::is_trading_paused;
use anyhow::Result;
use futures_util::StreamExt;
use redis::{AsyncCommands, Client};
use serde_json;
use std::sync::Arc;
use chrono::Utc;
use tracing::{info, error, warn};

const SIGNAL_CHANNEL: &str = "SIGNALS";
const EXECUTION_CHANNEL: &str = "EXECUTIONS";

pub async fn start_signal_listener(
    redis_url: String, 
    binance_client: BinanceClient,
    trailing_manager: Arc<TrailingStopManager>,
    stream_command_tx: tokio::sync::mpsc::Sender<crate::multi_stream::StreamCommand>,
) -> Result<()> {
    let client = Client::open(redis_url)?;
    let mut pubsub_conn = client.get_async_connection().await?.into_pubsub();
    let mut publish_conn = client.get_async_connection().await?;

    pubsub_conn.subscribe(SIGNAL_CHANNEL).await?;
    info!("📡 Listening for signals on channel: {}", SIGNAL_CHANNEL);

    let mut stream = pubsub_conn.on_message();

    while let Some(msg) = stream.next().await {
        let payload: String = match msg.get_payload() {
            Ok(p) => p,
            Err(e) => {
                error!("Failed to get payload: {}", e);
                continue;
            }
        };

        info!("📨 Received Signal: {}", payload);

        // 1. Deserialize
        let signal: EngineSignal = match serde_json::from_str(&payload) {
            Ok(s) => s,
            Err(e) => {
                error!("Failed to deserialize signal: {}", e);
                continue;
            }
        };

        // 1.5 Check if trading is paused
        if is_trading_paused() {
            warn!("🛑 Trading is PAUSED - Signal {} rejected", signal.signal_id);
            continue;
        }

        // 1.2 Dynamic Subscription: Ensure we are streaming this symbol
        let _ = stream_command_tx.send(crate::multi_stream::StreamCommand::Subscribe(
            crate::multi_stream::SubscriptionRequest {
                symbol: signal.symbol.clone(),
                stream_type: crate::multi_stream::StreamType::Trade, // We want both trade and ticker ideally, 
                                                                    // but TRADE is enough for engine updates
                interval: None,
            }
        )).await;

        // Also subscribe as ticker for dashboard data balance
        let _ = stream_command_tx.send(crate::multi_stream::StreamCommand::Subscribe(
            crate::multi_stream::SubscriptionRequest {
                symbol: signal.symbol.clone(),
                stream_type: crate::multi_stream::StreamType::Ticker,
                interval: None,
            }
        )).await;

        // 2. Risk Check
        let estimated_price = signal.price.as_ref()
            .and_then(|p| p.parse::<f64>().ok())
            .unwrap_or(0.0);

        if !RiskGuard::check_risk(&signal, estimated_price) {
            warn!("⛔ Signal {} rejected by RiskGuard", signal.signal_id);
            continue;
        }

        // 3. Execute on Binance
        info!("⚡ Executing Signal {} on Binance...", signal.signal_id);
        
        let execution_result = binance_client.post_order(
            &signal.symbol,
            signal.side.clone(),
            signal.order_type.clone(),
            signal.quantity.as_deref().unwrap_or("0"),
            signal.price.as_deref(),
        ).await;

        // MOCK MODE INTERCEPTION
        if execution_result.is_err() && std::env::var("MOCK_MODE").unwrap_or_default() == "true" {
            info!("🎭 MOCK_MODE: Generating simulated execution report.");
            
            let filled_price = if estimated_price > 0.0 {
                estimated_price
            } else {
                42150.00 // Default mock price
            };

            let quantity_str = signal.quantity.clone().unwrap_or("0.001".to_string());
            let quantity = quantity_str.parse::<f64>().unwrap_or(0.001);

            // Register Trailing Stop if configured
            if let Some(trailing_pct) = signal.trailing_stop_pct {
                let side_str = match &signal.side {
                    OrderSide::Buy => "BUY".to_string(),
                    OrderSide::Sell => "SELL".to_string(),
                };
                trailing_manager.add_position(
                    signal.symbol.clone(),
                    side_str,
                    filled_price,
                    trailing_pct,
                    quantity,
                ).await;
                info!("📈 Trailing Stop registered: {} @ {:.2} with {:.1}% trail", 
                    signal.symbol, filled_price, trailing_pct * 100.0);
            }
            
            let report = ExecutionReport {
                event_type: "EXECUTION".to_string(),
                execution_id: uuid::Uuid::new_v4().to_string(),
                order_id: format!("MOCK-{}", Utc::now().timestamp_subsec_micros()),
                symbol: signal.symbol.clone(),
                side: signal.side.clone(),
                filled_quantity: quantity_str,
                filled_price: format!("{:.2}", filled_price),
                commission: "0.0005".to_string(),
                commission_asset: "BNB".to_string(),
                status: "FILLED".to_string(),
                timestamp: Utc::now().timestamp(),
            };

            let report_json = serde_json::to_string(&report).unwrap_or_default();
            if let Err(e) = publish_conn.publish::<_, _, ()>(EXECUTION_CHANNEL, report_json).await {
                error!("Failed to publish mock execution: {}", e);
            }
            continue;
        }

        match execution_result {
            Ok(response) => {
                info!("✅ Order Placed Successfully: {:?}", response);
                
                // Calculate commissions from fills if available
                let mut total_commission = 0.0;
                let mut commission_asset = "USDT".to_string();

                if let Some(fills) = &response.fills {
                    for fill in fills {
                        if let Ok(c) = fill.commission.parse::<f64>() {
                            total_commission += c;
                        }
                        if !fill.commission_asset.is_empty() {
                            commission_asset = fill.commission_asset.clone();
                        }
                    }
                }

                // Calculate average fill price
                let avg_price = if response.executed_qty != "0.00000000" && response.executed_qty != "0" {
                    let quote_qty = response.cummulative_quote_qty.parse::<f64>().unwrap_or(0.0);
                    let exec_qty = response.executed_qty.parse::<f64>().unwrap_or(1.0);
                    quote_qty / exec_qty
                } else {
                    response.price.parse::<f64>().unwrap_or(0.0)
                };

                // Register Trailing Stop if configured and order filled
                if let Some(trailing_pct) = signal.trailing_stop_pct {
                    if avg_price > 0.0 {
                        let exec_qty = response.executed_qty.parse::<f64>().unwrap_or(0.0);
                        if exec_qty > 0.0 {
                            let side_str = match &signal.side {
                                OrderSide::Buy => "BUY".to_string(),
                                OrderSide::Sell => "SELL".to_string(),
                            };
                            trailing_manager.add_position(
                                signal.symbol.clone(),
                                side_str,
                                avg_price,
                                trailing_pct,
                                exec_qty,
                            ).await;
                            info!("📈 Trailing Stop ACTIVE: {} @ {:.2} with {:.1}% trail", 
                                signal.symbol, avg_price, trailing_pct * 100.0);
                        }
                    }
                }

                let report = ExecutionReport {
                    event_type: "EXECUTION".to_string(),
                    execution_id: uuid::Uuid::new_v4().to_string(),
                    order_id: response.order_id.to_string(),
                    symbol: response.symbol,
                    side: signal.side.clone(),
                    filled_quantity: response.executed_qty,
                    filled_price: format!("{:.8}", avg_price),
                    commission: total_commission.to_string(),
                    commission_asset,
                    status: response.status,
                    timestamp: Utc::now().timestamp(),
                };

                let report_json = serde_json::to_string(&report).unwrap_or_default();
                
                // Publish Execution Report
                if let Err(e) = publish_conn.publish::<_, _, ()>(EXECUTION_CHANNEL, report_json).await {
                    error!("Failed to publish execution report: {}", e);
                }
            },
            Err(e) => {
                error!("❌ Binance Execution Failed: {}", e);
            }
        }
    }

    Ok(())
}
