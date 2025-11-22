"""
Benchmark script to compare scraper performance and accuracy
"""
import time
import statistics
from typing import List, Dict, Any
from pathlib import Path

from tier1_basic import BasicScraper
from tier2_ai import AIPoweredScraper
from models import ScrapingResult


class Benchmark:
    """Benchmark different scraper implementations"""
    
    def __init__(self):
        self.basic_scraper = BasicScraper()
        self.ai_scraper = AIPoweredScraper(cache_enabled=False)
    
    def run_benchmark(self, test_cases: List[Dict[str, Any]], num_runs: int = 3) -> Dict[str, Any]:
        """
        Run benchmark on all test cases
        
        Args:
            test_cases: List of test cases with URL and expected data
            num_runs: Number of runs per test case
            
        Returns:
            Benchmark results
        """
        results = {
            'basic': {'durations': [], 'success_rate': 0, 'accuracy': 0},
            'ai': {'durations': [], 'success_rate': 0, 'accuracy': 0}
        }
        
        for test_case in test_cases:
            print(f"Testing: {test_case['url']}")
            
            # Test basic scraper
            basic_results = self._test_scraper(
                self.basic_scraper.scrape, test_case, num_runs
            )
            results['basic']['durations'].extend(basic_results['durations'])
            results['basic']['success_rate'] += basic_results['success_rate']
            
            # Test AI scraper  
            ai_results = self._test_scraper(
                self.ai_scraper.scrape, test_case, num_runs
            )
            results['ai']['durations'].extend(ai_results['durations'])
            results['ai']['success_rate'] += ai_results['success_rate']
        
        # Calculate averages
        for scraper in results:
            if results[scraper]['durations']:
                results[scraper]['avg_duration'] = statistics.mean(results[scraper]['durations'])
                results[scraper]['success_rate'] /= len(test_cases)
        
        return results
    
    def _test_scraper(self, scrape_func, test_case: Dict[str, Any], num_runs: int) -> Dict[str, Any]:
        """Test a single scraper function"""
        durations = []
        successes = 0
        
        for i in range(num_runs):
            start_time = time.time()
            try:
                if 'prompt' in test_case:
                    result = scrape_func(test_case['url'], test_case['prompt'])
                else:
                    result = scrape_func(test_case['url'])
                
                if result.success:
                    successes += 1
                    
            except Exception as e:
                print(f"Error in run {i+1}: {e}")
            
            duration = time.time() - start_time
            durations.append(duration)
        
        return {
            'durations': durations,
            'success_rate': successes / num_runs
        }


def main():
    """Main benchmark function"""
    benchmark = Benchmark()
    
    # Define test cases
    test_cases = [
        {
            'url': 'https://example.com/match1',
            'prompt': 'Extract tennis match data'
        },
        {
            'url': 'https://example.com/match2', 
            'prompt': 'Extract player names and scores'
        }
    ]
    
    print("Running scraper benchmark...")
    results = benchmark.run_benchmark(test_cases, num_runs=3)
    
    print("\nBenchmark Results:")
    print("=" * 50)
    for scraper_name, data in results.items():
        print(f"{scraper_name.upper()} SCRAPER:")
        print(f"  Average Duration: {data.get('avg_duration', 0):.2f}s")
        print(f"  Success Rate: {data.get('success_rate', 0):.1%}")
        print()


if __name__ == "__main__":
    main()