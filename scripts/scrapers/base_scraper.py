"""
Abstract base class for all scraper implementations
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
import logging
from datetime import datetime

from .models import ScrapingResult
from .utils.retry import retry_with_exponential_backoff
from .utils.monitoring import send_alert, start_transaction

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """
    Abstract base class defining the interface for all scrapers
    """
    
    def __init__(self, name: str, timeout: int = 30, max_retries: int = 3):
        self.name = name
        self.timeout = timeout
        self.max_retries = max_retries
        self.logger = logging.getLogger(f"scraper.{name}")
    
    @abstractmethod
    def scrape(self, url: str, **kwargs) -> ScrapingResult:
        """
        Main scraping method to be implemented by subclasses
        
        Args:
            url: Target URL to scrape
            **kwargs: Additional implementation-specific parameters
            
        Returns:
            ScrapingResult with extracted data or error information
        """
        pass
    
    def validate_url(self, url: str) -> bool:
        """Validate URL format"""
        if not url.startswith(('http://', 'https://')):
            self.logger.error(f"Invalid URL format: {url}")
            return False
        return True
    
    def create_result(self, success: bool, data: Any = None, url: str = "", 
                     duration: float = 0.0, error_message: str = "", 
                     metadata: Dict[str, Any] = None) -> ScrapingResult:
        """Helper method to create standardized ScrapingResult"""
        return ScrapingResult(
            success=success,
            data=data,
            url=url,
            duration=duration,
            error_message=error_message,
            metadata=metadata or {}
        )
    
    def log_scraping_result(self, result: ScrapingResult) -> None:
        """Log scraping result with appropriate level"""
        if result.success:
            self.logger.info(f"Successfully scraped {result.url} in {result.duration:.2f}s")
        else:
            self.logger.warning(f"Failed to scrape {result.url}: {result.error_message}")
    
    @start_transaction(op="scrape", name="base_scrape")
    def scrape_with_monitoring(self, url: str, **kwargs) -> ScrapingResult:
        """
        Wrapper method that adds monitoring and standardized error handling
        
        Args:
            url: Target URL to scrape
            **kwargs: Additional parameters passed to scrape method
            
        Returns:
            ScrapingResult with monitoring metadata
        """
        start_time = datetime.now()
        
        try:
            if not self.validate_url(url):
                return self.create_result(
                    success=False,
                    url=url,
                    duration=0.0,
                    error_message="Invalid URL format"
                )
            
            result = self.scrape(url, **kwargs)
            result.duration = (datetime.now() - start_time).total_seconds()
            
            # Add monitoring metadata
            result.metadata.update({
                "scraper_name": self.name,
                "timestamp": start_time.isoformat(),
                "retry_count": getattr(self, 'current_retry', 0)
            })
            
            self.log_scraping_result(result)
            return result
            
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            error_msg = f"Unexpected error scraping {url}: {str(e)}"
            self.logger.error(error_msg)
            send_alert(f"Scraper {self.name} failed: {error_msg}", "ERROR")
            
            return self.create_result(
                success=False,
                url=url,
                duration=duration,
                error_message=error_msg,
                metadata={"error_type": type(e).__name__}
            )