"""
Complete cybersecurity website scanner with knowledge base creation
"""
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

# Add the parent directory to the path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from cybersecurity_scraper import CyberSecurityScraper, create_cybersecurity_report, scan_multiple_cves
from cybersecurity_db import CyberSecurityDB
from cybersecurity_prompts import get_cybersecurity_prompt


class CyberSecurityScanner:
    """
    Complete cybersecurity scanning and research system
    """
    
    def __init__(self, db_path: str = "cybersecurity_kb.db"):
        self.scraper = CyberSecurityScraper(llm="ollama", model="llama2")
        self.db = CyberSecurityDB(db_path)
    
    def scan_cve_batch(self, cve_list: List[str]) -> Dict[str, Any]:
        """
        Scan multiple CVEs and save to database
        """
        print(f"🔍 Scanning {len(cve_list)} CVEs...")
        results = scan_multiple_cves(cve_list)
        
        saved_count = 0
        for cve_id, advisory in results.items():
            if advisory:
                if self.db.save_advisory(advisory):
                    saved_count += 1
                    print(f"✅ Saved {cve_id}")
                else:
                    print(f"❌ Failed to save {cve_id}")
            else:
                print(f"⚠️  No data for {cve_id}")
        
        return {
            "total_scanned": len(cve_list),
            "successful_scrapes": len([r for r in results.values() if r]),
            "saved_to_db": saved_count,
            "timestamp": datetime.now().isoformat()
        }
    
    def research_keywords(self, keywords: List[str], save_to_db: bool = True) -> Dict[str, Any]:
        """
        Conduct comprehensive research on security keywords
        """
        print(f"🔬 Researching keywords: {', '.join(keywords)}")
        
        # Build knowledge base
        knowledge_base = create_cybersecurity_report(keywords)
        
        # Save to database
        if save_to_db:
            self.db.save_research_session(keywords, knowledge_base)
            print("💾 Research session saved to database")
        
        # Generate summary report
        report = self._generate_research_report(knowledge_base, keywords)
        
        return report
    
    def _generate_research_report(self, knowledge_base: Dict[str, Any], keywords: List[str]) -> Dict[str, Any]:
        """Generate human-readable research report"""
        summary = knowledge_base.get("summary", {})
        
        report = {
            "research_report": {
                "title": f"Cybersecurity Research: {', '.join(keywords)}",
                "generated_at": knowledge_base.get("generated_at"),
                "executive_summary": {
                    "total_findings": summary.get("total_findings", 0),
                    "vulnerabilities": summary.get("vulnerabilities_count", 0),
                    "threat_intelligence": summary.get("threat_intel_count", 0),
                    "advisories": summary.get("advisories_count", 0)
                },
                "key_findings": self._extract_key_findings(knowledge_base),
                "recommendations": self._generate_recommendations(knowledge_base),
                "raw_data": knowledge_base
            }
        }
        
        return report
    
    def _extract_key_findings(self, knowledge_base: Dict[str, Any]) -> List[str]:
        """Extract key findings from research data"""
        key_findings = []
        
        # Analyze vulnerabilities
        vulns = knowledge_base.get("vulnerabilities", [])
        if vulns:
            critical_vulns = [v for v in vulns if v.get("severity", "").lower() in ["critical", "high"]]
            if critical_vulns:
                key_findings.append(f"Found {len(critical_vulns)} critical/high severity vulnerabilities")
        
        # Analyze threat intelligence
        threats = knowledge_base.get("threat_intel", [])
        if threats:
            key_findings.append(f"Identified {len(threats)} threat intelligence indicators")
        
        return key_findings
    
    def _generate_recommendations(self, knowledge_base: Dict[str, Any]) -> List[str]:
        """Generate security recommendations based on findings"""
        recommendations = []
        
        vulns = knowledge_base.get("vulnerabilities", [])
        if vulns:
            recommendations.append("Review and patch identified vulnerabilities")
            recommendations.append("Monitor affected systems for exploitation attempts")
        
        threats = knowledge_base.get("threat_intel", [])
        if threats:
            recommendations.append("Add identified IOCs to security monitoring systems")
            recommendations.append("Update threat detection rules based on findings")
        
        if vulns or threats:
            recommendations.append("Conduct security awareness training for relevant teams")
            recommendations.append("Review and update incident response procedures")
        
        return recommendations
    
    def generate_markdown_report(self, report: Dict[str, Any], output_path: str) -> None:
        """Generate Markdown report from research findings"""
        research_report = report.get("research_report", {})
        executive = research_report.get("executive_summary", {})
        
        markdown_content = f"""# {research_report.get('title', 'Cybersecurity Research Report')}

**Generated:** {research_report.get('generated_at', 'Unknown')}

## Executive Summary

- **Total Findings:** {executive.get('total_findings', 0)}
- **Vulnerabilities:** {executive.get('vulnerabilities', 0)}
- **Threat Intelligence:** {executive.get('threat_intelligence', 0)} 
- **Advisories:** {executive.get('advisories', 0)}

## Key Findings

{chr(10).join(f"- {finding}" for finding in research_report.get('key_findings', []))}

## Recommendations

{chr(10).join(f"- {rec}" for rec in research_report.get('recommendations', []))}

## Detailed Findings

### Vulnerabilities
```json
{json.dumps(report['research_report']['raw_data'].get('vulnerabilities', []), indent=2)}
```

### Threat Intelligence
```json
{json.dumps(report['research_report']['raw_data'].get('threat_intel', []), indent=2)}
```

### Security Advisories  
```json
{json.dumps(report['research_report']['raw_data'].get('advisories', []), indent=2)}
```
"""
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        print(f"📄 Markdown report saved to: {output_path}")


# Example usage
def main():
    """Run complete cybersecurity scanning example"""
    scanner = CyberSecurityScanner()
    
    # Example 1: Scan specific CVEs
    print("=== CVE Scanning Example ===")
    cve_list = ["CVE-2024-1234", "CVE-2023-4863", "CVE-2023-38545"]
    scan_results = scanner.scan_cve_batch(cve_list)
    print(f"Scan results: {scan_results}")
    
    # Example 2: Research security keywords
    print("\n=== Keyword Research Example ===")
    keywords = ["log4j", "ransomware", "zero-day"]
    research_report = scanner.research_keywords(keywords)
    
    # Generate markdown report
    scanner.generate_markdown_report(research_report, "cybersecurity_research_report.md")
    
    # Example 3: Show database contents
    print("\n=== Database Summary ===")
    recent_sessions = scanner.db.get_recent_research_sessions(5)
    print(f"Recent research sessions: {len(recent_sessions)}")
    
    for session in recent_sessions:
        print(f"- {session['keywords']}: {session['findings_count']} findings")


if __name__ == "__main__":
    main()