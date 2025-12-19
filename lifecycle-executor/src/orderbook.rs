//! Order book management and price tracking

use rust_decimal::Decimal;
use std::collections::BTreeMap;
use tokio::sync::RwLock;
use std::sync::Arc;

/// Order book side
#[derive(Debug, Clone)]
pub struct OrderBookSide {
    /// Price -> Quantity mapping (sorted)
    levels: BTreeMap<Decimal, Decimal>,
}

impl OrderBookSide {
    pub fn new() -> Self {
        Self {
            levels: BTreeMap::new(),
        }
    }

    pub fn update(&mut self, price: Decimal, quantity: Decimal) {
        if quantity == Decimal::ZERO {
            self.levels.remove(&price);
        } else {
            self.levels.insert(price, quantity);
        }
    }

    pub fn best_price(&self, is_bids: bool) -> Option<Decimal> {
        if is_bids {
            self.levels.keys().next_back().copied()
        } else {
            self.levels.keys().next().copied()
        }
    }

    pub fn depth(&self, levels: usize) -> Vec<(Decimal, Decimal)> {
        self.levels.iter()
            .take(levels)
            .map(|(p, q)| (*p, *q))
            .collect()
    }

    pub fn total_quantity(&self, up_to_price: Decimal, is_bids: bool) -> Decimal {
        if is_bids {
            self.levels.range(up_to_price..)
                .map(|(_, q)| q)
                .sum()
        } else {
            self.levels.range(..=up_to_price)
                .map(|(_, q)| q)
                .sum()
        }
    }
}

/// Full order book for a symbol
#[derive(Debug)]
pub struct OrderBook {
    pub symbol: String,
    pub bids: OrderBookSide,
    pub asks: OrderBookSide,
    pub last_update_id: u64,
}

impl OrderBook {
    pub fn new(symbol: String) -> Self {
        Self {
            symbol,
            bids: OrderBookSide::new(),
            asks: OrderBookSide::new(),
            last_update_id: 0,
        }
    }

    pub fn update_bids(&mut self, updates: Vec<(Decimal, Decimal)>) {
        for (price, qty) in updates {
            self.bids.update(price, qty);
        }
    }

    pub fn update_asks(&mut self, updates: Vec<(Decimal, Decimal)>) {
        for (price, qty) in updates {
            self.asks.update(price, qty);
        }
    }

    pub fn best_bid(&self) -> Option<Decimal> {
        self.bids.best_price(true)
    }

    pub fn best_ask(&self) -> Option<Decimal> {
        self.asks.best_price(false)
    }

    pub fn mid_price(&self) -> Option<Decimal> {
        match (self.best_bid(), self.best_ask()) {
            (Some(bid), Some(ask)) => Some((bid + ask) / Decimal::from(2)),
            _ => None,
        }
    }

    pub fn spread(&self) -> Option<Decimal> {
        match (self.best_bid(), self.best_ask()) {
            (Some(bid), Some(ask)) => Some(ask - bid),
            _ => None,
        }
    }

    /// Calculate slippage for a market order
    pub fn calculate_slippage(&self, quantity: Decimal, is_buy: bool) -> Option<Decimal> {
        let mid = self.mid_price()?;
        let side = if is_buy { &self.asks } else { &self.bids };
        
        let mut remaining = quantity;
        let mut total_cost = Decimal::ZERO;
        
        for (price, available) in &side.levels {
            let fill = remaining.min(*available);
            total_cost += fill * price;
            remaining -= fill;
            
            if remaining == Decimal::ZERO {
                break;
            }
        }
        
        if remaining > Decimal::ZERO {
            return None; // Not enough liquidity
        }
        
        let avg_price = total_cost / quantity;
        let slippage = if is_buy {
            (avg_price - mid) / mid
        } else {
            (mid - avg_price) / mid
        };
        
        Some(slippage * Decimal::from(100)) // Return as percentage
    }
}

/// Order book manager for multiple symbols
pub struct OrderBookManager {
    books: RwLock<std::collections::HashMap<String, Arc<RwLock<OrderBook>>>>,
}

impl OrderBookManager {
    pub fn new() -> Self {
        Self {
            books: RwLock::new(std::collections::HashMap::new()),
        }
    }

    pub async fn get_or_create(&self, symbol: &str) -> Arc<RwLock<OrderBook>> {
        let books = self.books.read().await;
        if let Some(book) = books.get(symbol) {
            return book.clone();
        }
        drop(books);

        let mut books = self.books.write().await;
        books.entry(symbol.to_string())
            .or_insert_with(|| Arc::new(RwLock::new(OrderBook::new(symbol.to_string()))))
            .clone()
    }

    pub async fn get(&self, symbol: &str) -> Option<Arc<RwLock<OrderBook>>> {
        self.books.read().await.get(symbol).cloned()
    }
}
