#!/usr/bin/env python3
"""
Test script for cybersecurity scraping functionality
"""
import asyncio
import sys
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent / "scripts"))

from scrapers.models import SecurityAdvisory, ThreatIntel, ExploitData
from scrapers.utils.deduplication import Deduplicator
from scrapers.cybersecurity_examples import CybersecurityScraper


async def test_cybersecurity_models():
    """Test cybersecurity data models"""
    print("🧪 Testing cybersecurity data models...")

    # Test SecurityAdvisory
    advisory = SecurityAdvisory(
        advisory_id="CVE-2024-TEST",
        title="Test Vulnerability",
        severity="high",
        cvss_score=7.5,
        affected_products=["Test Software 1.0"],
        published_date="2024-01-15T00:00:00Z",
        description="This is a test vulnerability",
        mitigation="Apply patch",
        references=["https://example.com/cve-2024-test"]
    )
    print(f"✅ SecurityAdvisory created: {advisory.advisory_id}")

    # Test ThreatIntel
    threat = ThreatIntel(
        ioc_type="domain",
        ioc_value="malicious.example.com",
        threat_type="phishing",
        confidence=0.8,
        tags=["phishing", "test"]
    )
    print(f"✅ ThreatIntel created: {threat.ioc_value}")

    # Test ExploitData
    exploit = ExploitData(
        exploit_id="EDB-TEST",
        title="Test Exploit",
        platform="Linux",
        exploit_type="remote",
        disclosure_date="2024-01-15T00:00:00Z",
        source_url="https://example.com/exploit"
    )
    print(f"✅ ExploitData created: {exploit.exploit_id}")


async def test_deduplication():
    """Test deduplication functionality"""
    print("\n🧪 Testing deduplication...")

    deduplicator = Deduplicator(cache_backend="memory", ttl_hours=1)

    # Test data
    test_data = {
        "advisory_id": "CVE-2024-TEST",
        "title": "Test Vulnerability"
    }

    # First time should not be duplicate
    is_dup = deduplicator.is_duplicate(test_data)
    print(f"First check - duplicate: {is_dup}")
    assert not is_dup, "First check should not be duplicate"

    # Mark as scraped
    deduplicator.mark_scraped(test_data)

    # Second time should be duplicate
    is_dup = deduplicator.is_duplicate(test_data)
    print(f"Second check - duplicate: {is_dup}")
    assert is_dup, "Second check should be duplicate"

    print("✅ Deduplication working correctly")


async def test_scraper_initialization():
    """Test scraper initialization"""
    print("\n🧪 Testing scraper initialization...")

    try:
        scraper = CybersecurityScraper(llm="ollama", model="llama2")
        print("✅ CybersecurityScraper initialized successfully")
    except Exception as e:
        print(f"⚠️  CybersecurityScraper initialization failed (expected if LLM not available): {e}")


def test_monitoring():
    """Test monitoring functionality"""
    print("\n🧪 Testing monitoring...")

    try:
        from scrapers.utils.monitoring import log_scrape, log_security_finding

        # Test logging functions (they should not raise errors)
        log_scrape("test_tier", "https://example.com", True, 1.5, "test_data")
        log_security_finding("vulnerability", "high", "test_source")

        print("✅ Monitoring functions working")

    except Exception as e:
        print(f"⚠️  Monitoring test failed: {e}")


async def main():
    """Run all tests"""
    print("🚀 Running cybersecurity scraping tests...\n")

    await test_cybersecurity_models()
    await test_deduplication()
    await test_scraper_initialization()
    test_monitoring()

    print("\n🎉 All tests completed!")
    print("\n📚 Next steps:")
    print("1. Configure your LLM (Ollama/OpenAI) in config.py")
    print("2. Set up API keys for proxy services if needed")
    print("3. Run the cybersecurity examples with real URLs")
    print("4. Check the comprehensive README for detailed usage")


if __name__ == "__main__":
    asyncio.run(main())