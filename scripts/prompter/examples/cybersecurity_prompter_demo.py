"""
Demo of Cybersecurity LLM Prompter Machine for article generation and research
"""
import json
from datetime import datetime
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from cybersecurity_prompter import CybersecurityPrompter, SuperPrompterMachine, PromptManager


def demo_article_generation():
    """Demo article generation for cybersecurity topics"""
    print("=== Cybersecurity Article Generation Demo ===\n")
    
    prompter = CybersecurityPrompter()
    
    # Generate threat intelligence article prompt
    article_prompt = prompter.create_article_prompt(
        topic="Log4Shell vulnerability aftermath and current threat landscape",
        title="Log4Shell: One Year Later - Evolving Threats and Defense Strategies",
        audience="security professionals and SOC analysts",
        technical_level="advanced",
        length=2000,
        additional_context="Focus on recent attack trends, new exploitation techniques, and updated mitigation strategies since initial disclosure"
    )
    
    print("🔍 Generated Article Prompt:")
    print(f"System Prompt: {article_prompt['system_prompt'][:200]}...")
    print(f"User Prompt: {article_prompt['user_prompt'][:300]}...")
    print(f"Metadata: {json.dumps(article_prompt['metadata'], indent=2)}")
    
    return article_prompt


def demo_vulnerability_analysis():
    """Demo vulnerability analysis prompt generation"""
    print("\n=== Vulnerability Analysis Prompt Demo ===\n")
    
    prompter = CybersecurityPrompter()
    
    vuln_prompt = prompter.create_vulnerability_prompt(
        vulnerability_name="ProxyShell",
        vulnerability_type="Microsoft Exchange Server vulnerability chain",
        cve_id="CVE-2021-34473, CVE-2021-34523, CVE-2021-31207",
        affected_systems="Microsoft Exchange Server 2013, 2016, 2019",
        severity="Critical",
        technical_context="Pre-auth RCE chain affecting on-premises Exchange servers"
    )
    
    print("🔍 Generated Vulnerability Prompt:")
    print(f"User Prompt: {vuln_prompt['user_prompt'][:400]}...")
    
    return vuln_prompt


def demo_super_prompter():
    """Demo advanced super prompter capabilities"""
    print("\n=== Super Prompter Machine Demo ===\n")
    
    base_prompter = CybersecurityPrompter()
    super_prompter = SuperPrompterMachine(base_prompter)
    
    # Chain of thought prompting
    base_prompt = base_prompter.create_article_prompt(
        topic="AI-powered cyber attacks",
        title="The Rise of AI in Cyber Operations: Threats and Countermeasures"
    )
    
    reasoning_steps = [
        "analyze current AI capabilities in cyber attacks",
        "examine real-world examples of AI-powered attacks",
        "discuss defensive AI technologies",
        "predict future AI cyber threat landscape",
        "provide strategic recommendations for defense"
    ]
    
    chain_prompts = super_prompter.chain_of_thought_prompting(base_prompt, reasoning_steps)
    
    print(f"🔗 Generated {len(chain_prompts)} chain-of-thought prompts")
    for i, prompt in enumerate(chain_prompts[:2]):  # Show first 2
        print(f"Step {i+1}: {prompt['user_prompt'][:100]}...")
    
    # Multi-angle analysis
    perspectives = [
        "Technical Implementation",
        "Threat Actor Economics", 
        "Defense Cost Analysis",
        "Regulatory Implications"
    ]
    
    multi_angle_prompts = super_prompter.multi_angle_analysis("Ransomware-as-a-Service", perspectives)
    print(f"\n🔄 Generated {len(multi_angle_prompts)} multi-perspective prompts")
    
    return chain_prompts, multi_angle_prompts


def demo_prompt_manager():
    """Demo prompt management and optimization"""
    print("\n=== Prompt Manager Demo ===\n")
    
    manager = PromptManager()
    prompter = CybersecurityPrompter()
    
    # Generate and save some prompts
    prompts_to_save = [
        prompter.create_article_prompt(topic="Zero Trust Architecture", title="Implementing Zero Trust"),
        prompter.create_vulnerability_prompt(vulnerability_name="Heartbleed", vulnerability_type="TLS vulnerability")
    ]
    
    for prompt in prompts_to_save:
        evaluation = {
            "success_rating": 0.9,
            "content_quality": "excellent",
            "completeness": "comprehensive"
        }
        manager.save_prompt(prompt, evaluation)
    
    # Analyze patterns
    analysis = manager.analyze_prompt_patterns()
    print("📊 Prompt Analysis Results:")
    print(json.dumps(analysis, indent=2))
    
    return manager


def main():
    """Run all demos"""
    print("🚀 Cybersecurity LLM Prompter Machine Demo\n")
    
    # Run demos
    article_prompt = demo_article_generation()
    vuln_prompt = demo_vulnerability_analysis() 
    chain_prompts, multi_prompts = demo_super_prompter()
    manager = demo_prompt_manager()
    
    print("\n🎉 Demo completed successfully!")
    print(f"Generated: {len(chain_prompts)} chain prompts, {len(multi_prompts)} multi-angle prompts")
    print(f"Saved prompts: {len(manager.prompt_history)}")


if __name__ == "__main__":
    main()