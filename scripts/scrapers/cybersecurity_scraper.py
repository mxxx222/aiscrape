"""
Cybersecurity-focused web scraper for security advisories, CVE data, and threat intelligence
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field
import logging

try:
    from .tier2_ai import AIPoweredScraper
    from .models import ScrapingResult
    from .cybersecurity_prompts import get_cybersecurity_prompt
except ImportError:
    # Handle case when imported from examples directory
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from tier2_ai import AIPoweredScraper
    from models import ScrapingResult
    from cybersecurity_prompts import get_cybersecurity_prompt

logger = logging.getLogger(__name__)


class SecurityAdvisory(BaseModel):
    """Model for cybersecurity advisories and vulnerabilities"""
    cve_id: Optional[str] = Field(None, description="CVE identifier")
    title: str = Field(..., description="Vulnerability title")
    description: str = Field(..., description="Detailed description")
    severity: str = Field(..., description="CVSS score or severity level")
    affected_products: List[str] = Field(default_factory=list, description="Affected software/products")
    published_date: str = Field(..., description="Publication date")
    references: List[str] = Field(default_factory=list, description="Reference links")
    mitigation: Optional[str] = Field(None, description="Mitigation steps")
    keywords: List[str] = Field(default_factory=list, description="Relevant security keywords")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class ThreatIntel(BaseModel):
    """Model for threat intelligence data"""
    ioc_type: str = Field(..., description="Indicator of Compromise type")
    ioc_value: str = Field(..., description="IOC value")
    threat_actor: Optional[str] = Field(None, description="Associated threat actor")
    campaign: Optional[str] = Field(None, description="Attack campaign")
    first_seen: Optional[str] = Field(None, description="First observed")
    last_seen: Optional[str] = Field(None, description="Last observed")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class CyberSecurityScraper:
    """
    Specialized scraper for cybersecurity websites and threat intelligence
    """
    
    def __init__(self, llm: str = "ollama", model: str = "llama2"):
        self.ai_scraper = AIPoweredScraper(llm=llm, model=model)
        self.security_sources = self._get_security_sources()
    
    def _get_security_sources(self) -> Dict[str, Dict[str, Any]]:
        """Define cybersecurity data sources and their specific scraping prompts"""
        return {
            "cve_mitre": {
                "url_pattern": "https://cve.mitre.org/cgi-bin/cvename.cgi?name={cve_id}",
                "prompt": "Extract CVE details including description, severity, affected products, references, and mitigation advice"
            },
            "nvd_nist": {
                "url_pattern": "https://nvd.nist.gov/vuln/detail/{cve_id}",
                "prompt": "Extract vulnerability details from NVD including CVSS score, description, affected configurations, and references"
            },
            "security_advisories": {
                "url_pattern": "https://www.us-cert.gov/ncas/alerts/{alert_id}",
                "prompt": "Extract security alert details including threat description, impacted systems, mitigation steps, and indicators of compromise"
            },
            "threat_intel_feeds": {
                "url_pattern": "https://otx.alienvault.com/api/v1/indicators/{ioc_type}/{ioc_value}",
                "prompt": "Extract threat intelligence data including related campaigns, threat actors, and observation history"
            }
        }
    
    def scan_cve(self, cve_id: str) -> Optional[SecurityAdvisory]:
        """
        Scan CVE databases for specific vulnerability information
        
        Args:
            cve_id: CVE identifier (e.g., "CVE-2024-12345")
            
        Returns:
            SecurityAdvisory with vulnerability details
        """
        urls = [
            f"https://cve.mitre.org/cgi-bin/cvename.cgi?name={cve_id}",
            f"https://nvd.nist.gov/vuln/detail/{cve_id}"
        ]
        
        for url in urls:
            try:
                # Use cybersecurity-specific prompt
                prompt = get_cybersecurity_prompt("cve_analysis")
                
                result = self.ai_scraper.scrape(url=url, prompt=prompt)
                
                if result.success and result.data:
                    # The LLM should return JSON that can be parsed into SecurityAdvisory
                    try:
                        # Extract JSON from the response
                        response_text = result.data.model_dump_json() if hasattr(result.data, 'model_dump_json') else str(result.data)
                        
                        # Try to parse as JSON
                        import json
                        start_idx = response_text.find('{')
                        end_idx = response_text.rfind('}') + 1
                        
                        if start_idx != -1 and end_idx != -1:
                            json_str = response_text[start_idx:end_idx]
                            data = json.loads(json_str)
                            
                            # Create SecurityAdvisory from parsed data
                            return SecurityAdvisory(
                                cve_id=data.get('cve_id', cve_id),
                                title=data.get('title', f'Vulnerability {cve_id}'),
                                description=data.get('description', 'No description available'),
                                severity=data.get('severity', 'Unknown'),
                                affected_products=data.get('affected_products', []),
                                published_date=data.get('published_date', datetime.now().strftime('%Y-%m-%d')),
                                references=data.get('references', []),
                                mitigation=data.get('mitigation'),
                                keywords=data.get('keywords', []),
                                confidence=0.8  # Default confidence for successful extraction
                            )
                    except Exception as parse_error:
                        logger.warning(f"Failed to parse LLM response for {cve_id}: {parse_error}")
                        continue
                    
            except Exception as e:
                logger.warning(f"Failed to scan {url}: {e}")
                continue
        
        # Return a basic advisory if no detailed data found
        return SecurityAdvisory(
            cve_id=cve_id,
            title=f"Vulnerability {cve_id}",
            description="CVE details could not be extracted",
            severity="Unknown",
            affected_products=[],
            published_date=datetime.now().strftime('%Y-%m-%d'),
            references=[f"https://cve.mitre.org/cgi-bin/cvename.cgi?name={cve_id}"],
            keywords=[],
            confidence=0.1
        )
    
    def search_keywords(self, keywords: List[str], source: str = "all") -> List[SecurityAdvisory]:
        """
        Search for cybersecurity information based on keywords
        
        Args:
            keywords: List of security-related keywords to search for
            source: Data source to search ("all", "cve", "advisories", "threat_intel")
            
        Returns:
            List of SecurityAdvisory objects matching the keywords
        """
        advisories = []
        
        # Generate search URLs and prompts for keyword scanning
        search_urls = self._generate_search_urls(keywords, source)
        
        for url, prompt in search_urls:
            try:
                result = self.ai_scraper.scrape(url, prompt)
                if result.success and result.data:
                    # Try to extract structured data from LLM response
                    try:
                        response_text = result.data.model_dump_json() if hasattr(result.data, 'model_dump_json') else str(result.data)
                        
                        import json
                        start_idx = response_text.find('{')
                        end_idx = response_text.rfind('}') + 1
                        
                        if start_idx != -1 and end_idx != -1:
                            json_str = response_text[start_idx:end_idx]
                            data = json.loads(json_str)
                            
                            # Create appropriate model based on source
                            if source == "threat_intel":
                                # This should return ThreatIntel, but we'll convert to SecurityAdvisory for now
                                advisory = SecurityAdvisory(
                                    title=data.get('title', f'Threat Intel: {", ".join(keywords)}'),
                                    description=data.get('description', 'Threat intelligence data'),
                                    severity="High",
                                    affected_products=[],
                                    published_date=data.get('published_date', datetime.now().strftime('%Y-%m-%d')),
                                    references=data.get('references', []),
                                    keywords=keywords,
                                    confidence=0.7
                                )
                            else:
                                advisory = SecurityAdvisory(
                                    cve_id=data.get('cve_id'),
                                    title=data.get('title', f'Advisory: {", ".join(keywords)}'),
                                    description=data.get('description', 'Security advisory'),
                                    severity=data.get('severity', 'Unknown'),
                                    affected_products=data.get('affected_products', []),
                                    published_date=data.get('published_date', datetime.now().strftime('%Y-%m-%d')),
                                    references=data.get('references', []),
                                    mitigation=data.get('mitigation'),
                                    keywords=keywords,
                                    confidence=0.8
                                )
                            
                            advisories.append(advisory)
                            
                    except Exception as parse_error:
                        logger.warning(f"Failed to parse response from {url}: {parse_error}")
                        continue
                    
            except Exception as e:
                logger.error(f"Keyword search failed for {url}: {e}")
        
        return advisories
    
    def _generate_search_urls(self, keywords: List[str], source: str) -> List[tuple]:
        """Generate search URLs and prompts for keyword scanning"""
        base_urls = []
        keyword_query = "+".join(keywords)
        
        if source in ["all", "cve"]:
            base_urls.append((
                f"https://cve.mitre.org/cgi-bin/cvekey.cgi?keyword={keyword_query}",
                get_cybersecurity_prompt("cve_analysis")
            ))
        
        if source in ["all", "advisories"]:
            base_urls.append((
                f"https://www.us-cert.gov/ncas/search?search_api_views_fulltext={keyword_query}",
                get_cybersecurity_prompt("security_advisory_analysis")
            ))
        
        if source in ["all", "threat_intel"]:
            base_urls.append((
                f"https://otx.alienvault.com/browse/pulses?q={keyword_query}",
                get_cybersecurity_prompt("threat_intel_extraction")
            ))
        
        return base_urls
    
    def _convert_to_security_advisory(self, match_data: Any, cve_id: str = None) -> SecurityAdvisory:
        """Convert generic match data to security advisory format"""
        return SecurityAdvisory(
            cve_id=cve_id,
            title=getattr(match_data, 'tournament', 'Unknown Vulnerability'),
            description=getattr(match_data, 'score', 'No description available'),
            severity=getattr(match_data, 'surface', 'Unknown'),
            affected_products=[getattr(match_data, 'player1', 'Unknown'), getattr(match_data, 'player2', 'Unknown')],
            published_date=getattr(match_data, 'date', datetime.now().strftime('%Y-%m-%d')),
            references=[],
            keywords=[],
            confidence=getattr(match_data, 'confidence', 0.5)
        )
    
    def build_knowledge_base(self, keywords: List[str], max_results: int = 50) -> Dict[str, Any]:
        """
        Build a comprehensive knowledge base from multiple cybersecurity sources
        
        Args:
            keywords: Security keywords to research
            max_results: Maximum number of results to collect
            
        Returns:
            Structured knowledge base with categorized information
        """
        knowledge_base = {
            "vulnerabilities": [],
            "threat_intel": [],
            "advisories": [],
            "keywords": keywords,
            "generated_at": datetime.now().isoformat()
        }
        
        # Scan for vulnerabilities
        vuln_results = self.search_keywords(keywords, source="cve")
        knowledge_base["vulnerabilities"] = [vuln.dict() for vuln in vuln_results[:max_results//2]]
        
        # Scan for threat intelligence
        threat_results = self.search_keywords(keywords, source="threat_intel")
        # Convert SecurityAdvisory objects to ThreatIntel format for threat_intel section
        knowledge_base["threat_intel"] = [
            {
                "ioc_type": "URL",  # Default type
                "ioc_value": threat.title,
                "threat_actor": "Unknown",
                "campaign": ", ".join(keywords),
                "first_seen": threat.published_date,
                "last_seen": threat.published_date,
                "confidence": threat.confidence
            } for threat in threat_results[:max_results//4]
        ]
        
        # Scan for security advisories
        advisory_results = self.search_keywords(keywords, source="advisories")
        knowledge_base["advisories"] = [adv.dict() for adv in advisory_results[:max_results//4]]
        
        return knowledge_base


# Example usage functions
def scan_multiple_cves(cve_list: List[str]) -> Dict[str, Optional[SecurityAdvisory]]:
    """Scan multiple CVE IDs and return results"""
    scraper = CyberSecurityScraper()
    results = {}
    
    for cve_id in cve_list:
        print(f"Scanning {cve_id}...")
        results[cve_id] = scraper.scan_cve(cve_id)
    
    return results


def create_cybersecurity_report(keywords: List[str]) -> Dict[str, Any]:
    """Generate comprehensive cybersecurity report for given keywords"""
    scraper = CyberSecurityScraper()
    
    print(f"Building knowledge base for keywords: {', '.join(keywords)}")
    knowledge_base = scraper.build_knowledge_base(keywords)
    
    # Generate summary statistics
    total_findings = (
        len(knowledge_base["vulnerabilities"]) +
        len(knowledge_base["threat_intel"]) + 
        len(knowledge_base["advisories"])
    )
    
    knowledge_base["summary"] = {
        "total_findings": total_findings,
        "vulnerabilities_count": len(knowledge_base["vulnerabilities"]),
        "threat_intel_count": len(knowledge_base["threat_intel"]),
        "advisories_count": len(knowledge_base["advisories"])
    }
    
    return knowledge_base