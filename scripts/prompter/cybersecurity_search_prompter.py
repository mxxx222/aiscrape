"""
Cybersecurity search prompter - specialized prompts for security research and content generation
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import json


class CybersecuritySearchPrompter:
    """
    Specialized prompter for cybersecurity search and research tasks
    """
    
    def __init__(self):
        self.search_templates = self._load_search_templates()
        self.analysis_frameworks = self._load_analysis_frameworks()
    
    def _load_search_templates(self) -> Dict[str, Dict[str, Any]]:
        """Load specialized search prompt templates"""
        return {
            "threat_intel_search": {
                "system": """You are a threat intelligence analyst. Analyze cybersecurity content and extract structured threat intelligence.""",
                "user": """Analyze this cybersecurity content and extract threat intelligence:

CONTENT:
{content}

EXTRACTION REQUIREMENTS:
- Identify Indicators of Compromise (IOCs)
- Extract threat actor information
- Note attack techniques (MITRE ATT&CK)
- Document malware families
- Capture campaign details
- Assess confidence levels

Return structured JSON with threat intelligence data."""
            },
            
            "vulnerability_search": {
                "system": """You are a vulnerability researcher. Extract vulnerability information from technical content.""",
                "user": """Extract vulnerability information from this content:

CONTENT:
{content}

EXTRACTION FIELDS:
- Vulnerability identifiers (CVE, CWE)
- Affected products/versions
- Severity assessment
- Exploitation details
- Mitigation strategies
- Patch information
- References

Return structured vulnerability data in JSON format."""
            },
            
            "incident_analysis": {
                "system": """You are an incident responder. Analyze security incident reports and extract key findings.""",
                "user": """Analyze this security incident content:

CONTENT:
{content}

ANALYSIS REQUIREMENTS:
- Incident timeline
- Attack vectors
- Impact assessment
- Containment actions
- Root cause analysis
- Lessons learned
- Recommendations

Provide structured incident analysis in JSON."""
            },
            
            "security_trends": {
                "system": """You are a cybersecurity trends analyst. Identify and analyze emerging security trends.""",
                "user": """Analyze this content for cybersecurity trends:

CONTENT:
{content}

TREND ANALYSIS:
- Emerging threats
- New attack techniques
- Defense innovations
- Industry shifts
- Risk implications
- Future predictions

Return structured trend analysis in JSON."""
            }
        }
    
    def _load_analysis_frameworks(self) -> Dict[str, List[str]]:
        """Load cybersecurity analysis frameworks"""
        return {
            "mitre_attack": [
                "Initial Access", "Execution", "Persistence", "Privilege Escalation",
                "Defense Evasion", "Credential Access", "Discovery", "Lateral Movement",
                "Collection", "Command and Control", "Exfiltration", "Impact"
            ],
            "kill_chain": [
                "Reconnaissance", "Weaponization", "Delivery", "Exploitation",
                "Installation", "Command & Control", "Actions on Objectives"
            ],
            "nist_csf": [
                "Identify", "Protect", "Detect", "Respond", "Recover"
            ],
            "owasp_top_10": [
                "Broken Access Control", "Cryptographic Failures", "Injection",
                "Insecure Design", "Security Misconfiguration", "Vulnerable Components",
                "Identification Failures", "Software Data Integrity", "Security Logging",
                "Server-Side Request Forgery"
            ]
        }
    
    def generate_search_prompt(self, 
                             search_type: str,
                             content: str,
                             framework: str = None) -> Dict[str, str]:
        """
        Generate specialized search prompt for cybersecurity content
        
        Args:
            search_type: Type of search analysis
            content: Content to analyze
            framework: Analysis framework to apply
            
        Returns:
            Search prompt dictionary
        """
        template = self.search_templates.get(search_type)
        if not template:
            raise ValueError(f"Unknown search type: {search_type}")
        
        user_prompt = template["user"].format(content=content)
        
        # Add framework guidance if specified
        if framework and framework in self.analysis_frameworks:
            framework_steps = self.analysis_frameworks[framework]
            user_prompt += f"\n\nUse {framework} framework with these phases: {', '.join(framework_steps)}"
        
        return {
            "system_prompt": template["system"],
            "user_prompt": user_prompt,
            "metadata": {
                "search_type": search_type,
                "framework": framework,
                "content_length": len(content),
                "timestamp": datetime.now().isoformat()
            }
        }
    
    def create_research_workflow(self, 
                               topic: str,
                               research_questions: List[str]) -> List[Dict[str, str]]:
        """
        Create research workflow with multiple analysis steps
        
        Args:
            topic: Research topic
            research_questions: List of research questions
            
        Returns:
            Sequence of research prompts
        """
        workflow_prompts = []
        
        # Initial research prompt
        initial_prompt = {
            "system_prompt": "You are a cybersecurity research assistant.",
            "user_prompt": f"""Conduct initial research on: {topic}

Research Objectives:
{chr(10).join(f'- {q}' for q in research_questions)}

Provide comprehensive overview and identify key areas for deeper analysis."""
        }
        workflow_prompts.append(initial_prompt)
        
        # Analysis prompts for each research question
        for i, question in enumerate(research_questions, 1):
            analysis_prompt = {
                "system_prompt": "You are a cybersecurity research analyst.",
                "user_prompt": f"""Deep dive analysis for research question {i}: {question}

Provide detailed analysis including:
- Technical details
- Real-world examples
- Impact assessment
- Defense recommendations
- Future implications"""
            }
            workflow_prompts.append(analysis_prompt)
        
        # Synthesis prompt
        synthesis_prompt = {
            "system_prompt": "You are a cybersecurity research synthesizer.",
            "user_prompt": f"""Synthesize all research findings about {topic}.

Create comprehensive synthesis including:
- Executive summary
- Key findings per research question
- Overall conclusions
- Strategic recommendations
- Future research directions"""
        }
        workflow_prompts.append(synthesis_prompt)
        
        return workflow_prompts
    
    def generate_content_creation_prompts(self,
                                        research_data: Dict[str, Any],
                                        output_formats: List[str]) -> List[Dict[str, str]]:
        """
        Generate prompts for creating different content formats from research
        
        Args:
            research_data: Research findings
            output_formats: Desired output formats
            
        Returns:
            Content creation prompts
        """
        content_prompts = []
        
        format_templates = {
            "technical_report": {
                "system": "You are a technical cybersecurity writer.",
                "user": """Create technical report from this research:

RESEARCH DATA:
{research_data}

REPORT REQUIREMENTS:
- Executive summary
- Technical analysis
- Methodology
- Findings
- Recommendations
- Appendices with detailed data"""
            },
            "executive_brief": {
                "system": "You are a CISO and executive communicator.",
                "user": """Create executive brief from this research:

RESEARCH DATA:
{research_data}

BRIEF REQUIREMENTS:
- One-page maximum
- Business impact focus
- Risk assessment
- Strategic recommendations
- Action items"""
            },
            "blog_post": {
                "system": "You are a cybersecurity blogger and educator.",
                "user": """Create engaging blog post from this research:

RESEARCH DATA:
{research_data}

BLOG REQUIREMENTS:
- Engaging introduction
- Clear explanations
- Practical examples
- Actionable advice
- Call to action"""
            },
            "presentation": {
                "system": "You are a cybersecurity presenter and trainer.",
                "user": """Create presentation slides from this research:

RESEARCH DATA:
{research_data}

PRESENTATION REQUIREMENTS:
- Title slide
- Agenda
- Key findings slides
- Technical details slides
- Recommendations slides
- Q&A slide"""
            }
        }
        
        for output_format in output_formats:
            if output_format in format_templates:
                template = format_templates[output_format]
                prompt = {
                    "system_prompt": template["system"],
                    "user_prompt": template["user"].format(research_data=json.dumps(research_data, indent=2))
                }
                content_prompts.append(prompt)
        
        return content_prompts