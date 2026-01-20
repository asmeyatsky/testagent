"""
Example: Analyzing a code repository
"""
import asyncio
from sentinel.core import SentinelEngine
from sentinel.config import SentinelConfig


async def analyze_repository_example():
    """Example of analyzing a code repository"""
    config = SentinelConfig.from_env()
    engine = SentinelEngine(config)
    
    # Analyze repository
    results = await engine.analyze_repository("./path/to/your/repository")
    
    # Print results
    print(f"\n{'='*60}")
    print("Repository Analysis Results")
    print(f"{'='*60}\n")
    
    print(f"Repository Type: {results['repo_type']}")
    print(f"Repository Path: {results['repo_path']}\n")
    
    # Code metrics
    code_analysis = results['code_analysis']
    print(f"Code Analysis:")
    print(f"  - Functions: {len(code_analysis.get('functions', []))}")
    print(f"  - Classes: {len(code_analysis.get('classes', []))}")
    print(f"  - API Endpoints: {len(code_analysis.get('api_endpoints', []))}")
    print(f"  - Test Targets: {len(code_analysis.get('test_targets', []))}\n")
    
    # Test suite
    test_suite = results['test_suite']
    print(f"Generated Test Suite:")
    print(f"  - Test Files: {len(test_suite.get('test_files', []))}")
    print(f"  - Unit Tests: {len(test_suite.get('unit_tests', []))}")
    print(f"  - API Tests: {len(test_suite.get('api_tests', []))}\n")
    
    # Score
    score = results['score']
    print(f"Sentinel Score: {score['score']:.1f}/100")
    print(f"Recommendation: {score['recommendation']}\n")
    
    # Bugs
    bugs = results['bugs']
    if bugs:
        print(f"Issues Found: {len(bugs)}")
        for bug in bugs[:5]:  # Show first 5
            print(f"  - [{bug['severity']}] {bug.get('message', 'Unknown issue')}")
        print()
    
    # Recommendations
    recommendations = results.get('recommendations', [])
    if recommendations:
        print("Recommendations:")
        for i, rec in enumerate(recommendations, 1):
            print(f"  {i}. {rec}")
        print()
    
    # Generated test files
    print("Generated Test Files:")
    for test_file in test_suite.get('test_files', []):
        print(f"  - {test_file['file']} ({len(test_file.get('tests', []))} tests)")


if __name__ == "__main__":
    asyncio.run(analyze_repository_example())
