"""
Complete workflow example: Cybersecurity search → Scraping → Prompt generation → Content creation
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


def demonstrate_complete_workflow():
    """Demonstrate the complete cybersecurity research and content generation workflow"""
    print("🛡️ Complete Cybersecurity Research & Content Generation Workflow")
    print("=" * 70)
    
    # 1. Initialize all components
    scanner = CyberSecurityScraper()
    prompter = CybersecurityPrompter()
    search_prompter = CybersecuritySearchPrompter()
    
    print("✅ Components initialized")
    
    # 2. Define research topic and keywords
    research_topic = "Supply Chain Attacks in Open Source Software"
    keywords = ["software supply chain", "dependency confusion", "typosquatting", "malicious packages"]
    
    print(f"🎯 Research Topic: {research_topic}")
    print(f"🔍 Keywords: {', '.join(keywords)}")
    
    # 3. Scan for cybersecurity data
    print("\n📊 Phase 1: Data Collection via Web Scraping")
    knowledge_base = scanner.build_knowledge_base(keywords)
    
    # Add summary statistics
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
    
    print(f"   - Found {knowledge_base['summary']['vulnerabilities_count']} vulnerabilities")
    print(f"   - Found {knowledge_base['summary']['threat_intel_count']} threat intelligence items")
    print(f"   - Found {knowledge_base['summary']['advisories_count']} security advisories")
    
    # 4. Generate analysis prompts
    print("\n🔍 Phase 2: Research Analysis Prompt Generation")
    research_questions = [
        "What are the common attack vectors in software supply chain attacks?",
        "How do attackers exploit open source dependencies?",
        "What are the most effective detection methods?",
        "What mitigation strategies are recommended?"
    ]
    
    research_prompts = search_prompter.create_research_workflow(research_topic, research_questions)
    print(f"   - Generated {len(research_prompts)} research analysis prompts")
    
    # 5. Generate content creation prompts
    print("\n📝 Phase 3: Content Creation Prompt Generation")
    content_prompts = search_prompter.generate_content_creation_prompts(
        knowledge_base,
        ["technical_report", "executive_brief", "blog_post", "presentation"]
    )
    print(f"   - Generated {len(content_prompts)} content creation prompts")
    
    # 6. Generate specialized article prompts
    print("\n🎨 Phase 4: Specialized Article Prompt Generation")
    article_prompts = []
    
    article_templates = [
        {
            "title": "The Rising Threat of Software Supply Chain Attacks",
            "audience": "developers and security engineers",
            "technical_level": "intermediate"
        },
        {
            "title": "Protecting Your Organization from Dependency Attacks", 
            "audience": "CISOs and security managers",
            "technical_level": "executive"
        },
        {
            "title": "Technical Deep Dive: Dependency Confusion Attacks",
            "audience": "security researchers",
            "technical_level": "advanced"
        }
    ]
    
    for template in article_templates:
        prompt = prompter.create_article_prompt(
            topic=research_topic,
            title=template["title"],
            audience=template["audience"],
            technical_level=template["technical_level"],
            additional_context=f"Based on research data: {json.dumps(knowledge_base, indent=2)}"
        )
        article_prompts.append(prompt)
    
    print(f"   - Generated {len(article_prompts)} specialized article prompts")
    
    # 7. Demonstrate advanced prompting techniques
    print("\n🚀 Phase 5: Advanced Prompting Techniques")
    super_prompter = SuperPrompterMachine(prompter)
    
    # Chain of thought example
    base_prompt = article_prompts[0]
    reasoning_steps = [
        "analyze the current threat landscape",
        "examine real-world case studies", 
        "discuss attack methodologies",
        "evaluate defense strategies",
        "provide actionable recommendations"
    ]
    
    chain_prompts = super_prompter.chain_of_thought_prompting(base_prompt, reasoning_steps)
    print(f"   - Generated {len(chain_prompts)} chain-of-thought prompts")
    
    # Multi-angle analysis example
    perspectives = ["Technical", "Economic", "Operational", "Strategic"]
    multi_prompts = super_prompter.multi_angle_analysis(research_topic, perspectives)
    print(f"   - Generated {len(multi_prompts)} multi-perspective prompts")
    
    # 8. Save all generated prompts
    print("\n💾 Phase 6: Saving Results")
    workflow_results = {
        "research_topic": research_topic,
        "keywords": keywords,
        "knowledge_base": knowledge_base,
        "research_questions": research_questions,
        "all_prompts": {
            "research_analysis": research_prompts,
            "content_creation": content_prompts, 
            "specialized_articles": article_prompts,
            "advanced_techniques": {
                "chain_of_thought": chain_prompts,
                "multi_angle": multi_prompts
            }
        },
        "workflow_metadata": {
            "total_prompts_generated": len(research_prompts) + len(content_prompts) + len(article_prompts) + len(chain_prompts) + len(multi_prompts),
            "execution_time": datetime.now().isoformat(),
            "components_used": ["scraper", "prompter", "search_prompter", "super_prompter"]
        }
    }
    
    output_file = f"complete_workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w') as f:
        json.dump(workflow_results, f, indent=2)
    
    print(f"✅ Workflow completed successfully!")
    print(f"📁 Results saved to: {output_file}")
    print(f"📊 Total prompts generated: {workflow_results['workflow_metadata']['total_prompts_generated']}")
    
    return workflow_results


if __name__ == "__main__":
    demonstrate_complete_workflow()