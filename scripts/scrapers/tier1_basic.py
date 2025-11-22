"""
Tier 1: Basic Scraper (Crawl4AI + BeautifulSoup)
Fast, reliable scraper for static pages with stable structures
"""
import requests
from bs4 import BeautifulSoup
from typing import Optional, Dict, Any
import logging
from datetime import datetime

from .base_scraper import BaseScraper
from .models import MatchData, ScrapingResult
from .utils.retry import retry_with_exponential_backoff

logger = logging.getLogger(__name__)


class BasicScraper(BaseScraper):
    """
    Basic web scraper using BeautifulSoup for static content
    """
    
    def __init__(self, timeout: int = 30, max_retries: int = 3):
        super().__init__("basic_scraper", timeout, max_retries)
    
    @retry_with_exponential_backoff(max_retries=3)
    def _fetch_html(self, url: str) -> str:
        """Fetch HTML content with retry logic"""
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
            logger.error(f"Failed to fetch {url}: {e}")
            raise
    
    def _extract_using_selectors(self, soup: BeautifulSoup, selectors: Dict[str, str]) -> Dict[str, Any]:
        """Extract data using CSS selectors"""
        extracted = {}
        
        for field, selector in selectors.items():
            try:
                element = soup.select_one(selector)
                extracted[field] = element.get_text(strip=True) if element else None
            except Exception as e:
                logger.warning(f"Failed to extract {field} with selector {selector}: {e}")
                extracted[field] = None
        
        return extracted
    
    def scrape(self, url: str, selectors: Optional[Dict[str, str]] = None, **kwargs) -> ScrapingResult:
        """
        Basic scraping using CSS selectors
        
        Args:
            url: Target URL to scrape
            selectors: Dictionary mapping field names to CSS selectors
            **kwargs: Additional parameters
            
        Returns:
            ScrapingResult with extracted data
        """
        start_time = datetime.now()
        
        try:
            html_content = self._fetch_html(url)
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Default selectors for tennis match data (can be overridden)
            default_selectors = {
                "player1": ".player1-name, .team-a, [data-player='1']",
                "player2": ".player2-name, .team-b, [data-player='2']", 
                "score": ".match-score, .score, .result",
                "tournament": ".tournament-name, .competition, .event",
                "date": ".match-date, .date, time",
                "surface": ".court-surface, .surface, .court-type"
            }
            
            used_selectors = selectors or default_selectors
            extracted_data = self._extract_using_selectors(soup, used_selectors)
            
            # Create MatchData if we have enough information
            if extracted_data.get('player1') and extracted_data.get('player2'):
                match_data = MatchData(
                    player1=extracted_data['player1'],
                    player2=extracted_data['player2'],
                    score=extracted_data.get('score', 'Unknown'),
                    tournament=extracted_data.get('tournament', 'Unknown'),
                    date=extracted_data.get('date', 'Unknown'),
                    surface=extracted_data.get('surface', 'Unknown'),
                    confidence=0.7  # Lower confidence for basic extraction
                )
                
                return self.create_result(
                    success=True,
                    data=match_data,
                    url=url,
                    duration=(datetime.now() - start_time).total_seconds(),
                    metadata={
                        "method": "css_selectors",
                        "selectors_used": list(used_selectors.keys())
                    }
                )
            else:
                return self.create_result(
                    success=False,
                    url=url,
                    duration=(datetime.now() - start_time).total_seconds(),
                    error_message="Insufficient data extracted - missing player names",
                    metadata={"extracted_fields": list(extracted_data.keys())}
                )
                
        except Exception as e:
            return self.create_result(
                success=False,
                url=url,
                duration=(datetime.now() - start_time).total_seconds(),
                error_message=str(e)
            )