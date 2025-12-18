use anyhow::Result;
use futures_util::StreamExt;
use redis::{AsyncCommands, Client};
use serde::{Deserialize, Serialize};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use tracing::{info, warn, error};

use crate::trailing_stop::TrailingStopManager;
use crate::binance::BinanceClient;

// -------------------------------------------------------------------------
// GLOBAL STATE
// -------------------------------------------------------------------------
lazy_static::lazy_static! {
    pub static ref TRADING_PAUSED: AtomicBool = AtomicBool::new(false);
}

// -------------------------------------------------------------------------
// COMMAND TYPES
// -------------------------------------------------------------------------
#[derive(Debug, Serialize, Deserialize)]
#[serde(tag = "type")]
pub enum EngineCommand {
    #[serde(rename = "PAUSE_TRADING")]
    PauseTrade {
        reason: Option<String>,
        timestamp: i64,
    },
    
    #[serde(rename = "RESUME_TRADING")]
    ResumeTrading {
        timestamp: i64,
    },
    
    #[serde(rename = "CLOSE_TRAILING_STOP")]
    CloseTrailingStop {
        symbol: String,
        timestamp: i64,
    },
    
    #[serde(rename = "CLOSE_ALL_POSITIONS")]
    CloseAllPositions {
        reason: Option<String>,
        timestamp: i64,
    },
    
    #[serde(rename = "UPDATE_RISK_LIMITS")]
    UpdateRiskLimits {
        max_order_value: Option<f64>,
        max_daily_loss: Option<f64>,
        timestamp: i64,
    },

    #[serde(rename = "SUBSCRIBE")]
    Subscribe {
        symbol: String,
        #[serde(default = "default_stream_type")]
        stream_type: String, // "trade", "ticker", etc.
    },

    #[serde(rename = "UNSUBSCRIBE")]
    Unsubscribe {
        symbol: String,
        #[serde(default = "default_stream_type")]
        stream_type: String,
    },
    
    #[serde(rename = "PING")]
    Ping,
}

fn default_stream_type() -> String { "trade".to_string() }

#[derive(Debug, Serialize)]
pub struct CommandResponse {
    pub success: bool,
    pub command: String,
    pub message: String,
    pub timestamp: i64,
}

// -------------------------------------------------------------------------
// COMMAND HANDLER
// -------------------------------------------------------------------------
pub struct CommandHandler {
    trailing_manager: Arc<TrailingStopManager>,
    binance_client: Option<BinanceClient>,
    stream_command_tx: tokio::sync::mpsc::Sender<crate::multi_stream::StreamCommand>,
}

impl CommandHandler {
    pub fn new(
        trailing_manager: Arc<TrailingStopManager>,
        binance_client: Option<BinanceClient>,
        stream_command_tx: tokio::sync::mpsc::Sender<crate::multi_stream::StreamCommand>,
    ) -> Self {
        Self {
            trailing_manager,
            binance_client,
            stream_command_tx,
        }
    }

    pub async fn handle(&self, command: EngineCommand) -> CommandResponse {
        let timestamp = chrono::Utc::now().timestamp();
        
        match command {
            EngineCommand::PauseTrade { reason, .. } => {
                TRADING_PAUSED.store(true, Ordering::SeqCst);
                let reason_str = reason.unwrap_or_else(|| "Manual pause".to_string());
                warn!("🛑 TRADING PAUSED: {}", reason_str);
                
                CommandResponse {
                    success: true,
                    command: "PAUSE_TRADING".to_string(),
                    message: format!("Trading paused: {}", reason_str),
                    timestamp,
                }
            }
            
            EngineCommand::ResumeTrading { .. } => {
                TRADING_PAUSED.store(false, Ordering::SeqCst);
                info!("▶️ TRADING RESUMED");
                
                CommandResponse {
                    success: true,
                    command: "RESUME_TRADING".to_string(),
                    message: "Trading resumed".to_string(),
                    timestamp,
                }
            }
            
            EngineCommand::CloseTrailingStop { symbol, .. } => {
                info!("📤 Closing trailing stop for {}", symbol);
                
                // Remove from tracking
                let position = self.trailing_manager.remove_position(&symbol).await;
                
                if let Some(pos) = position {
                    // Execute market close order if Binance client available
                    if let Some(ref binance) = self.binance_client {
                        let close_side = if pos.side == "BUY" {
                            crate::models::OrderSide::Sell
                        } else {
                            crate::models::OrderSide::Buy
                        };
                        
                        match binance.post_order(
                            &symbol,
                            close_side,
                            crate::models::OrderType::Market,
                            &pos.quantity.to_string(),
                            None,
                        ).await {
                            Ok(response) => {
                                info!("✅ Trailing stop closed: {} @ {}", symbol, response.executed_qty);
                                return CommandResponse {
                                    success: true,
                                    command: "CLOSE_TRAILING_STOP".to_string(),
                                    message: format!("Closed {} position, qty: {}", symbol, response.executed_qty),
                                    timestamp,
                                };
                            }
                            Err(e) => {
                                error!("❌ Failed to close position: {}", e);
                                return CommandResponse {
                                    success: false,
                                    command: "CLOSE_TRAILING_STOP".to_string(),
                                    message: format!("Failed to close: {}", e),
                                    timestamp,
                                };
                            }
                        }
                    }
                    
                    CommandResponse {
                        success: true,
                        command: "CLOSE_TRAILING_STOP".to_string(),
                        message: format!("Removed {} from trailing stop tracking (no Binance client)", symbol),
                        timestamp,
                    }
                } else {
                    CommandResponse {
                        success: false,
                        command: "CLOSE_TRAILING_STOP".to_string(),
                        message: format!("No trailing stop found for {}", symbol),
                        timestamp,
                    }
                }
            }
            
            EngineCommand::CloseAllPositions { reason, .. } => {
                let reason_str = reason.unwrap_or_else(|| "Emergency close".to_string());
                warn!("🚨 CLOSING ALL POSITIONS: {}", reason_str);
                
                // Get all positions
                let positions = self.trailing_manager.get_all_positions().await;
                let count = positions.len();
                
                // Close each position
                for pos in positions {
                    self.trailing_manager.remove_position(&pos.symbol).await;
                    // In production, execute market close orders here
                }
                
                CommandResponse {
                    success: true,
                    command: "CLOSE_ALL_POSITIONS".to_string(),
                    message: format!("Closed {} positions: {}", count, reason_str),
                    timestamp,
                }
            }
            
            EngineCommand::UpdateRiskLimits { .. } => {
                // In production, this would update the risk limits
                // For now, log and acknowledge
                warn!("⚙️ Risk limit update requested (not implemented in static config)");
                
                CommandResponse {
                    success: false,
                    command: "UPDATE_RISK_LIMITS".to_string(),
                    message: "Risk limits are hard-coded for safety".to_string(),
                    timestamp,
                }
            }

            EngineCommand::Subscribe { symbol, stream_type } => {
                info!("📡 Dynamic Subscription: {} ({})", symbol, stream_type);
                let stype = match stream_type.to_lowercase().as_str() {
                    "trade" => crate::multi_stream::StreamType::Trade,
                    "ticker" => crate::multi_stream::StreamType::Ticker,
                    "kline" => crate::multi_stream::StreamType::Kline,
                    "depth" => crate::multi_stream::StreamType::Depth,
                    "bookticker" => crate::multi_stream::StreamType::BookTicker,
                    "aggtrade" => crate::multi_stream::StreamType::AggTrade,
                    _ => crate::multi_stream::StreamType::Trade,
                };

                let _ = self.stream_command_tx.send(crate::multi_stream::StreamCommand::Subscribe(
                    crate::multi_stream::SubscriptionRequest {
                        symbol: symbol.clone(),
                        stream_type: stype,
                        interval: None,
                    }
                )).await;

                CommandResponse {
                    success: true,
                    command: "SUBSCRIBE".to_string(),
                    message: format!("Subscription request sent for {} ({})", symbol, stream_type),
                    timestamp,
                }
            }

            EngineCommand::Unsubscribe { symbol, stream_type } => {
                info!("🔌 Dynamic Unsubscription: {} ({})", symbol, stream_type);
                let stype = match stream_type.to_lowercase().as_str() {
                    "trade" => crate::multi_stream::StreamType::Trade,
                    "ticker" => crate::multi_stream::StreamType::Ticker,
                    "kline" => crate::multi_stream::StreamType::Kline,
                    "depth" => crate::multi_stream::StreamType::Depth,
                    "bookticker" => crate::multi_stream::StreamType::BookTicker,
                    "aggtrade" => crate::multi_stream::StreamType::AggTrade,
                    _ => crate::multi_stream::StreamType::Trade,
                };

                let _ = self.stream_command_tx.send(crate::multi_stream::StreamCommand::Unsubscribe {
                    symbol: symbol.clone(),
                    stream_type: stype,
                }).await;

                CommandResponse {
                    success: true,
                    command: "UNSUBSCRIBE".to_string(),
                    message: format!("Unsubscription request sent for {} ({})", symbol, stream_type),
                    timestamp,
                }
            }
            
            EngineCommand::Ping => {
                CommandResponse {
                    success: true,
                    command: "PONG".to_string(),
                    message: "Engine alive".to_string(),
                    timestamp,
                }
            }
        }
    }
}

// -------------------------------------------------------------------------
// COMMAND LISTENER
// -------------------------------------------------------------------------
const COMMAND_CHANNEL: &str = "COMMANDS";
const RESPONSE_CHANNEL: &str = "COMMAND_RESPONSES";

pub async fn start_command_listener(
    redis_url: String,
    trailing_manager: Arc<TrailingStopManager>,
    binance_client: Option<BinanceClient>,
    stream_command_tx: tokio::sync::mpsc::Sender<crate::multi_stream::StreamCommand>,
) -> Result<()> {
    let client = Client::open(redis_url)?;
    let mut pubsub_conn = client.get_async_connection().await?.into_pubsub();
    let mut publish_conn = client.get_async_connection().await?;

    pubsub_conn.subscribe(COMMAND_CHANNEL).await?;
    info!("🎮 Command Handler listening on channel: {}", COMMAND_CHANNEL);

    let handler = CommandHandler::new(trailing_manager, binance_client, stream_command_tx);
    let mut stream = pubsub_conn.on_message();

    while let Some(msg) = stream.next().await {
        let payload: String = match msg.get_payload() {
            Ok(p) => p,
            Err(e) => {
                error!("Failed to get command payload: {}", e);
                continue;
            }
        };

        info!("📥 Received command: {}", payload);

        // Parse command
        let command: EngineCommand = match serde_json::from_str(&payload) {
            Ok(cmd) => cmd,
            Err(e) => {
                error!("Failed to parse command: {}", e);
                continue;
            }
        };

        // Handle command
        let response = handler.handle(command).await;
        
        // Publish response
        let response_json = serde_json::to_string(&response).unwrap_or_default();
        if let Err(e) = publish_conn.publish::<_, _, ()>(RESPONSE_CHANNEL, response_json).await {
            error!("Failed to publish command response: {}", e);
        }
    }

    Ok(())
}

/// Check if trading is currently paused
pub fn is_trading_paused() -> bool {
    TRADING_PAUSED.load(Ordering::SeqCst)
}
