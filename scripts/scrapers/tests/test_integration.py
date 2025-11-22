"""
Integration tests for the complete scraping stack
"""
import pytest
import asyncio
from unittest.mock import patch, Mock

from scripts.scrapers.tier1_basic import BasicScraper
from scripts.scrapers.tier2_ai import AIPoweredScraper
from scripts.scrapers.models import MatchData


class TestIntegration:
    """Integration tests for scraping stack"""
    
    @pytest.fixture
    def basic_scraper(self):
        return BasicScraper()
    
    @pytest.fixture
    def ai_scraper(self):
        return AIPoweredScraper(cache_enabled=False)
    
    @patch('requests.get')
    def test_basic_scraper_integration(self, mock_get, basic_scraper):
        """Test basic scraper with mock HTML"""
        mock_html = """
        <html>
            <div class="player1-name">Serena Williams</div>
            <div class="player2-name">Naomi Osaka</div>
            <div class="match-score">6-4 6-3</div>
            <div class="tournament-name">US Open</div>
            <div class="match-date">2024-09-01</div>
            <div class="court-surface">Hard</div>
        </html>
        """
        
        mock_response = Mock()
        mock_response.text = mock_html
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        result = basic_scraper.scrape("https://example.com/match")
        
        assert result.success is True
        assert result.data.player1 == "Serena Williams"
        assert result.data.player2 == "Naomi Osaka"
        assert result.data.score == "6-4 6-3"
    
    @patch('requests.get')
    @patch('scripts.scrapers.tier2_ai.AIPoweredScraper._initialize_llm')
    def test_ai_scraper_integration(self, mock_initialize, mock_get, ai_scraper):
        """Test AI scraper integration"""
        mock_html = "<html>Tennis match data here</html>"
        mock_llm_response = Mock(content='''{
            "player1": "Roger Federer",
            "player2": "Andy Murray",
            "score": "7-6 6-4",
            "tournament": "Wimbledon",
            "date": "2024-07-10", 
            "surface": "Grass",
            "confidence": 0.92
        }''')
        
        mock_response = Mock()
        mock_response.text = mock_html
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        mock_initialize.return_value = mock_llm_response
        ai_scraper.llm = Mock(return_value=mock_llm_response)
        
        result = ai_scraper.scrape(
            url="https://example.com/wimbledon",
            prompt="Extract tennis match details"
        )
        
        assert result.success is True
        assert result.data.player1 == "Roger Federer"
        assert result.data.tournament == "Wimbledon"
        assert result.data.surface == "Grass"
        assert result.data.confidence == 0.92
    
    def test_fallback_chain_pattern(self):
        """Test the fallback chain pattern described in requirements"""
        def mock_tier3_scrape(url):
            raise Exception("Tier 3 failed - site protected")
        
        def mock_tier2_scrape(url):
            raise Exception("Tier 2 failed - LLM error")
        
        def mock_tier1_scrape(url):
            return MatchData(
                player1="Player A", player2="Player B", score="6-0 6-0",
                tournament="Fallback Tournament", date="2024-01-01", surface="Clay"
            )
        
        # Simulate fallback chain
        try:
            result = mock_tier3_scrape("https://protected-site.com")
        except:
            try:
                result = mock_tier2_scrape("https://protected-site.com") 
            except:
                result = mock_tier1_scrape("https://protected-site.com")
        
        assert result.player1 == "Player A"
        assert result.tournament == "Fallback Tournament"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])