"""
Setup verification script for Sprint 1 POC
"""
import sys
import requests
import subprocess
from pathlib import Path

# Add project root to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

def check_ollama():
    """Verify Ollama is running and models are available"""
    print("🔍 Checking Ollama setup...")
    
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=10)
        if response.status_code == 200:
            models = response.json().get("models", [])
            print(f"✅ Ollama is running with {len(models)} models")
            
            # Check for required models
            required_models = ["llama2"]
            available_models = [model["name"] for model in models]
            
            for model in required_models:
                if any(model in available_model for available_model in available_models):
                    print(f"✅ Required model '{model}' is available")
                else:
                    print(f"❌ Required model '{model}' not found. Run: ollama pull {model}")
                    
            return True
        else:
            print("❌ Ollama responded with non-200 status")
            return False
            
    except requests.ConnectionError:
        print("❌ Ollama is not running. Start with: ollama serve")
        return False
    except Exception as e:
        print(f"❌ Error checking Ollama: {e}")
        return False

def check_python_dependencies():
    """Verify required Python packages are installed"""
    print("\n🔍 Checking Python dependencies...")
    
    required_packages = [
        "langchain", "ollama", "bs4", "requests",
        "pydantic", "tenacity", "pytest"
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package} is installed")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package} is missing")
    
    if missing_packages:
        print(f"\n📦 Install missing packages: pip install {' '.join(missing_packages)}")
        return False
    else:
        print("✅ All required packages are installed")
        return True

def check_project_structure():
    """Verify project structure is correct"""
    print("\n🔍 Checking project structure...")
    
    required_dirs = [
        "scripts/scrapers",
        "scripts/scrapers/utils", 
        "scripts/scrapers/tests",
        "scripts/scrapers/examples",
        "cache"
    ]
    
    required_files = [
        "scripts/scrapers/__init__.py",
        "scripts/scrapers/config.py",
        "scripts/scrapers/models.py", 
        "scripts/scrapers/base_scraper.py",
        "scripts/scrapers/tier1_basic.py",
        "scripts/scrapers/tier2_ai.py",
        "scripts/scrapers/utils/__init__.py",
        "scripts/scrapers/utils/retry.py",
        "scripts/scrapers/utils/caching.py",
        "scripts/scrapers/utils/monitoring.py",
        "scripts/scrapers/tests/test_tier2.py",
        "scripts/scrapers/examples/example_ai_scraper.py",
        "requirements.txt"
    ]
    
    all_good = True
    
    for dir_path in required_dirs:
        if Path(dir_path).exists():
            print(f"✅ Directory exists: {dir_path}")
        else:
            print(f"❌ Missing directory: {dir_path}")
            all_good = False
    
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"✅ File exists: {file_path}")
        else:
            print(f"❌ Missing file: {file_path}")
            all_good = False
    
    return all_good

def run_basic_test():
    """Run a basic functionality test"""
    print("\n🧪 Running basic functionality test...")
    
    try:
        # Test basic imports
        from scripts.scrapers.models import MatchData
        from scripts.scrapers.tier2_ai import AIPoweredScraper
        
        # Test model creation
        test_data = MatchData(
            player1="Test Player 1",
            player2="Test Player 2", 
            score="6-0 6-0",
            tournament="Test Tournament",
            date="2024-01-01",
            surface="Hard"
        )
        
        print("✅ Basic imports and model creation working")
        return True
        
    except Exception as e:
        print(f"❌ Basic test failed: {e}")
        return False

def main():
    """Run all verification checks"""
    print("🎯 Sprint 1 POC Setup Verification")
    print("=" * 50)
    
    checks = [
        check_ollama(),
        check_python_dependencies(), 
        check_project_structure(),
        run_basic_test()
    ]
    
    print("\n" + "=" * 50)
    
    if all(checks):
        print("🎉 All checks passed! Sprint 1 POC is ready to use.")
        print("\nNext steps:")
        print("1. Run: python scripts/scrapers/examples/example_ai_scraper.py")
        print("2. Test with: pytest scripts/scrapers/tests/ -v")
        print("3. Run benchmark: python scripts/scrapers/examples/benchmark_scrapers.py")
    else:
        print("❌ Some checks failed. Please fix the issues above.")
        sys.exit(1)

if __name__ == "__main__":
    main()