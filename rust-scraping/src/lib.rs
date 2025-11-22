// Python bindings for Rust scraping components
use pyo3::prelude::*;
use pyo3::types::PyDict;
use serde_json::Value;
use crate::scrapers::parallel_scraper::{ParallelScraper, HtmlCleaner};
use crate::utils::cache::Cache;

mod scrapers;
mod utils;

#[pyclass]
struct RustParallelScraper {
    inner: ParallelScraper,
}

#[pymethods]
impl RustParallelScraper {
    #[new]
    fn new(max_concurrent: usize) -> Self {
        Self {
            inner: ParallelScraper::new(max_concurrent),
        }
    }

    fn scrape_multiple(&self, urls: Vec<String>) -> PyResult<Vec<PyObject>> {
        let py = Python::acquire_gil();
        let py = py.python();

        let runtime = tokio::runtime::Runtime::new().unwrap();
        let results = runtime.block_on(self.inner.scrape_multiple(urls));

        let py_results: Vec<PyObject> = results
            .into_iter()
            .map(|result| {
                let dict = PyDict::new(py);
                dict.set_item("url", result.url).unwrap();
                dict.set_item("content", result.content).unwrap();
                dict.set_item("status_code", result.status_code).unwrap();
                dict.set_item("success", result.success).unwrap();
                dict.set_item("error", result.error.unwrap_or_default()).unwrap();
                dict.into()
            })
            .collect();

        Ok(py_results)
    }
}

#[pyclass]
struct RustHtmlCleaner;

#[pymethods]
impl RustHtmlCleaner {
    #[staticmethod]
    fn clean_html(html: &str) -> String {
        HtmlCleaner::clean_html(html)
    }
}

#[pyclass]
struct RustCache {
    inner: Cache<String>,
}

#[pymethods]
impl RustCache {
    #[new]
    fn new() -> Self {
        Self {
            inner: Cache::new(),
        }
    }

    fn get(&self, key: &str) -> Option<String> {
        self.inner.get(key)
    }

    fn set(&self, key: String, value: String, ttl_seconds: u64) {
        self.inner.set(key, value, std::time::Duration::from_secs(ttl_seconds));
    }

    fn cleanup_expired(&self) {
        self.inner.cleanup_expired();
    }

    fn len(&self) -> usize {
        self.inner.len()
    }

    fn is_empty(&self) -> bool {
        self.inner.is_empty()
    }
}

#[pymodule]
fn rust_scraping(_py: Python, m: &PyModule) -> PyResult<()> {
    m.add_class::<RustParallelScraper>()?;
    m.add_class::<RustHtmlCleaner>()?;
    m.add_class::<RustCache>()?;
    Ok(())
}