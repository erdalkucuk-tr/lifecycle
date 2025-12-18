use crate::models::{OrderSide, OrderType};
use anyhow::{Context, Result};
use chrono::Utc;
use hmac::{Hmac, Mac};
use reqwest::{Client, Method, RequestBuilder};
use serde::{Deserialize, Serialize};
use sha2::Sha256;
use std::env;
use std::time::Duration;

type HmacSha256 = Hmac<Sha256>;

const BINANCE_BASE_URL: &str = "https://api.binance.com"; 

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct BinanceOrderResponse {
    pub symbol: String,
    pub order_id: u64,
    pub client_order_id: String,
    pub transact_time: u64,
    pub price: String,
    pub orig_qty: String,
    pub executed_qty: String,
    pub cummulative_quote_qty: String,
    pub status: String,
    pub time_in_force: String,
    pub r#type: String,
    pub side: String,
    // Fills might be empty depending on order type/execution
    pub fills: Option<Vec<BinanceFill>>, 
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct BinanceFill {
    pub price: String,
    pub qty: String,
    pub commission: String,
    pub commission_asset: String,
    pub trade_id: u64,
}

#[derive(Clone)]
pub struct BinanceClient {
    client: Client,
    api_key: String,
    secret_key: String,
}

impl BinanceClient {
    pub fn new() -> Result<Self> {
        let api_key = env::var("BINANCE_API_KEY")
            .context("BINANCE_API_KEY not found")?;
        let secret_key = env::var("BINANCE_SECRET_KEY")
            .context("BINANCE_SECRET_KEY not found")?;

        let client = Client::builder()
            .timeout(Duration::from_secs(10))
            .pool_idle_timeout(Duration::from_secs(90))
            .pool_max_idle_per_host(5)
            .build()?;

        Ok(Self {
            client,
            api_key,
            secret_key,
        })
    }

    fn sign(&self, query: &str) -> String {
        let mut mac: Hmac<Sha256> = Mac::new_from_slice(self.secret_key.as_bytes())
            .expect("HMAC can take key of any size");
        mac.update(query.as_bytes());
        let result = mac.finalize();
        hex::encode(result.into_bytes())
    }

    fn build_request(&self, method: Method, endpoint: &str, params: Vec<(&str, String)>) -> RequestBuilder {
        let mut params = params;
        let timestamp = Utc::now().timestamp_millis().to_string();
        params.push(("timestamp", timestamp));

        let query_string = params
            .iter()
            .map(|(k, v)| format!("{}={}", k, v))
            .collect::<Vec<String>>()
            .join("&");

        let signature = self.sign(&query_string);
        let final_query = format!("{}&signature={}", query_string, signature);
        let url = format!("{}{}{}?{}", BINANCE_BASE_URL, "/api/v3", endpoint, final_query);

        self.client
            .request(method, &url)
            .header("X-MBX-APIKEY", &self.api_key)
    }

    pub async fn post_order(
        &self,
        symbol: &str,
        side: OrderSide,
        order_type: OrderType,
        quantity: &str, // Monetary values as strings to preserve precision
        price: Option<&str>,
    ) -> Result<BinanceOrderResponse> {
        let mut params = vec![
            ("symbol", symbol.to_string()),
            ("side", format!("{:?}", side).to_uppercase()),
            ("type", format!("{:?}", order_type).to_uppercase()),
            ("quantity", quantity.to_string()),
            ("newOrderRespType", "FULL".to_string()), // Request detailed response including fills
        ];

        if let Some(p) = price {
            params.push(("price", p.to_string()));
            params.push(("timeInForce", "GTC".to_string()));
        }

        let resp = self.build_request(Method::POST, "/order", params)
            .send()
            .await?;

        let status = resp.status();
        let text = resp.text().await?;

        if !status.is_success() {
             anyhow::bail!("Binance Order Failed: {} - {}", status, text);
        }

        let order_response: BinanceOrderResponse = serde_json::from_str(&text)?;
        Ok(order_response)
    }

    #[allow(dead_code)]
    pub async fn get_account_info(&self) -> Result<String> {
        let params = vec![];
        let resp = self.build_request(Method::GET, "/account", params)
            .send()
            .await?;
            
        Ok(resp.text().await?)
    }
}
