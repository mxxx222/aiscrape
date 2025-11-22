"""
AI-Powered Web Scraping Stack
Three-tier scraping infrastructure for resilient data extraction
"""

__version__ = "1.0.0"
__author__ = "AI Scraper Team"

from .models import MatchData, ScrapingResult
from .tier2_ai import AIPoweredScraper

__all__ = ["MatchData", "ScrapingResult", "AIPoweredScraper"]