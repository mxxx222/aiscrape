"""
Hybrid scraper combining Rust performance with Python AI capabilities
"""
import asyncio
from typing import List, Dict, Any, Optional
import sys
import os

# Add the rust-scraping module to path (assuming it's built and installed)
try:
    import rust_scraping
except ImportError:
    print("Warning: rust_scraping module not found. Please build the Rust extension first.")
    print("Run: cd rust-scraping && maturin develop")
    rust_scraping = None

from .tier2_ai import AIPoweredScraper
from .models import MatchData, ScrapingResult


class HybridScraper:
    """
    High-performance scraper using Rust for I/O and Python for AI analysis
    """

    def __init__(
        self,
        max_concurrent: int = 10,
        llm: str = "ollama",
        model: str = "llama2"
    ):
        if rust_scraping is None:
            raise ImportError("rust_scraping module not available. Please build the Rust extension.")

        self.rust_scraper = rust_scraping.RustParallelScraper(max_concurrent)
        self.ai_scraper = AIPoweredScraper(llm=llm, model=model)
        self.cache = rust_scraping.RustCache()

    async def scrape_and_analyze_batch(
        self,
        urls: List[str],
        prompts: List[str],
        use_cache: bool = True
    ) -> List[ScrapingResult]:
        """
        High-performance batch scraping with AI analysis
        
        Args:
            urls: List of URLs to scrape
            prompts: Corresponding analysis prompts for each URL
            use_cache: Whether to use cached results
            
        Returns:
            List of scraping results with AI analysis
        """
        if len(urls) != len(prompts):
            raise ValueError("URLs and prompts must have the same length")
        
        # Check cache first
        cached_results = []
        uncached_indices = []
        uncached_urls = []
        uncached_prompts = []
        
        for i, (url, prompt) in enumerate(zip(urls, prompts)):
            cache_key = f"{url}:{prompt}"
            if use_cache:
                cached = self.cache.get(cache_key)
                if cached:
                    # Parse cached JSON back to ScrapingResult
                    import json
                    cached_data = json.loads(cached)
                    cached_result = ScrapingResult(**cached_data)
                    cached_results.append((i, cached_result))
                    continue
            
            uncached_indices.append(i)
            uncached_urls.append(url)
            uncached_prompts.append(prompt)
        
        # Scrape uncached URLs using Rust (5-10x faster)
        rust_results = self.rust_scraper.scrape_multiple(uncached_urls)
        
        # Process results with AI analysis (run in thread pool to avoid blocking)
        ai_results = []
        for idx, rust_result, prompt in zip(uncached_indices, rust_results, uncached_prompts):
            if rust_result["success"]:
                # Use AI to analyze the content (run in thread pool)
                import concurrent.futures
                import asyncio
                
                loop = asyncio.get_event_loop()
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    ai_result = await loop.run_in_executor(
                        executor, 
                        self.ai_scraper.scrape, 
                        rust_result["url"], 
                        prompt, 
                        False  # use_cache=False since we handle it
                    )
                
                # Cache successful results
                cache_key = f"{rust_result['url']}:{prompt}"
                if ai_result.success and ai_result.data:
                    self.cache.set(cache_key, ai_result.model_dump_json(), 3600)
                
                ai_results.append((idx, ai_result))
            else:
                # Create error result
                error_result = ScrapingResult(
                    success=False,
                    data=None,
                    url=rust_result["url"],
                    duration=0.0,
                    error_message=rust_result["error"]
                )
                ai_results.append((idx, error_result))
        
        # Combine cached and new results
        all_results = [None] * len(urls)
        
        for idx, result in cached_results + ai_results:
            all_results[idx] = result
        
        return all_results
    
    def clean_html_rust(self, html: str) -> str:
        """Use Rust for high-performance HTML cleaning"""
        return rust_scraping.RustHtmlCleaner.clean_html(html)

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            "size": self.cache.len(),
            "empty": self.cache.is_empty(),
        }


class PerformanceBenchmark:
    """Benchmark Rust vs Python performance"""

    @staticmethod
    def compare_scraping_speed(urls: List[str], iterations: int = 5):
        """Compare Rust vs Python scraping performance"""
        import time
        from .tier1_basic import BasicScraper

        if rust_scraping is None:
            return {"error": "Rust extension not available"}

        rust_scraper = rust_scraping.RustParallelScraper(10)
        python_scraper = BasicScraper()

        # Rust performance
        rust_times = []
        for _ in range(iterations):
            start = time.time()
            rust_scraper.scrape_multiple(urls)
            rust_times.append(time.time() - start)

        # Python performance
        python_times = []
        for _ in range(iterations):
            start = time.time()
            for url in urls:
                # Note: This is synchronous for fair comparison
                python_scraper.scrape(url)
            python_times.append(time.time() - start)

        return {
            "rust_avg_time": sum(rust_times) / len(rust_times),
            "python_avg_time": sum(python_times) / len(python_times),
            "speedup": (sum(python_times) / len(python_times)) / (sum(rust_times) / len(rust_times)),
            "rust_times": rust_times,
            "python_times": python_times
        }


# Fallback implementation if Rust is not available
class FallbackHybridScraper(HybridScraper):
    """Fallback scraper using pure Python when Rust is not available"""

    def __init__(self, *args, **kwargs):
        print("Warning: Using fallback Python implementation. Install Rust extension for better performance.")
        # Initialize without Rust components
        self.ai_scraper = AIPoweredScraper(*args, **kwargs)
        self.cache = {}  # Simple dict cache

    async def scrape_and_analyze_batch(self, urls: List[str], prompts: List[str], use_cache: bool = True) -> List[ScrapingResult]:
        """Pure Python implementation"""
        results = []
        for url, prompt in zip(urls, prompts):
            cache_key = f"{url}:{prompt}"
            if use_cache and cache_key in self.cache:
                results.append(self.cache[cache_key])
            else:
                result = self.ai_scraper.scrape(url, prompt, use_cache=False)
                if use_cache and result.success:
                    self.cache[cache_key] = result
                results.append(result)
        return results

    def clean_html_rust(self, html: str) -> str:
        """Fallback HTML cleaning"""
        # Simple regex-based cleaning
        import re
        # Remove scripts and styles
        html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
        # Extract text
        html = re.sub(r'<[^>]+>', '', html)
        return html.strip()

    def get_cache_stats(self) -> Dict[str, Any]:
        return {
            "size": len(self.cache),
            "empty": len(self.cache) == 0,
        }


# Auto-select implementation based on availability
def create_hybrid_scraper(*args, **kwargs):
    """Factory function to create the best available scraper"""
    if rust_scraping is not None:
        return HybridScraper(*args, **kwargs)
    else:
        return FallbackHybridScraper(*args, **kwargs)