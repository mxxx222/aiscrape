// High-performance parallel web scraper in Rust
use reqwest::Client;
use scraper::{Html, Selector};
use std::collections::HashMap;
use std::sync::Arc;
use tokio::task;
use serde::{Deserialize, Serialize};
use anyhow::Result;

#[derive(Debug, Serialize, Deserialize)]
pub struct ScrapingResult {
    pub url: String,
    pub content: String,
    pub status_code: u16,
    pub success: bool,
    pub error: Option<String>,
}

#[derive(Clone)]
pub struct ParallelScraper {
    client: Client,
    max_concurrent: usize,
}

impl ParallelScraper {
    pub fn new(max_concurrent: usize) -> Self {
        let client = Client::builder()
            .timeout(std::time::Duration::from_secs(30))
            .user_agent("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
            .build()
            .expect("Failed to create HTTP client");

        Self {
            client,
            max_concurrent,
        }
    }

    pub async fn scrape_multiple(&self, urls: Vec<String>) -> Vec<ScrapingResult> {
        let semaphore = Arc::new(tokio::sync::Semaphore::new(self.max_concurrent));
        let client = self.client.clone();

        let tasks: Vec<_> = urls.into_iter().map(|url| {
            let client = client.clone();
            let semaphore = semaphore.clone();

            task::spawn(async move {
                let _permit = semaphore.acquire().await?;
                Self::scrape_single(&client, &url).await
            })
        }).collect();

        let results = futures::future::join_all(tasks).await;
        results.into_iter()
            .filter_map(|r| r.ok())
            .filter_map(|r| r.ok())
            .collect()
    }

    async fn scrape_single(client: &Client, url: &str) -> Result<ScrapingResult> {
        let response = client.get(url).send().await?;
        let status_code = response.status().as_u16();

        if response.status().is_success() {
            let content = response.text().await?;
            Ok(ScrapingResult {
                url: url.to_string(),
                content,
                status_code,
                success: true,
                error: None,
            })
        } else {
            Ok(ScrapingResult {
                url: url.to_string(),
                content: String::new(),
                status_code,
                success: false,
                error: Some(format!("HTTP error: {}", status_code)),
            })
        }
    }
}

pub struct HtmlCleaner;

impl HtmlCleaner {
    pub fn clean_html(html: &str) -> String {
        let document = Html::parse_document(html);

        // Remove unwanted elements
        let unwanted_selectors = [
            "script", "style", "nav", "header", "footer",
            "meta", "link", "noscript"
        ];

        let mut cleaned = document.clone();

        for selector_name in unwanted_selectors {
            if let Ok(selector) = Selector::parse(selector_name) {
                for element in cleaned.select(&selector) {
                    element.detach();
                }
            }
        }

        // Extract text content efficiently
        cleaned.root_element()
            .text()
            .collect::<Vec<_>>()
            .join("\n")
            .lines()
            .filter(|line| line.len() > 10) // Filter short lines
            .take(50) // Limit to first 50 relevant lines
            .collect::<Vec<_>>()
            .join("\n")
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_parallel_scraping() {
        let scraper = ParallelScraper::new(5);
        let test_urls = vec![
            "https://httpbin.org/html".to_string(),
            "https://httpbin.org/json".to_string(),
        ];

        let results = scraper.scrape_multiple(test_urls).await;
        assert_eq!(results.len(), 2);
    }

    #[test]
    fn test_html_cleaning() {
        let html = r#"
            <html>
                <script>alert('test')</script>
                <style>body { color: red; }</style>
                <div>Important content here with enough text</div>
                <p>Short</p>
            </html>
        "#;

        let cleaned = HtmlCleaner::clean_html(html);
        assert!(!cleaned.contains("alert"));
        assert!(cleaned.contains("Important content"));
    }
}