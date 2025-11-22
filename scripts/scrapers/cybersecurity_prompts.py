"""
Specialized prompts for cybersecurity web scraping and analysis
"""

CYBERSECURITY_PROMPTS = {
    "cve_analysis": """
You are a cybersecurity analyst specializing in vulnerability assessment. 
Extract the following information from the CVE details:

REQUIRED FIELDS:
- CVE ID: The vulnerability identifier
- Title: Brief vulnerability title
- Description: Detailed technical description
- Severity: CVSS score and severity level (Critical/High/Medium/Low)
- Affected Products: List of vulnerable software/products with versions
- Impact: Potential consequences of exploitation
- Mitigation: Available patches, workarounds, or mitigation steps
- References: Links to advisories, patches, or technical details
- Published Date: When the CVE was published

EXTRACTION GUIDELINES:
1. Be precise with version numbers and affected configurations
2. Note any exploitation activity or known attacks
3. Extract CVSS vector if available
4. Identify the vulnerability type (XSS, RCE, SQLi, etc.)
5. Look for patch availability and timelines

Return valid JSON format with the extracted information.
""",

    "threat_intel_extraction": """
You are a threat intelligence analyst. Extract Indicators of Compromise (IOCs) and related threat data:

REQUIRED FIELDS:
- IOC Type: IP, Domain, URL, Hash, Email, etc.
- IOC Value: The actual indicator
- Threat Actor: Associated APT group or threat actor name
- Campaign: Related attack campaign name
- First Seen: Initial observation date
- Last Seen: Most recent observation date
- Confidence: Reliability score (0.0-1.0)
- Context: Additional context or TTPs (Tactics, Techniques, Procedures)

EXTRACTION GUIDELINES:
1. Validate IOC formats (MD5/SHA256 hashes, valid IPs, domains)
2. Note any relationships between IOCs
3. Extract MITRE ATT&CK techniques if mentioned
4. Capture any malware family associations
5. Document detection and prevention recommendations

Return valid JSON format with structured threat intelligence.
""",

    "security_advisory_analysis": """
You are a security operations analyst. Extract critical information from security advisories:

REQUIRED FIELDS:
- Advisory ID: Unique identifier for the advisory
- Title: Advisory title and summary
- Threat Description: Detailed threat analysis
- Impacted Systems: Affected platforms, software, and versions
- Severity Level: Risk assessment (Critical/High/Medium/Low)
- Indicators of Compromise: Any provided IOCs
- Mitigation Steps: Recommended actions and patches
- References: Links to additional resources
- Publication Date: Advisory release date

EXTRACTION GUIDELINES:
1. Prioritize actionable mitigation steps
2. Extract any detection rules or SIEM queries
3. Note any exploitability information
4. Capture timeline of events if available
5. Identify any required immediate actions

Return valid JSON format with the advisory details.
""",

    "keyword_research": """
You are conducting cybersecurity threat research. Analyze the content and extract relevant security information related to these keywords: {keywords}

RESEARCH FOCUS:
1. Identify vulnerabilities, exploits, or threats related to the keywords
2. Extract any Indicators of Compromise (IOCs)
3. Note affected systems or software
4. Capture mitigation recommendations
5. Document any threat actors or campaigns
6. Extract severity assessments
7. Note publication dates and timelines

Return structured JSON with categorized findings including:
- vulnerabilities: List of related CVEs or vulnerabilities
- threats: Threat intelligence findings
- advisories: Security advisory information
- recommendations: Security recommendations
- keywords: Relevant security keywords discovered
"""
}

def get_cybersecurity_prompt(prompt_type: str, **kwargs) -> str:
    """Get specialized cybersecurity prompt with formatting"""
    prompt_template = CYBERSECURITY_PROMPTS.get(prompt_type)
    if not prompt_template:
        raise ValueError(f"Unknown prompt type: {prompt_type}")
    
    return prompt_template.format(**kwargs)