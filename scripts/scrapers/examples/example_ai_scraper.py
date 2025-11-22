"""
Example usage of AI-powered scraper for tennis match data
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from scripts.scrapers.tier2_ai import AIPoweredScraper, scrape_match
from scripts.scrapers.models import MatchData


def example_basic_usage():
    """Basic example of using the AI-powered scraper"""
    print("=== AI-Powered Scraper Example ===\n")
    
    # Initialize scraper
    scraper = AIPoweredScraper(
        llm="ollama",
        model="llama2",
        cache_enabled=True,
        timeout=30
    )
    
    # Example URL and prompt (replace with actual tennis match URL)
    test_url = "https://www.itftennis.com/en/tournament/-/tournament/1100043832/overview"
    prompt = "Extract tennis match data including player names, score, tournament name, date, and court surface"
    
    print(f"Scraping URL: {test_url}")
    print(f"Prompt: {prompt}\n")
    
    try:
        # Scrape using the class method
        result = scraper.scrape(test_url, prompt)
        
        if result.success:
            print("✅ Successfully extracted match data:")
            print(f"   Player 1: {result.data.player1}")
            print(f"   Player 2: {result.data.player2}")
            print(f"   Score: {result.data.score}")
            print(f"   Tournament: {result.data.tournament}")
            print(f"   Date: {result.data.date}")
            print(f"   Surface: {result.data.surface}")
            print(f"   Confidence: {result.data.confidence}")
            print(f"   Duration: {result.duration:.2f}s")
        else:
            print(f"❌ Failed to extract data: {result.error_message}")
            
    except Exception as e:
        print(f"❌ Error during scraping: {e}")


def example_convenience_function():
    """Example using the convenience function"""
    print("\n=== Convenience Function Example ===\n")
    
    test_url = "https://www.itftennis.com/en/tournament/-/tournament/1100043832/overview"
    prompt = "Extract the latest match results with player names and scores"
    
    try:
        # Use the convenience function
        match_data = scrape_match(
            url=test_url,
            prompt=prompt,
            llm="ollama",
            model="llama2",
            timeout=30
        )
        
        if match_data:
            print("✅ Successfully extracted match data:")
            print(f"   {match_data.player1} vs {match_data.player2}")
            print(f"   Score: {match_data.score}")
            print(f"   Tournament: {match_data.tournament}")
        else:
            print("❌ No data extracted")
            
    except Exception as e:
        print(f"❌ Error: {e}")


def example_multiple_urls():
    """Example of scraping multiple URLs"""
    print("\n=== Multiple URLs Example ===\n")
    
    urls_and_prompts = [
        {
            "url": "https://www.itftennis.com/en/tournament/-/tournament/1100043832/overview",
            "prompt": "Extract women's singles match results with scores and dates"
        },
        {
            "url": "https://www.atptour.com/en/scores/current/australian-open/580/daily-schedule",
            "prompt": "Extract ATP match schedule with player names and court assignments"
        }
    ]
    
    scraper = AIPoweredScraper(llm="ollama", model="llama2")
    
    for item in urls_and_prompts:
        print(f"Scraping: {item['url']}")
        result = scraper.scrape(item["url"], item["prompt"])
        
        if result.success:
            print(f"✅ Success: {result.data.player1} vs {result.data.player2}")
        else:
            print(f"❌ Failed: {result.error_message}")
        print()


if __name__ == "__main__":
    # Run examples
    example_basic_usage()
    example_convenience_function()
    example_multiple_urls()