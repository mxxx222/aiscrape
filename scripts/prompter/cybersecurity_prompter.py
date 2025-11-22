"""
Cybersecurity LLM Prompter Machine - Advanced prompt engineering for security content generation
"""
from typing import Dict, List, Any, Optional
from datetime import datetime
import json
import re
from pathlib import Path
from enum import Enum


class PromptType(Enum):
    ARTICLE_GENERATION = "article_generation"
    THREAT_ANALYSIS = "threat_analysis"
    VULNERABILITY_RESEARCH = "vulnerability_research"
    SECURITY_REPORT = "security_report"
    IOC_ANALYSIS = "ioc_analysis"
    INCIDENT_RESPONSE = "incident_response"


class CybersecurityPrompter:
    """
    Advanced LLM prompter machine for cybersecurity content generation
    """
    
    def __init__(self, base_model: str = "llama2"):
        self.base_model = base_model
        self.prompt_templates = self._load_prompt_templates()
        self.conversation_history = []
    
    def _load_prompt_templates(self) -> Dict[str, Dict[str, Any]]:
        """Load cybersecurity-specific prompt templates"""
        return {
            "threat_intelligence_article": {
                "system_prompt": """You are a senior cybersecurity threat intelligence analyst with 15+ years of experience.
Your expertise includes APT groups, malware analysis, threat hunting, and strategic intelligence.

WRITING GUIDELINES:
- Maintain professional, authoritative tone
- Include actionable intelligence
- Reference specific IOCs and TTPs
- Use MITRE ATT&CK framework for categorization
- Provide concrete defense recommendations
- Include real-world examples when possible
- Structure with clear sections and headings""",
                "user_template": """Generate a comprehensive threat intelligence article about {topic}.

ARTICLE REQUIREMENTS:
Title: {title}
Target Audience: {audience}
Technical Level: {technical_level}
Length: {length} words

KEY SECTIONS TO INCLUDE:
1. Executive Summary
2. Threat Analysis
3. Technical Details
4. MITRE ATT&CK Mapping
5. Detection Recommendations
6. Mitigation Strategies
7. References & IOCs

ADDITIONAL CONTEXT:
{additional_context}

Generate the article in Markdown format:"""
            },
            
            "vulnerability_analysis": {
                "system_prompt": """You are a vulnerability researcher and penetration tester specializing in application security.
You have deep expertise in vulnerability discovery, exploitation, and mitigation.

ANALYSIS GUIDELINES:
- Be technically precise and detailed
- Include CVSS scoring and impact analysis
- Provide proof-of-concept examples when relevant
- Discuss exploitation prerequisites
- Offer multiple mitigation options
- Reference CWE classifications""",
                "user_template": """Analyze the {vulnerability_type} vulnerability: {vulnerability_name}

ANALYSIS REQUIREMENTS:
- CVE ID: {cve_id}
- Affected Systems: {affected_systems}
- Severity Level: {severity}

REQUIRED SECTIONS:
1. Vulnerability Overview
2. Technical Deep Dive
3. Exploitation Scenarios
4. Impact Assessment
5. Detection Methods
6. Mitigation Steps
7. Patch Information

CONTEXT:
{technical_context}

Generate detailed vulnerability analysis:"""
            },
            
            "incident_response_report": {
                "system_prompt": """You are a CISO and incident response commander with extensive experience in cyber incident management.
You excel at creating clear, actionable incident reports for technical and executive audiences.

REPORTING GUIDELINES:
- Maintain factual, objective tone
- Include timeline of events
- Provide severity assessment
- Document containment actions
- List lessons learned
- Recommend process improvements""",
                "user_template": """Create an incident response report for: {incident_type}

INCIDENT DETAILS:
- Discovery Date: {discovery_date}
- Affected Systems: {affected_systems}
- Initial Impact: {initial_impact}

REPORT STRUCTURE:
1. Executive Summary
2. Incident Timeline
3. Technical Analysis
4. Containment Actions
5. Root Cause Analysis
6. Lessons Learned
7. Recommendations

ADDITIONAL INFORMATION:
{incident_details}

Generate professional incident response report:"""
            },
            
            "security_policy_draft": {
                "system_prompt": """You are a cybersecurity policy expert and governance consultant.
You specialize in creating practical, enforceable security policies aligned with industry standards.

POLICY GUIDELINES:
- Use clear, enforceable language
- Reference compliance frameworks (NIST, ISO27001, CIS)
- Include roles and responsibilities
- Define enforcement mechanisms
- Provide implementation guidance""",
                "user_template": """Draft a {policy_type} security policy for {organization_type}.

POLICY PARAMETERS:
- Scope: {policy_scope}
- Compliance: {compliance_frameworks}
- Enforcement: {enforcement_level}

REQUIRED SECTIONS:
1. Purpose & Scope
2. Policy Statements
3. Roles & Responsibilities
4. Compliance Requirements
5. Enforcement & Exceptions
6. Review & Update Process

CONTEXT:
{policy_context}

Generate comprehensive security policy:"""
            }
        }
    
    def generate_prompt(self, 
                       prompt_type: str,
                       variables: Dict[str, str],
                       style: str = "professional",
                       tone: str = "authoritative") -> Dict[str, str]:
        """
        Generate advanced cybersecurity prompt with templating
        
        Args:
            prompt_type: Type of prompt to generate
            variables: Dictionary of variables for template
            style: Writing style (professional, technical, executive)
            tone: Tone of voice (authoritative, advisory, urgent)
            
        Returns:
            Dictionary with system and user prompts
        """
        template = self.prompt_templates.get(prompt_type)
        if not template:
            raise ValueError(f"Unknown prompt type: {prompt_type}")
        
        # Apply style and tone modifications
        system_prompt = self._apply_style_tone(template["system_prompt"], style, tone)
        user_prompt = self._apply_style_tone(template["user_template"], style, tone)
        
        # Fill template variables
        user_prompt = user_prompt.format(**variables)
        
        return {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "metadata": {
                "prompt_type": prompt_type,
                "style": style,
                "tone": tone,
                "generated_at": datetime.now().isoformat(),
                "model": self.base_model
            }
        }
    
    def _apply_style_tone(self, prompt: str, style: str, tone: str) -> str:
        """Apply style and tone modifications to prompt"""
        style_modifiers = {
            "professional": "Maintain professional, evidence-based analysis",
            "technical": "Include deep technical details and specifications",
            "executive": "Focus on business impact and strategic recommendations",
            "educational": "Explain concepts clearly for learning purposes"
        }
        
        tone_modifiers = {
            "authoritative": "Write with confidence and expertise",
            "advisory": "Provide balanced, cautious recommendations",
            "urgent": "Emphasize immediate actions and time sensitivity",
            "neutral": "Maintain objective, unbiased perspective"
        }
        
        modifiers = []
        if style in style_modifiers:
            modifiers.append(style_modifiers[style])
        if tone in tone_modifiers:
            modifiers.append(tone_modifiers[tone])
        
        if modifiers:
            prompt += f"\n\nSTYLE & TONE: {'. '.join(modifiers)}."
        
        return prompt
    
    def create_article_prompt(self,
                            topic: str,
                            title: str,
                            audience: str = "security professionals",
                            technical_level: str = "intermediate",
                            length: int = 1500,
                            additional_context: str = "") -> Dict[str, str]:
        """Specialized method for article generation prompts"""
        variables = {
            "topic": topic,
            "title": title,
            "audience": audience,
            "technical_level": technical_level,
            "length": length,
            "additional_context": additional_context
        }
        
        return self.generate_prompt("threat_intelligence_article", variables)
    
    def create_vulnerability_prompt(self,
                                  vulnerability_name: str,
                                  vulnerability_type: str,
                                  cve_id: str = "Unknown",
                                  affected_systems: str = "Various",
                                  severity: str = "Unknown",
                                  technical_context: str = "") -> Dict[str, str]:
        """Specialized method for vulnerability analysis prompts"""
        variables = {
            "vulnerability_name": vulnerability_name,
            "vulnerability_type": vulnerability_type,
            "cve_id": cve_id,
            "affected_systems": affected_systems,
            "severity": severity,
            "technical_context": technical_context
        }
        
        return self.generate_prompt("vulnerability_analysis", variables)
    
    def batch_generate_prompts(self, 
                              prompt_requests: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """Generate multiple prompts in batch"""
        results = []
        
        for request in prompt_requests:
            try:
                prompt_type = request["prompt_type"]
                variables = request["variables"]
                style = request.get("style", "professional")
                tone = request.get("tone", "authoritative")
                
                result = self.generate_prompt(prompt_type, variables, style, tone)
                results.append(result)
                
            except Exception as e:
                print(f"Failed to generate prompt for {request}: {e}")
                continue
        
        return results


class SuperPrompterMachine:
    """
    Advanced prompter with chain-of-thought, iterative refinement, and multi-step prompting
    """
    
    def __init__(self, base_prompter: CybersecurityPrompter):
        self.base_prompter = base_prompter
        self.thinking_chains = {}
    
    def chain_of_thought_prompting(self, 
                                 initial_prompt: Dict[str, str],
                                 steps: List[str]) -> List[Dict[str, str]]:
        """
        Generate chain-of-thought prompts for complex reasoning
        
        Args:
            initial_prompt: Starting prompt
            steps: List of reasoning steps
            
        Returns:
            Sequence of prompts for step-by-step reasoning
        """
        chain_prompts = [initial_prompt]
        
        for i, step in enumerate(steps, 1):
            step_prompt = {
                "system_prompt": initial_prompt["system_prompt"],
                "user_prompt": f"""Based on previous analysis, now {step}
                
Continue the chain of thought reasoning. Provide detailed analysis for this specific aspect."""
            }
            chain_prompts.append(step_prompt)
        
        return chain_prompts
    
    def iterative_refinement(self,
                           base_prompt: Dict[str, str],
                           refinement_focus: List[str],
                           max_iterations: int = 3) -> List[Dict[str, str]]:
        """
        Generate prompts for iterative content refinement
        
        Args:
            base_prompt: Initial prompt
            refinement_focus: Areas to refine
            max_iterations: Maximum refinement cycles
            
        Returns:
            Sequence of refinement prompts
        """
        refinement_prompts = [base_prompt]
        
        for iteration in range(1, max_iterations + 1):
            for focus in refinement_focus:
                refine_prompt = {
                    "system_prompt": base_prompt["system_prompt"],
                    "user_prompt": f"""Refine the previous content with focus on: {focus}

ITERATION {iteration} REFINEMENT:
- Improve technical accuracy
- Enhance clarity and structure
- Strengthen evidence and examples
- Ensure actionable recommendations
- Verify comprehensive coverage"""
                }
                refinement_prompts.append(refine_prompt)
        
        return refinement_prompts
    
    def multi_angle_analysis(self,
                           topic: str,
                           perspectives: List[str]) -> List[Dict[str, str]]:
        """
        Generate prompts for analyzing topic from multiple perspectives
        
        Args:
            topic: Analysis topic
            perspectives: Different analytical angles
            
        Returns:
            Prompts for multi-perspective analysis
        """
        analysis_prompts = []
        
        for perspective in perspectives:
            variables = {
                "topic": topic,
                "title": f"{topic} - {perspective} Analysis",
                "audience": "security professionals",
                "technical_level": "advanced",
                "length": 1000,
                "additional_context": f"Focus specifically on {perspective} aspects"
            }
            
            prompt = self.base_prompter.create_article_prompt(**variables)
            analysis_prompts.append(prompt)
        
        return analysis_prompts


class PromptManager:
    """
    Manage prompt templates, history, and optimization
    """
    
    def __init__(self, storage_path: str = "prompt_library"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(exist_ok=True)
        self.prompt_history = self._load_history()
    
    def _load_history(self) -> List[Dict[str, Any]]:
        """Load prompt history from storage"""
        history_file = self.storage_path / "prompt_history.json"
        if history_file.exists():
            with open(history_file, 'r') as f:
                return json.load(f)
        return []
    
    def save_prompt(self, prompt: Dict[str, str], evaluation: Dict[str, Any] = None):
        """Save prompt to history with optional evaluation"""
        prompt_record = {
            "prompt": prompt,
            "timestamp": datetime.now().isoformat(),
            "evaluation": evaluation
        }
        
        self.prompt_history.append(prompt_record)
        self._save_history()
    
    def _save_history(self):
        """Save prompt history to file"""
        history_file = self.storage_path / "prompt_history.json"
        with open(history_file, 'w') as f:
            json.dump(self.prompt_history, f, indent=2)
    
    def get_successful_prompts(self, min_rating: float = 0.8) -> List[Dict[str, Any]]:
        """Get prompts with high success ratings"""
        return [
            record for record in self.prompt_history
            if record.get("evaluation", {}).get("success_rating", 0) >= min_rating
        ]
    
    def analyze_prompt_patterns(self) -> Dict[str, Any]:
        """Analyze patterns in successful prompts"""
        successful_prompts = self.get_successful_prompts()
        
        if not successful_prompts:
            return {"message": "No successful prompts to analyze"}
        
        # Analyze common characteristics
        analysis = {
            "total_prompts": len(self.prompt_history),
            "successful_prompts": len(successful_prompts),
            "success_rate": len(successful_prompts) / len(self.prompt_history),
            "common_characteristics": self._extract_common_patterns(successful_prompts)
        }
        
        return analysis
    
    def _extract_common_patterns(self, prompts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract common patterns from successful prompts"""
        # Simple pattern analysis - can be enhanced
        system_prompts = [p["prompt"]["system_prompt"] for p in prompts]
        user_prompts = [p["prompt"]["user_prompt"] for p in prompts]
        
        return {
            "avg_system_prompt_length": sum(len(p) for p in system_prompts) / len(system_prompts),
            "avg_user_prompt_length": sum(len(p) for p in user_prompts) / len(user_prompts),
            "common_keywords": self._extract_common_keywords(user_prompts)
        }
    
    def _extract_common_keywords(self, prompts: List[str]) -> List[str]:
        """Extract common keywords from prompts"""
        words = []
        for prompt in prompts:
            words.extend(re.findall(r'\b\w+\b', prompt.lower()))
        
        from collections import Counter
        common_words = Counter(words).most_common(10)
        return [word for word, count in common_words]