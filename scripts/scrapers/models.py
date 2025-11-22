"""
Pydantic models for scraped data and results
"""
from typing import Optional, Dict, Any, List, Literal
from datetime import datetime
from pydantic import BaseModel, Field, field_validator, ConfigDict


class MatchData(BaseModel):
    """Tennis match data model"""
    player1: str = Field(..., description="First player name")
    player2: str = Field(..., description="Second player name")
    score: str = Field(..., description="Match score (e.g., '6-4 6-3')")
    tournament: str = Field(..., description="Tournament name")
    date: str = Field(..., description="Match date")
    surface: str = Field(..., description="Court surface")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Extraction confidence score")

    @field_validator('score')
    @classmethod
    def validate_score_format(cls, v):
        """Basic score format validation"""
        if not any(char.isdigit() for char in v):
            raise ValueError('Score must contain numbers')
        return v


class ScrapingResult(BaseModel):
    """Result container for scraping operations"""
    success: bool = Field(..., description="Whether scraping was successful")
    data: Optional[Any] = Field(None, description="Extracted data (can be MatchData, SecurityAdvisory, etc.)")
    url: str = Field(..., description="Source URL")
    duration: float = Field(..., description="Scraping duration in seconds")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )


class LLMRequest(BaseModel):
    """LLM request for data extraction"""
    url: str
    html_content: str
    prompt: str
    model: str
    temperature: float = 0.1
    max_tokens: int = 1000


class SecurityAdvisory(BaseModel):
    """CVE, security bulletins, patch notes"""
    advisory_id: str = Field(..., description="CVE ID, GHSA ID, or advisory identifier")
    title: str = Field(..., description="Vulnerability title")
    severity: Literal["critical", "high", "medium", "low", "info"] = Field(..., description="Severity level")
    cvss_score: Optional[float] = Field(None, ge=0.0, le=10.0, description="CVSS score")
    affected_products: List[str] = Field(default_factory=list, description="Affected products and versions")
    published_date: datetime = Field(..., description="Publication date")
    description: str = Field(..., description="Detailed vulnerability description")
    mitigation: Optional[str] = Field(None, description="Mitigation recommendations")
    references: List[str] = Field(default_factory=list, description="Reference URLs")
    keywords: List[str] = Field(default_factory=list, description="Security keywords")
    confidence: float = Field(default=0.8, ge=0.0, le=1.0, description="Extraction confidence")


class ThreatIntel(BaseModel):
    """IOCs, malware samples, threat actors"""
    ioc_type: Literal["ip", "domain", "hash", "url", "email", "file"] = Field(..., description="IOC type")
    ioc_value: str = Field(..., description="IOC value")
    threat_type: str = Field(..., description="Type of threat (malware, phishing, c2, etc.)")
    first_seen: Optional[datetime] = Field(None, description="First observed date")
    last_seen: Optional[datetime] = Field(None, description="Last observed date")
    confidence: float = Field(default=0.7, ge=0.0, le=1.0, description="Confidence score")
    tags: List[str] = Field(default_factory=list, description="Threat tags")
    source: Optional[str] = Field(None, description="Intelligence source")


class ExploitData(BaseModel):
    """Public exploits, PoCs"""
    exploit_id: str = Field(..., description="Exploit identifier")
    cve_id: Optional[str] = Field(None, description="Associated CVE ID")
    title: str = Field(..., description="Exploit title")
    platform: str = Field(..., description="Target platform")
    exploit_type: Literal["remote", "local", "webapp", "dos", "privilege_escalation"] = Field(..., description="Exploit type")
    disclosure_date: datetime = Field(..., description="Disclosure date")
    source_url: str = Field(..., description="Source URL")
    code_snippet: Optional[str] = Field(None, description="Code snippet if available")
    author: Optional[str] = Field(None, description="Exploit author")
    confidence: float = Field(default=0.9, ge=0.0, le=1.0, description="Extraction confidence")


class ProductData(BaseModel):
    """Software/product information"""
    name: str = Field(..., description="Product name")
    vendor: str = Field(..., description="Vendor/organization")
    version: Optional[str] = Field(None, description="Version information")
    category: str = Field(..., description="Product category")
    description: Optional[str] = Field(None, description="Product description")
    download_url: Optional[str] = Field(None, description="Download URL")
    last_updated: Optional[datetime] = Field(None, description="Last update date")


class NewsArticle(BaseModel):
    """Security news and articles"""
    title: str = Field(..., description="Article title")
    summary: str = Field(..., description="Article summary")
    published_date: datetime = Field(..., description="Publication date")
    author: Optional[str] = Field(None, description="Article author")
    source: str = Field(..., description="News source")
    url: str = Field(..., description="Article URL")
    tags: List[str] = Field(default_factory=list, description="Article tags")
    relevance_score: float = Field(default=0.5, ge=0.0, le=1.0, description="Relevance to cybersecurity")