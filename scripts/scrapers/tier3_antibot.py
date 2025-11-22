"""
Tier 3: Anti-Bot Resilient Scraper (Playwright + Proxies + CAPTCHA)
Advanced scraper that can handle anti-bot measures, CAPTCHAs, and rate limiting
"""
import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Optional, Dict, Any, List
import requests
from bs4 import BeautifulSoup

try:
    from playwright.async_api import async_playwright, Browser, Page, BrowserContext
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

try:
    from scraperapi import ScraperAPI
    SCRAPERAPI_AVAILABLE = True
except ImportError:
    SCRAPERAPI_AVAILABLE = False

try:
    from twocaptcha import TwoCaptcha
    TWOCAPTCHA_AVAILABLE = True
except ImportError:
    TWOCAPTCHA_AVAILABLE = False

try:
    from .config import config
    from .models import MatchData, ScrapingResult
    from .utils.retry import retry_with_exponential_backoff
    from .utils.monitoring import send_alert, start_transaction
except ImportError:
    # Handle case when imported from examples directory
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from config import config
    from models import MatchData, ScrapingResult
    from utils.retry import retry_with_exponential_backoff
    from utils.monitoring import send_alert, start_transaction

logger = logging.getLogger(__name__)


class AntiBotScraper:
    """
    Advanced scraper with anti-bot capabilities using Playwright, proxies, and CAPTCHA solving
    """

    def __init__(
        self,
        proxy_provider: str = "scraperapi",
        stealth_mode: bool = True,
        captcha_solver: str = "2captcha",
        max_concurrent: int = 3,
        timeout: int = 60
    ):
        """
        Initialize the anti-bot scraper

        Args:
            proxy_provider: Proxy service ("scraperapi", "brightdata", "oxylabs")
            stealth_mode: Whether to use stealth techniques
            captcha_solver: CAPTCHA solving service ("2captcha", "anticaptcha")
            max_concurrent: Maximum concurrent requests
            timeout: Request timeout in seconds
        """
        self.proxy_provider = proxy_provider
        self.stealth_mode = stealth_mode
        self.captcha_solver = captcha_solver
        self.max_concurrent = max_concurrent
        self.timeout = timeout
        self.semaphore = asyncio.Semaphore(max_concurrent)

        # Initialize proxy service
        self.proxy_client = self._initialize_proxy_service(proxy_provider)

        # Initialize CAPTCHA solver
        self.captcha_client = self._initialize_captcha_solver(captcha_solver)

        # Playwright browser instance
        self.browser = None
        self.playwright = None

        logger.info(f"Initialized AntiBotScraper with {proxy_provider} and {captcha_solver}")

    def _initialize_proxy_service(self, provider: str):
        """Initialize proxy rotation service"""
        if provider == "scraperapi":
            if not SCRAPERAPI_AVAILABLE:
                logger.warning("ScraperAPI not available, falling back to direct requests")
                return None
            api_key = getattr(config, 'SCRAPERAPI_KEY', None)
            if api_key:
                return ScraperAPI(api_key)
            else:
                logger.warning("SCRAPERAPI_KEY not configured")
                return None
        else:
            logger.warning(f"Proxy provider {provider} not implemented yet")
            return None

    def _initialize_captcha_solver(self, solver: str):
        """Initialize CAPTCHA solving service"""
        if solver == "2captcha":
            if not TWOCAPTCHA_AVAILABLE:
                logger.warning("2Captcha not available")
                return None
            api_key = getattr(config, 'TWOCAPTCHA_KEY', None)
            if api_key:
                return TwoCaptcha(api_key)
            else:
                logger.warning("TWOCAPTCHA_KEY not configured")
                return None
        else:
            logger.warning(f"CAPTCHA solver {solver} not implemented yet")
            return None

    async def _setup_browser(self):
        """Setup Playwright browser with stealth options"""
        if not PLAYWRIGHT_AVAILABLE:
            raise ImportError("Playwright not available. Install with: pip install playwright")

        self.playwright = await async_playwright().start()

        # Launch browser with stealth options
        browser_args = [
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-dev-shm-usage",
            "--disable-accelerated-2d-canvas",
            "--no-first-run",
            "--no-zygote",
            "--disable-gpu"
        ]

        if self.stealth_mode:
            browser_args.extend([
                "--disable-blink-features=AutomationControlled",
                "--disable-web-security",
                "--disable-features=VizDisplayCompositor"
            ])

        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=browser_args
        )

    async def _create_stealth_context(self) -> BrowserContext:
        """Create browser context with stealth techniques"""
        if not self.browser:
            await self._setup_browser()

        context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )

        # Add stealth scripts
        await context.add_init_script("""
            // Remove webdriver property
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });

            // Mock languages and plugins
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en'],
            });

            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });
        """)

        return context

    async def _solve_captcha(self, page: Page, selector: str) -> Optional[str]:
        """Solve CAPTCHA on page"""
        if not self.captcha_client:
            logger.warning("CAPTCHA solver not available")
            return None

        try:
            # Take screenshot of CAPTCHA
            captcha_element = page.locator(selector)
            screenshot = await captcha_element.screenshot()

            # Send to 2Captcha
            result = self.captcha_client.normal(screenshot)

            return result['code'] if result else None

        except Exception as e:
            logger.error(f"CAPTCHA solving failed: {e}")
            return None

    async def _handle_cloudflare(self, page: Page) -> bool:
        """Handle Cloudflare protection"""
        try:
            # Wait for Cloudflare challenge
            await page.wait_for_selector('[data-ray]', timeout=10000)

            # Wait for challenge to complete
            await page.wait_for_selector('[data-ray]', state='hidden', timeout=30000)

            return True

        except Exception:
            return False

    async def _scrape_with_playwright(self, url: str) -> Optional[str]:
        """Scrape using Playwright with anti-bot measures"""
        context = None
        try:
            context = await self._create_stealth_context()
            page = await context.new_page()

            # Navigate with timeout
            await page.goto(url, wait_until='networkidle', timeout=self.timeout * 1000)

            # Handle Cloudflare or similar protections
            if await self._handle_cloudflare(page):
                logger.info("Successfully bypassed Cloudflare protection")

            # Wait a bit for dynamic content
            await page.wait_for_timeout(2000)

            # Extract HTML content
            content = await page.content()

            return content

        except Exception as e:
            logger.error(f"Playwright scraping failed for {url}: {e}")
            return None

        finally:
            if context:
                await context.close()

    def _scrape_with_proxy_api(self, url: str) -> Optional[str]:
        """Scrape using proxy API service"""
        if not self.proxy_client:
            return None

        try:
            # Use ScraperAPI
            response = self.proxy_client.get(url)

            if response.status_code == 200:
                return response.text
            else:
                logger.error(f"Proxy API failed: {response.status_code}")
                return None

        except Exception as e:
            logger.error(f"Proxy API scraping failed: {e}")
            return None

    @retry_with_exponential_backoff(max_retries=2)
    def _fetch_html(self, url: str) -> str:
        """
        Fetch HTML content with anti-bot measures
        """
        # Try proxy API first (most reliable)
        content = self._scrape_with_proxy_api(url)

        if content:
            return content

        # Fallback to Playwright
        if PLAYWRIGHT_AVAILABLE:
            try:
                # Run async function in sync context
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                content = loop.run_until_complete(self._scrape_with_playwright(url))
                loop.close()

                if content:
                    return content
            except Exception as e:
                logger.error(f"Playwright fallback failed: {e}")

        # Final fallback to basic requests (may get blocked)
        logger.warning(f"All anti-bot methods failed for {url}, using basic request")
        try:
            response = requests.get(
                url,
                timeout=self.timeout,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            )
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            logger.error(f"Basic request also failed for {url}: {e}")
            raise

    def _clean_html(self, html: str) -> str:
        """
        Clean HTML content for LLM processing
        """
        soup = BeautifulSoup(html, 'html.parser')

        # Remove anti-bot scripts and tracking
        for script in soup(["script", "style", "noscript"]):
            script.decompose()

        # Remove common anti-bot elements
        for element in soup.select('.cf-browser-verification, .captcha, [class*="challenge"]'):
            element.decompose()

        # Get text content
        text_content = soup.get_text(separator='\n', strip=True)

        # Filter relevant lines
        lines = text_content.split('\n')
        relevant_lines = [line for line in lines if len(line.strip()) > 20]

        return '\n'.join(relevant_lines[:100])  # Limit content

    @start_transaction(op="scrape", name="antibot_scrape")
    def scrape(
        self,
        url: str,
        prompt: str = "",
        use_cache: bool = True,
        max_retries: int = 2
    ) -> ScrapingResult:
        """
        Scrape content from anti-bot protected websites

        Args:
            url: Target URL to scrape
            prompt: Optional prompt for AI analysis (if empty, returns raw content)
            use_cache: Whether to use cached results
            max_retries: Number of retry attempts

        Returns:
            ScrapingResult with extracted content
        """
        start_time = time.time()

        try:
            # Fetch HTML with anti-bot measures
            html_content = self._fetch_html(url)
            cleaned_content = self._clean_html(html_content)

            duration = time.time() - start_time
            logger.info(f"Successfully scraped {url} with anti-bot measures in {duration:.2f}s")

            return ScrapingResult(
                success=True,
                data=cleaned_content,
                url=url,
                duration=duration,
                metadata={
                    "scraper_type": "antibot",
                    "proxy_used": self.proxy_provider,
                    "stealth_mode": self.stealth_mode,
                    "content_length": len(cleaned_content)
                }
            )

        except Exception as e:
            duration = time.time() - start_time
            error_msg = f"Failed to scrape {url} with anti-bot measures: {str(e)}"
            logger.error(error_msg)

            # Send alert for anti-bot scraping failures
            send_alert(f"Anti-bot scraping failed for {url}: {str(e)}", level="WARNING")

            return ScrapingResult(
                success=False,
                data=None,
                url=url,
                duration=duration,
                error_message=error_msg,
                metadata={"scraper_type": "antibot"}
            )

    async def scrape_multiple(self, urls: List[str]) -> List[ScrapingResult]:
        """
        Scrape multiple URLs concurrently with rate limiting

        Args:
            urls: List of URLs to scrape

        Returns:
            List of scraping results
        """
        async def scrape_with_semaphore(url: str) -> ScrapingResult:
            async with self.semaphore:
                # Convert sync method to async
                import concurrent.futures
                import asyncio

                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None, self.scrape, url, "", True, 2
                )
                return result

        tasks = [scrape_with_semaphore(url) for url in urls]
        results = await asyncio.gather(*tasks, fail_fast=False)

        return results

    async def close(self):
        """Clean up resources"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()


# Convenience function
def scrape_antibot(
    url: str,
    prompt: str = "",
    proxy_provider: str = "scraperapi",
    stealth_mode: bool = True
) -> ScrapingResult:
    """
    Convenience function for anti-bot scraping

    Args:
        url: Target URL
        prompt: Optional analysis prompt
        proxy_provider: Proxy service to use
        stealth_mode: Whether to use stealth techniques

    Returns:
        Scraping result
    """
    scraper = AntiBotScraper(
        proxy_provider=proxy_provider,
        stealth_mode=stealth_mode
    )
    return scraper.scrape(url, prompt)