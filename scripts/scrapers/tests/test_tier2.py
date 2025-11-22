"""
Unit tests for Tier 2 AI-powered scraper
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from scripts.scrapers.tier2_ai import AIPoweredScraper, scrape_match
from scripts.scrapers.models import MatchData, ScrapingResult


class TestAIPoweredScraper:
    """Test cases for AIPoweredScraper"""
    
    @pytest.fixture
    def mock_llm_response(self):
        """Mock LLM response with valid match data"""
        return Mock(content='''{
            "player1": "Novak Djokovic",
            "player2": "Rafael Nadal", 
            "score": "6-4 6-3",
            "tournament": "Australian Open",
            "date": "2024-01-28",
            "surface": "Hard",
            "confidence": 0.95
        }''')
    
    @pytest.fixture
    def scraper(self):
        """Create scraper instance for testing"""
        return AIPoweredScraper(llm="ollama", model="llama2", cache_enabled=False)
    
    def test_initialization(self):
        """Test scraper initialization"""
        scraper = AIPoweredScraper(llm="ollama", model="llama2")
        assert scraper.llm_provider == "ollama"
        assert scraper.model_name == "llama2"
    
    @patch('requests.get')
    def test_fetch_html_success(self, mock_get, scraper):
        """Test successful HTML fetching"""
        mock_response = Mock()
        mock_response.text = "<html>Test content</html>"
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        html = scraper._fetch_html("https://example.com")
        assert html == "<html>Test content</html>"
    
    def test_clean_html(self, scraper):
        """Test HTML cleaning"""
        html = """
        <html>
            <script>alert('test')</script>
            <style>body { color: red; }</style>
            <div>Relevant content here with enough text to pass the filter</div>
            <p>Short</p>
        </html>
        """
        
        cleaned = scraper._clean_html(html)
        assert "alert" not in cleaned
        assert "Relevant content" in cleaned
    
    def test_create_extraction_prompt(self, scraper):
        """Test prompt creation"""
        html = "Test HTML content"
        user_prompt = "Extract match data"
        
        messages = scraper._create_extraction_prompt(html, user_prompt)
        assert len(messages) == 2
        assert "JSON" in messages[0].content
        assert user_prompt in messages[1].content
    
    def test_parse_llm_response_valid_json(self, scraper):
        """Test parsing valid JSON response"""
        response = '{"player1": "Test", "player2": "Test2", "score": "6-0", "tournament": "Test", "date": "2024-01-01", "surface": "Hard"}'
        result = scraper._parse_llm_response(response)
        assert result["player1"] == "Test"
    
    def test_parse_llm_response_invalid_json(self, scraper):
        """Test parsing invalid JSON response"""
        response = "This is not JSON"
        with pytest.raises(ValueError):
            scraper._parse_llm_response(response)
    
    @patch('scripts.scrapers.tier2_ai.AIPoweredScraper._fetch_html')
    @patch('scripts.scrapers.tier2_ai.AIPoweredScraper._initialize_llm')
    def test_scrape_success(self, mock_initialize, mock_fetch, scraper, mock_llm_response):
        """Test successful scraping"""
        mock_fetch.return_value = "<html>Match data here</html>"
        mock_initialize.return_value = mock_llm_response
        scraper.llm = Mock(return_value=mock_llm_response)
        
        result = scraper.scrape(
            url="https://example.com/match",
            prompt="Extract tennis match data"
        )
        
        assert result.success is True
        assert result.data is not None
        assert result.data.player1 == "Novak Djokovic"
        assert result.duration > 0
    
    @patch('scripts.scrapers.tier2_ai.AIPoweredScraper._fetch_html')
    def test_scrape_failure(self, mock_fetch, scraper):
        """Test scraping failure"""
        mock_fetch.side_effect = Exception("Network error")
        
        result = scraper.scrape(
            url="https://example.com/match",
            prompt="Extract tennis match data"
        )
        
        assert result.success is False
        assert result.error_message is not None


class TestConvenienceFunction:
    """Test cases for convenience function"""
    
    @patch('scripts.scrapers.tier2_ai.AIPoweredScraper.scrape')
    def test_scrape_match_success(self, mock_scrape):
        """Test successful scrape_match function"""
        mock_result = ScrapingResult(
            success=True,
            data=MatchData(
                player1="Player A",
                player2="Player B",
                score="6-4 6-3",
                tournament="Test Open",
                date="2024-01-01",
                surface="Hard"
            ),
            url="https://example.com",
            duration=2.5
        )
        mock_scrape.return_value = mock_result
        
        result = scrape_match(
            url="https://example.com/match",
            prompt="Extract match data"
        )
        
        assert result is not None
        assert result.player1 == "Player A"
    
    @patch('scripts.scrapers.tier2_ai.AIPoweredScraper.scrape')
    def test_scrape_match_failure(self, mock_scrape):
        """Test failed scrape_match function"""
        mock_result = ScrapingResult(
            success=False,
            data=None,
            url="https://example.com",
            duration=1.0,
            error_message="Failed to extract data"
        )
        mock_scrape.return_value = mock_result
        
        result = scrape_match(
            url="https://example.com/match",
            prompt="Extract match data"
        )
        
        assert result is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])