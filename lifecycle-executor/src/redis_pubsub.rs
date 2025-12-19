//! Redis Pub/Sub integration for real-time event broadcasting

use redis::{AsyncCommands, Client};
use serde::{Deserialize, Serialize};
use tracing::{info, error, warn};
use tokio::sync::mpsc;
use std::sync::Arc;

/// Redis channel names (must match Python constants)
pub const CHANNEL_EXECUTIONS: &str = "lifecycle:executions";
pub const CHANNEL_TICKS: &str = "lifecycle:ticks";
pub const CHANNEL_SIGNALS: &str = "lifecycle:signals";
pub const CHANNEL_USER_UPDATES: &str = "lifecycle:user_updates";

/// Event types for publishing
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "type")]
pub enum ExecutorEvent {
    #[serde(rename = "ORDER_EXECUTED")]
    OrderExecuted {
        data: OrderExecutedData,
    },
    #[serde(rename = "ORDER_FAILED")]
    OrderFailed {
        data: OrderFailedData,
    },
    #[serde(rename = "EXECUTOR_HEALTH")]
    ExecutorHealth {
        data: ExecutorHealthData,
    },
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct OrderExecutedData {
    pub order_id: String,
    pub symbol: String,
    pub side: String,
    pub quantity: String,
    pub price: Option<String>,
    pub executed_qty: String,
    pub status: String,
    pub latency_ms: u64,
    pub timestamp: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct OrderFailedData {
    pub symbol: String,
    pub side: String,
    pub error: String,
    pub timestamp: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ExecutorHealthData {
    pub status: String,
    pub uptime_seconds: u64,
    pub orders_processed: u64,
    pub avg_latency_ms: f64,
    pub timestamp: String,
}

/// Redis Publisher for broadcasting events
pub struct RedisPublisher {
    client: Client,
}

impl RedisPublisher {
    pub fn new(redis_url: &str) -> Result<Self, redis::RedisError> {
        let client = Client::open(redis_url)?;
        info!("Redis publisher initialized: {}", redis_url);
        Ok(Self { client })
    }

    /// Publish an event to a channel
    pub async fn publish(&self, channel: &str, event: &ExecutorEvent) -> Result<(), redis::RedisError> {
        let mut conn = self.client.get_async_connection().await?;
        let payload = serde_json::to_string(event).unwrap_or_default();
        
        conn.publish::<_, _, ()>(channel, &payload).await?;
        
        Ok(())
    }

    /// Publish order execution result
    pub async fn publish_order_executed(
        &self,
        order_id: &str,
        symbol: &str,
        side: &str,
        quantity: &str,
        price: Option<&str>,
        executed_qty: &str,
        status: &str,
        latency_ms: u64,
    ) -> Result<(), redis::RedisError> {
        let event = ExecutorEvent::OrderExecuted {
            data: OrderExecutedData {
                order_id: order_id.to_string(),
                symbol: symbol.to_string(),
                side: side.to_string(),
                quantity: quantity.to_string(),
                price: price.map(|s| s.to_string()),
                executed_qty: executed_qty.to_string(),
                status: status.to_string(),
                latency_ms,
                timestamp: chrono::Utc::now().to_rfc3339(),
            },
        };

        self.publish(CHANNEL_EXECUTIONS, &event).await
    }

    /// Publish order failure
    pub async fn publish_order_failed(
        &self,
        symbol: &str,
        side: &str,
        error: &str,
    ) -> Result<(), redis::RedisError> {
        let event = ExecutorEvent::OrderFailed {
            data: OrderFailedData {
                symbol: symbol.to_string(),
                side: side.to_string(),
                error: error.to_string(),
                timestamp: chrono::Utc::now().to_rfc3339(),
            },
        };

        self.publish(CHANNEL_EXECUTIONS, &event).await
    }

    /// Publish health update
    pub async fn publish_health(
        &self,
        status: &str,
        uptime_seconds: u64,
        orders_processed: u64,
        avg_latency_ms: f64,
    ) -> Result<(), redis::RedisError> {
        let event = ExecutorEvent::ExecutorHealth {
            data: ExecutorHealthData {
                status: status.to_string(),
                uptime_seconds,
                orders_processed,
                avg_latency_ms,
                timestamp: chrono::Utc::now().to_rfc3339(),
            },
        };

        self.publish(CHANNEL_USER_UPDATES, &event).await
    }
}

/// Redis Subscriber for receiving commands
pub struct RedisSubscriber {
    client: Client,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ExecutorCommand {
    #[serde(rename = "type")]
    pub cmd_type: String,
    pub data: serde_json::Value,
}

impl RedisSubscriber {
    pub fn new(redis_url: &str) -> Result<Self, redis::RedisError> {
        let client = Client::open(redis_url)?;
        info!("Redis subscriber initialized");
        Ok(Self { client })
    }

    /// Start listening for commands on a channel
    pub async fn subscribe(
        &self,
        channel: &str,
        sender: mpsc::Sender<ExecutorCommand>,
    ) -> Result<(), redis::RedisError> {
        let mut pubsub = self.client.get_async_connection().await?.into_pubsub();
        pubsub.subscribe(channel).await?;
        
        info!("Subscribed to channel: {}", channel);

        loop {
            let msg = pubsub.on_message().next().await;
            
            if let Some(msg) = msg {
                let payload: String = msg.get_payload().unwrap_or_default();
                
                match serde_json::from_str::<ExecutorCommand>(&payload) {
                    Ok(cmd) => {
                        if sender.send(cmd).await.is_err() {
                            warn!("Command receiver dropped");
                            break;
                        }
                    }
                    Err(e) => {
                        warn!("Failed to parse command: {}", e);
                    }
                }
            }
        }

        Ok(())
    }
}

use futures_util::StreamExt;

/// Background task for periodic health broadcasting
pub async fn health_broadcast_task(
    publisher: Arc<RedisPublisher>,
    state: Arc<crate::AppState>,
) {
    let mut interval = tokio::time::interval(tokio::time::Duration::from_secs(30));
    
    loop {
        interval.tick().await;
        
        let (orders_processed, avg_latency_ms) = state.get_stats().await;
        let uptime_seconds = state.start_time.elapsed().as_secs();
        
        if let Err(e) = publisher.publish_health(
            "healthy",
            uptime_seconds,
            orders_processed,
            avg_latency_ms,
        ).await {
            warn!("Failed to publish health: {}", e);
        }
    }
}
