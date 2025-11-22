"""
Cybersecurity scraping examples and use cases
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import asyncio

try:
    from .tier1_basic import BasicScraper
    from .tier2_ai import AIPoweredScraper
    from .tier3_antibot import AntiBotScraper
    from .models import SecurityAdvisory, ThreatIntel, ExploitData, NewsArticle
    from .utils.deduplication import Deduplicator
    from .utils.monitoring import log_scrape, log_security_finding
except ImportError:
    # Handle case when imported from examples directory
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from tier1_basic import BasicScraper
    from tier2_ai import AIPoweredScraper
    from tier3_antibot import AntiBotScraper
    from models import SecurityAdvisory, ThreatIntel, ExploitData, NewsArticle
    from utils.deduplication import Deduplicator
    from utils.monitoring import log_scrape, log_security_finding


class CybersecurityScraper:
    """Specialized scraper for cybersecurity data"""

    def __init__(self, llm: str = "ollama", model: str = "llama2"):
        self.basic_scraper = BasicScraper()
        self.ai_scraper = AIPoweredScraper(llm=llm, model=model)
        self.antibot_scraper = AntiBotScraper()
        self.deduplicator = Deduplicator()

    async def scrape_cve_database(self, cve_ids: List[str]) -> List[SecurityAdvisory]:
        """
        Scrape CVE details from NVD or similar databases

        Args:
            cve_ids: List of CVE IDs to scrape

        Returns:
            List of security advisories
        """
        advisories = []

        for cve_id in cve_ids:
            url = f"https://nvd.nist.gov/vuln/detail/{cve_id}"

            # Check for duplicates
            if self.deduplicator.is_duplicate({"advisory_id": cve_id}):
                print(f"Skipping duplicate CVE: {cve_id}")
                continue

            prompt = """Extract:
            - CVE ID
            - CVSS score and severity
            - Affected products and versions
            - Published and last modified dates
            - Description and impact
            - Mitigation recommendations
            - References and links"""

            result = self.ai_scraper.scrape(url, prompt)

            if result.success and result.data:
                # Convert to SecurityAdvisory model
                advisory_data = result.data.dict() if hasattr(result.data, 'dict') else result.data
                advisory_data["advisory_id"] = cve_id

                try:
                    advisory = SecurityAdvisory(**advisory_data)
                    advisories.append(advisory)

                    # Mark as scraped
                    self.deduplicator.mark_scraped(advisory_data)

                    # Log security finding
                    log_security_finding(
                        "vulnerability",
                        advisory.severity,
                        "nvd_nist",
                        {"cve_id": cve_id, "cvss_score": advisory.cvss_score}
                    )

                    # Log successful scrape
                    log_scrape("tier2", url, True, result.duration, "security_advisory")

                except Exception as e:
                    print(f"Failed to parse CVE {cve_id}: {e}")

        return advisories

    async def scrape_threat_intel_feed(self, feed_url: str) -> List[ThreatIntel]:
        """
        Scrape threat intelligence feeds for IOCs

        Args:
            feed_url: URL of threat intel feed

        Returns:
            List of threat indicators
        """
        prompt = """Extract all threat indicators including:
        - IP addresses, domains, URLs
        - File hashes (MD5, SHA1, SHA256)
        - Email addresses
        - Associated threat types and actors
        - First and last seen dates
        - Confidence levels"""

        result = self.antibot_scraper.scrape(feed_url, prompt)

        indicators = []
        if result.success and result.data:
            # Parse multiple indicators from response
            # This would need custom parsing logic based on feed format
            # For now, return mock data structure
            indicators = [
                ThreatIntel(
                    ioc_type="domain",
                    ioc_value="malicious.example.com",
                    threat_type="phishing",
                    confidence=0.8,
                    tags=["phishing", "credential_theft"]
                )
            ]

            # Log findings
            for indicator in indicators:
                log_security_finding(
                    "threat_intel",
                    "medium",  # Default severity for threat intel
                    feed_url,
                    {
                        "ioc_type": indicator.ioc_type,
                        "ioc_value": indicator.ioc_value,
                        "confidence": indicator.confidence
                    }
                )

        log_scrape("tier3", feed_url, result.success, result.duration, "threat_intel")
        return indicators

    async def scrape_exploit_database(self, exploit_ids: List[str]) -> List[ExploitData]:
        """
        Scrape exploit databases like Exploit-DB

        Args:
            exploit_ids: List of exploit IDs

        Returns:
            List of exploit data
        """
        exploits = []

        for exploit_id in exploit_ids:
            url = f"https://www.exploit-db.com/exploits/{exploit_id}"

            if self.deduplicator.is_duplicate({"exploit_id": exploit_id}):
                continue

            prompt = """Extract:
            - Exploit ID and title
            - Affected platform/software
            - Exploit type (remote, local, webapp, etc.)
            - Author and disclosure date
            - Code snippet or description
            - CVE ID if available"""

            result = self.ai_scraper.scrape(url, prompt)

            if result.success and result.data:
                exploit_data = result.data.dict() if hasattr(result.data, 'dict') else result.data
                exploit_data["exploit_id"] = exploit_id

                try:
                    exploit = ExploitData(**exploit_data)
                    exploits.append(exploit)
                    self.deduplicator.mark_scraped(exploit_data)

                    log_security_finding(
                        "exploit",
                        "high",  # Exploits are typically high severity
                        "exploit_db",
                        {"exploit_id": exploit_id, "platform": exploit.platform}
                    )

                except Exception as e:
                    print(f"Failed to parse exploit {exploit_id}: {e}")

        return exploits

    async def scrape_security_news(self, news_urls: List[str]) -> List[NewsArticle]:
        """
        Scrape security news articles

        Args:
            news_urls: List of news article URLs

        Returns:
            List of news articles
        """
        articles = []

        for url in news_urls:
            if self.deduplicator.is_duplicate({"url": url}):
                continue

            prompt = """Extract:
            - Article title and summary
            - Publication date and author
            - News source
            - Key security topics/tags
            - Relevance score to cybersecurity (0-1)"""

            result = self.ai_scraper.scrape(url, prompt)

            if result.success and result.data:
                article_data = result.data.dict() if hasattr(result.data, 'dict') else result.data
                article_data["url"] = url

                try:
                    article = NewsArticle(**article_data)
                    articles.append(article)
                    self.deduplicator.mark_scraped(article_data)

                except Exception as e:
                    print(f"Failed to parse article {url}: {e}")

        return articles


# Convenience functions for common use cases
async def scrape_cve_batch(cve_ids: List[str], llm: str = "ollama", model: str = "llama2") -> List[SecurityAdvisory]:
    """Batch scrape CVE information"""
    scraper = CybersecurityScraper(llm=llm, model=model)
    return await scraper.scrape_cve_database(cve_ids)


async def monitor_threat_feeds(feed_urls: List[str]) -> List[ThreatIntel]:
    """Monitor multiple threat intelligence feeds"""
    scraper = CybersecurityScraper()
    all_indicators = []

    for url in feed_urls:
        indicators = await scraper.scrape_threat_intel_feed(url)
        all_indicators.extend(indicators)

    return all_indicators


async def track_security_news(news_sources: List[str], max_articles: int = 10) -> List[NewsArticle]:
    """Track security news from multiple sources"""
    scraper = CybersecurityScraper()

    # This would need logic to discover article URLs from news sources
    # For now, assume news_sources contains direct article URLs
    return await scraper.scrape_security_news(news_sources[:max_articles])


# Example usage and testing
async def example_cybersecurity_scraping():
    """Example of comprehensive cybersecurity data collection"""

    print("🚀 Starting cybersecurity scraping examples...")

    # Example 1: CVE Database Scraping
    print("\n📋 Scraping CVE information...")
    cve_ids = ["CVE-2024-1234", "CVE-2024-5678"]
    cves = await scrape_cve_batch(cve_ids)
    print(f"Found {len(cves)} CVE entries")

    # Example 2: Threat Intelligence
    print("\n🕵️  Collecting threat intelligence...")
    # Note: Using example URLs - replace with real threat feeds
    threat_feeds = [
        "https://example.com/threat-feed.json",
        "https://example.com/iocs.txt"
    ]
    indicators = await monitor_threat_feeds(threat_feeds)
    print(f"Collected {len(indicators)} threat indicators")

    # Example 3: Security News
    print("\n📰 Monitoring security news...")
    news_urls = [
        "https://example.com/security-article-1",
        "https://example.com/zero-day-disclosure"
    ]
    articles = await track_security_news(news_urls)
    print(f"Processed {len(articles)} news articles")

    print("\n✅ Cybersecurity scraping examples completed!")


if __name__ == "__main__":
    # Run examples
    asyncio.run(example_cybersecurity_scraping())