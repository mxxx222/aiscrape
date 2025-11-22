"""
Integrated cybersecurity research system combining scraping and prompt generation
"""
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

# Add the parent directories to the path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from scrapers.cybersecurity_scraper import CyberSecurityScraper
from prompter.cybersecurity_prompter import CybersecurityPrompter, SuperPrompterMachine
from prompter.cybersecurity_search_prompter import CybersecuritySearchPrompter


class IntegratedCybersecurityResearch:
    """
    Complete system that scrapes cybersecurity data and generates research content
    """
    
    def __init__(self, db_path: str = "cybersecurity_research.db"):
        self.scanner = CyberSecurityScraper()
        self.prompter = CybersecurityPrompter()
        self.search_prompter = CybersecuritySearchPrompter()
        self.super_prompter = SuperPrompterMachine(self.prompter)
    
    async def conduct_research_study(self, 
                                   topic: str,
                                   keywords: List[str],
                                   research_questions: List[str]) -> Dict[str, Any]:
        """
        Conduct complete research study from data collection to content generation
        
        Args:
            topic: Research topic
            keywords: Search keywords
            research_questions: Research questions to answer
            
        Returns:
            Complete research study with findings and generated content
        """
        print(f"🔬 Starting research study: {topic}")
        
        # Phase 1: Data Collection
        print("📊 Phase 1: Data Collection")
        knowledge_base = self.scanner.build_knowledge_base(keywords)
        
        # Phase 2: Research Analysis
        print("🔍 Phase 2: Research Analysis")
        research_prompts = self.search_prompter.create_research_workflow(topic, research_questions)
        
        # Phase 3: Content Generation
        print("📝 Phase 3: Content Generation")
        content_prompts = self.search_prompter.generate_content_creation_prompts(
            knowledge_base, 
            ["technical_report", "executive_brief", "blog_post"]
        )
        
        # Combine all prompts for the research workflow
        all_prompts = research_prompts + content_prompts
        
        study_results = {
            "topic": topic,
            "keywords": keywords,
            "research_questions": research_questions,
            "knowledge_base": knowledge_base,
            "generated_prompts": all_prompts,
            "study_metadata": {
                "conducted_at": datetime.now().isoformat(),
                "data_sources": len(keywords),
                "prompts_generated": len(all_prompts)
            }
        }
        
        return study_results
    
    def generate_research_articles(self, study_data: Dict[str, Any]) -> List[Dict[str, str]]:
        """
        Generate research articles from study data
        
        Args:
            study_data: Research study data
            
        Returns:
            List of article generation prompts
        """
        topic = study_data["topic"]
        findings = study_data["knowledge_base"]
        
        article_prompts = []
        
        # Generate different article types
        article_types = [
            ("comprehensive_analysis", f"Comprehensive Analysis of {topic}"),
            ("threat_landscape", f"{topic} Threat Landscape Overview"),
            ("defense_strategies", f"Defense Strategies for {topic}"),
            ("future_outlook", f"Future Outlook: {topic} in Cybersecurity")
        ]
        
        for article_type, title in article_types:
            prompt = self.prompter.create_article_prompt(
                topic=topic,
                title=title,
                additional_context=f"Based on research findings: {json.dumps(findings, indent=2)}"
            )
            article_prompts.append(prompt)
        
        return article_prompts


async def main():
    """Run integrated cybersecurity research example"""
    print("🚀 Integrated Cybersecurity Research System\n")
    
    researcher = IntegratedCybersecurityResearch()
    
    # Define research parameters
    topic = "AI-Powered Cyber Attacks"
    keywords = ["AI security", "machine learning attacks", "adversarial AI", "LLM security"]
    research_questions = [
        "What are the current capabilities of AI in cyber attacks?",
        "How are threat actors leveraging AI technologies?",
        "What are the defensive applications of AI in cybersecurity?",
        "What future developments should we expect in AI-powered attacks?"
    ]
    
    # Conduct research study
    study_results = await researcher.conduct_research_study(topic, keywords, research_questions)
    
    print(f"✅ Research study completed!")
    print(f"📊 Findings: {study_results['knowledge_base']['summary']['total_findings']} total findings")
    print(f"🎯 Prompts generated: {len(study_results['generated_prompts'])}")
    
    # Generate article prompts from research
    article_prompts = researcher.generate_research_articles(study_results)
    print(f"📝 Article prompts generated: {len(article_prompts)}")
    
    # Save research results
    output_file = f"research_study_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w') as f:
        json.dump(study_results, f, indent=2)
    
    print(f"💾 Research saved to: {output_file}")
    
    return study_results


if __name__ == "__main__":
    asyncio.run(main())