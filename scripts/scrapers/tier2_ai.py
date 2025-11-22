"""
Tier 2: AI-Powered Scraper (LangChain + Ollama/OpenAI)
Self-healing scraper for dynamic pages and changing structures
"""
import asyncio
import hashlib
import json
import logging
import time
from pathlib import Path
from typing import Optional, Dict, Any, List
import requests
from bs4 import BeautifulSoup
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from pydantic import ValidationError

try:
    from .config import config
    from .models import MatchData, ScrapingResult, LLMRequest
    from .utils.retry import retry_with_exponential_backoff
    from .utils.caching import FileCache
    from .utils.monitoring import send_alert, start_transaction
except ImportError:
    # Handle case when imported from examples directory
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from config import config
    from models import MatchData, ScrapingResult, LLMRequest
    from utils.retry import retry_with_exponential_backoff
    from utils.caching import FileCache
    from utils.monitoring import send_alert, start_transaction

logger = logging.getLogger(__name__)


class AIPoweredScraper:
    """
    AI-powered web scraper using LangChain and LLMs for intelligent data extraction
    """

    def __init__(
        self,
        llm: str = "ollama",
        model: str = "llama2",
        cache_enabled: bool = True,
        timeout: int = 30
    ):
        """
        Initialize the AI-powered scraper

        Args:
            llm: LLM provider ("ollama" or "openai")
            model: Model name (e.g., "llama2", "gpt-4")
            cache_enabled: Whether to enable response caching
            timeout: Request timeout in seconds
        """
        self.llm_provider = llm
        self.model_name = model
        self.timeout = timeout
        self.cache = FileCache(config.CACHE_DIR) if cache_enabled else None

        # Initialize LLM
        self.llm = self._initialize_llm(llm, model)

        logger.info(f"Initialized AIPoweredScraper with {llm}/{model}")

    def _initialize_llm(self, llm: str, model: str):
        """Initialize the LLM client"""
        if llm == "ollama":
            return ChatOllama(
                base_url=config.OLLAMA_BASE_URL,
                model=model,
                temperature=0.1,
                timeout=self.timeout
            )
        elif llm == "openai":
            if not config.OPENAI_API_KEY:
                raise ValueError("OPENAI_API_KEY is required for OpenAI provider")
            return ChatOpenAI(
                model=model,
                temperature=0.1,
                timeout=self.timeout,
                api_key=config.OPENAI_API_KEY
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {llm}")

    @retry_with_exponential_backoff(max_retries=3)
    def _fetch_html(self, url: str) -> str:
        """
        Fetch HTML content from URL with retry logic
        """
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
            logger.error(f"Failed to fetch URL {url}: {e}")
            raise

    def _clean_html(self, html: str) -> str:
        """
        Clean HTML content to reduce token usage
        """
        soup = BeautifulSoup(html, 'html.parser')

        # Remove script and style elements
        for script in soup(["script", "style", "nav", "header", "footer"]):
            script.decompose()

        # Get text content with basic structure
        text_content = soup.get_text(separator='\n', strip=True)

        # Limit content length to reduce tokens
        lines = text_content.split('\n')
        relevant_lines = [line for line in lines if len(line.strip()) > 10]

        return '\n'.join(relevant_lines[:50])  # Limit to first 50 relevant lines

    def _create_extraction_prompt(self, html_content: str, user_prompt: str) -> List:
        """
        Create LLM messages for data extraction
        """
        system_message = SystemMessage(content="""You are an expert web data extraction assistant.
Extract structured data from HTML content based on the user's request.

Guidelines:
1. Extract only the requested information
2. Return valid JSON format
3. If information is not found, use null values
4. Be precise and accurate
5. For tennis matches, extract player names, score, tournament, date, and surface

Return format:
{
    "player1": "Player Name",
    "player2": "Opponent Name",
    "score": "6-4 6-3",
    "tournament": "Tournament Name",
    "date": "2024-01-15",
    "surface": "Hard",
    "confidence": 0.95
}""")

        human_message = HumanMessage(content=f"""HTML Content:
{html_content}

User Request: {user_prompt}

Extract the requested information and return ONLY valid JSON:""")

        return [system_message, human_message]

    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        """
        Parse LLM response and extract JSON data
        """
        try:
            # Try to find JSON in response
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1

            if start_idx != -1 and end_idx != -1:
                json_str = response[start_idx:end_idx]
                return json.loads(json_str)
            else:
                # Try to parse entire response as JSON
                return json.loads(response)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            logger.debug(f"Raw response: {response}")
            raise ValueError(f"LLM response is not valid JSON: {response}")

    def _get_cache_key(self, url: str, prompt: str) -> str:
        """Generate cache key for URL + prompt combination"""
        content = f"{url}:{prompt}"
        return hashlib.md5(content.encode()).hexdigest()

    @start_transaction(op="scrape", name="ai_scrape_match")
    def scrape(
        self,
        url: str,
        prompt: str,
        use_cache: bool = True,
        max_retries: int = 3
    ) -> ScrapingResult:
        """
        Scrape tennis match data using AI-powered extraction

        Args:
            url: Target URL to scrape
            prompt: Natural language description of data to extract
            use_cache: Whether to use cached results
            max_retries: Number of retry attempts

        Returns:
            ScrapingResult with extracted data or error information
        """
        start_time = time.time()
        cache_key = self._get_cache_key(url, prompt)

        try:
            # Check cache first
            if use_cache and self.cache:
                cached_result = self.cache.get(cache_key)
                if cached_result:
                    logger.info(f"Using cached result for {url}")
                    return ScrapingResult(
                        success=True,
                        data=MatchData(**cached_result),
                        url=url,
                        duration=time.time() - start_time,
                        metadata={"cached": True}
                    )

            # Fetch and clean HTML
            html_content = self._fetch_html(url)
            cleaned_content = self._clean_html(html_content)

            # Prepare LLM request
            messages = self._create_extraction_prompt(cleaned_content, prompt)

            # Call LLM
            response = self.llm.invoke(messages)
            extracted_data = self._parse_llm_response(response.content)

            # Validate and create MatchData
            match_data = MatchData(**extracted_data)

            # Cache successful result
            if use_cache and self.cache:
                self.cache.set(cache_key, extracted_data)

            duration = time.time() - start_time
            logger.info(f"Successfully extracted data from {url} in {duration:.2f}s")

            return ScrapingResult(
                success=True,
                data=match_data,
                url=url,
                duration=duration,
                metadata={
                    "model": self.model_name,
                    "provider": self.llm_provider,
                    "confidence": match_data.confidence
                }
            )

        except Exception as e:
            duration = time.time() - start_time
            error_msg = f"Failed to scrape {url}: {str(e)}"
            logger.error(error_msg)

            # Send alert for critical errors
            if "404" not in str(e) and "timeout" not in str(e).lower():
                send_alert(f"Scraping failed for {url}: {str(e)}", level="ERROR")

            return ScrapingResult(
                success=False,
                data=None,
                url=url,
                duration=duration,
                error_message=error_msg,
                metadata={"error_type": type(e).__name__}
            )


# Convenience function for direct usage
def scrape_match(
    url: str,
    prompt: str,
    llm: str = "ollama",
    model: str = "llama2",
    timeout: int = 30,
    max_retries: int = 3,
) -> Optional[MatchData]:
    """
    Convenience function for scraping tennis match data

    Args:
        url: Target URL to scrape
        prompt: Natural language description of data to extract
        llm: LLM provider ("ollama" or "openai")
        model: Model name (e.g., "llama2", "gpt-4")
        timeout: Request timeout in seconds
        max_retries: Number of retry attempts

    Returns:
        Extracted match data or None if scraping failed
    """
    scraper = AIPoweredScraper(llm=llm, model=model, timeout=timeout)
    result = scraper.scrape(url, prompt, max_retries=max_retries)

    return result.data if result.success else None