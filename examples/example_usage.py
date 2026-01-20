"""
Example usage of Sentinel Engine
"""
import asyncio
from sentinel.core import SentinelEngine
from sentinel.config import SentinelConfig


async def example_single_app():
    """Example: Test a single app"""
    config = SentinelConfig.from_env()
    engine = SentinelEngine(config)
    
    try:
        await engine.initialize()
        
        results = await engine.test_app(
            app_url="https://example.com",
            goals=[
                "Test login functionality",
                "Navigate to dashboard",
                "Test logout"
            ]
        )
        
        print(f"Test completed with score: {results['score']['score']}")
        print(f"Bugs found: {len(results['bugs'])}")
        
    finally:
        await engine.cleanup()


async def example_multiple_apps():
    """Example: Test multiple apps in parallel"""
    config = SentinelConfig.from_env()
    engine = SentinelEngine(config)
    
    try:
        await engine.initialize()
        
        apps = [
            {
                "url": "https://app1.example.com",
                "goals": ["Test main features"]
            },
            {
                "url": "https://app2.example.com",
                "goals": ["Test login", "Test navigation"]
            },
        ]
        
        results = await engine.test_multiple_apps(apps)
        
        for i, result in enumerate(results["results"]):
            if isinstance(result, Exception):
                print(f"App {i+1} failed: {result}")
            else:
                print(f"App {i+1} score: {result['score']['score']}")
        
    finally:
        await engine.cleanup()


if __name__ == "__main__":
    # Run single app example
    asyncio.run(example_single_app())
    
    # Or run multiple apps example
    # asyncio.run(example_multiple_apps())
