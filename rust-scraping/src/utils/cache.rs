// High-performance thread-safe cache in Rust
use std::collections::HashMap;
use std::sync::RwLock;
use std::time::{Duration, Instant};
use serde::{Serialize, Deserialize};

#[derive(Serialize, Deserialize, Clone)]
pub struct CacheEntry<T> {
    pub value: T,
    pub timestamp: Instant,
    pub ttl: Duration,
}

pub struct Cache<T> {
    data: RwLock<HashMap<String, CacheEntry<T>>>,
}

impl<T> Cache<T>
where
    T: Clone + Serialize + for<'de> Deserialize<'de>,
{
    pub fn new() -> Self {
        Self {
            data: RwLock::new(HashMap::new()),
        }
    }

    pub fn get(&self, key: &str) -> Option<T> {
        let data = self.data.read().unwrap();
        data.get(key)
            .filter(|entry| entry.timestamp.elapsed() < entry.ttl)
            .map(|entry| entry.value.clone())
    }

    pub fn set(&self, key: String, value: T, ttl: Duration) {
        let entry = CacheEntry {
            value,
            timestamp: Instant::now(),
            ttl,
        };

        let mut data = self.data.write().unwrap();
        data.insert(key, entry);
    }

    pub fn cleanup_expired(&self) {
        let mut data = self.data.write().unwrap();
        data.retain(|_, entry| entry.timestamp.elapsed() < entry.ttl);
    }

    pub fn len(&self) -> usize {
        self.data.read().unwrap().len()
    }

    pub fn is_empty(&self) -> bool {
        self.data.read().unwrap().is_empty()
    }
}

impl<T> Default for Cache<T>
where
    T: Clone + Serialize + for<'de> Deserialize<'de>,
{
    fn default() -> Self {
        Self::new()
    }
}