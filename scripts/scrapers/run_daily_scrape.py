"""
Daily scraping runner for production deployment
"""
import asyncio
import logging
from datetime import datetime
from pathlib import Path

from tier2_ai import AIPoweredScraper
from utils.monitoring import send_alert

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def run_daily_scrape():
    """Main function for daily scraping job"""
    logger.info("Starting daily scraping run")
    
    # Initialize scraper
    scraper = AIPoweredScraper(
        llm="ollama",
        model="llama2",
        cache_enabled=True,
        timeout=60
    )
    
    # Define URLs to scrape (replace with actual tennis URLs)
    scraping_tasks = [
        {
            "url": "https://www.itftennis.com/en/tournament/-/tournament/1100043832/overview",
            "prompt": "Extract ITF Women's match results with player names, scores, tournament details, dates and surfaces"
        },
        # Add more URLs as needed
    ]
    
    results = []
    
    for task in scraping_tasks:
        try:
            logger.info(f"Scraping: {task['url']}")
            result = scraper.scrape(task["url"], task["prompt"])
            results.append(result)
            
            if result.success:
                logger.info(f"✅ Success: {result.data.player1} vs {result.data.player2}")
            else:
                logger.warning(f"❌ Failed: {result.error_message}")
                
        except Exception as e:
            logger.error(f"❌ Error scraping {task['url']}: {e}")
            send_alert(f"Scraping error for {task['url']}: {str(e)}", "ERROR")
    
    # Generate summary report
    successful_scrapes = [r for r in results if r.success]
    success_rate = len(successful_scrapes) / len(results) if results else 0
    
    summary_message = f"""
📊 Daily Scraping Report
------------------------
Total URLs: {len(results)}
Successful: {len(successful_scrapes)}
Failed: {len(results) - len(successful_scrapes)}
Success Rate: {success_rate:.1%}
Timestamp: {datetime.now().isoformat()}
    """
    
    logger.info(summary_message)
    send_alert(summary_message, "INFO" if success_rate > 0.8 else "WARNING")
    
    return results


if __name__ == "__main__":
    asyncio.run(run_daily_scrape())