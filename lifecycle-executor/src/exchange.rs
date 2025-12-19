//! Exchange API client implementations

use hmac::{Hmac, Mac};
use sha2::Sha256;
use reqwest::Client;
use serde::{Deserialize, Serialize};
use rust_decimal::Decimal;
use tracing::{info, error};

type HmacSha256 = Hmac<Sha256>;

/// Binance API client
pub struct BinanceClient {
    client: Client,
    api_key: String,
    secret_key: String,
    base_url: String,
}

impl BinanceClient {
    pub fn new(api_key: String, secret_key: String, testnet: bool) -> Self {
        let base_url = if testnet {
            "https://testnet.binance.vision".to_string()
        } else {
            "https://api.binance.com".to_string()
        };

        Self {
            client: Client::new(),
            api_key,
            secret_key,
            base_url,
        }
    }

    /// Sign a query string with HMAC-SHA256
    fn sign(&self, query: &str) -> String {
        let mut mac = HmacSha256::new_from_slice(self.secret_key.as_bytes())
            .expect("HMAC can take key of any size");
        mac.update(query.as_bytes());
        hex::encode(mac.finalize().into_bytes())
    }

    /// Get server time
    pub async fn get_server_time(&self) -> Result<i64, reqwest::Error> {
        #[derive(Deserialize)]
        struct TimeResponse {
            #[serde(rename = "serverTime")]
            server_time: i64,
        }

        let resp: TimeResponse = self.client
            .get(format!("{}/api/v3/time", self.base_url))
            .send()
            .await?
            .json()
            .await?;

        Ok(resp.server_time)
    }

    /// Place a new order
    pub async fn place_order(
        &self,
        symbol: &str,
        side: &str,
        order_type: &str,
        quantity: Decimal,
        price: Option<Decimal>,
    ) -> Result<OrderResult, Box<dyn std::error::Error + Send + Sync>> {
        let timestamp = chrono::Utc::now().timestamp_millis();
        
        let mut query = format!(
            "symbol={}&side={}&type={}&quantity={}&timestamp={}",
            symbol, side, order_type, quantity, timestamp
        );

        if let Some(p) = price {
            query.push_str(&format!("&price={}&timeInForce=GTC", p));
        }

        let signature = self.sign(&query);
        query.push_str(&format!("&signature={}", signature));

        let url = format!("{}/api/v3/order?{}", self.base_url, query);
        
        info!(symbol = symbol, side = side, "Placing order on Binance");

        let resp = self.client
            .post(&url)
            .header("X-MBX-APIKEY", &self.api_key)
            .send()
            .await?;

        if !resp.status().is_success() {
            let error_text = resp.text().await?;
            error!(error = %error_text, "Binance order failed");
            return Err(error_text.into());
        }

        let result: OrderResult = resp.json().await?;
        info!(order_id = %result.order_id, "Order placed successfully");
        
        Ok(result)
    }

    /// Cancel an order
    pub async fn cancel_order(
        &self,
        symbol: &str,
        order_id: i64,
    ) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
        let timestamp = chrono::Utc::now().timestamp_millis();
        
        let query = format!(
            "symbol={}&orderId={}&timestamp={}",
            symbol, order_id, timestamp
        );
        let signature = self.sign(&query);
        let url = format!("{}/api/v3/order?{}&signature={}", self.base_url, query, signature);

        let resp = self.client
            .delete(&url)
            .header("X-MBX-APIKEY", &self.api_key)
            .send()
            .await?;

        if !resp.status().is_success() {
            let error_text = resp.text().await?;
            error!(error = %error_text, "Cancel order failed");
            return Err(error_text.into());
        }

        info!(order_id = order_id, "Order cancelled");
        Ok(())
    }

    /// Get account balances
    pub async fn get_balances(&self) -> Result<Vec<Balance>, Box<dyn std::error::Error + Send + Sync>> {
        let timestamp = chrono::Utc::now().timestamp_millis();
        let query = format!("timestamp={}", timestamp);
        let signature = self.sign(&query);
        let url = format!("{}/api/v3/account?{}&signature={}", self.base_url, query, signature);

        let resp = self.client
            .get(&url)
            .header("X-MBX-APIKEY", &self.api_key)
            .send()
            .await?;

        #[derive(Deserialize)]
        struct AccountInfo {
            balances: Vec<Balance>,
        }

        let account: AccountInfo = resp.json().await?;
        
        // Filter non-zero balances
        let balances: Vec<Balance> = account.balances
            .into_iter()
            .filter(|b| b.free > Decimal::ZERO || b.locked > Decimal::ZERO)
            .collect();

        Ok(balances)
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct OrderResult {
    #[serde(rename = "orderId")]
    pub order_id: i64,
    pub symbol: String,
    pub status: String,
    #[serde(rename = "executedQty")]
    pub executed_qty: Decimal,
    #[serde(rename = "cummulativeQuoteQty")]
    pub cumulative_quote_qty: Decimal,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Balance {
    pub asset: String,
    pub free: Decimal,
    pub locked: Decimal,
}
