"""
CLI interface for Sentinel
"""
import asyncio
import argparse
import json
import sys
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from sentinel.core import SentinelEngine
from sentinel.config import SentinelConfig

console = Console()


async def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(description="Sentinel: Autonomous Testing Engine")
    parser.add_argument("--app-url", type=str, help="URL of the app to test (web app mode)")
    parser.add_argument("--repo-path", type=str, help="Path to code repository to analyze (code analysis mode)")
    parser.add_argument("--goal", type=str, action="append", help="Test goal (can specify multiple)")
    parser.add_argument("--config", type=str, help="Path to config file")
    parser.add_argument("--apps-file", type=str, help="Path to JSON file with multiple apps")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode")
    parser.add_argument("--browser", type=str, choices=["chromium", "firefox", "webkit"], default="chromium")
    parser.add_argument("--output", type=str, help="Output file for results")
    
    args = parser.parse_args()
    
    # Load config
    config = SentinelConfig.from_env()
    if args.headless:
        config.browser.headless = True
    if args.browser:
        config.browser.browsers = [args.browser]
    
    # Initialize engine
    engine = SentinelEngine(config)
    
    try:
        if args.repo_path:
            # Code repository analysis mode
            console.print(f"[cyan]Analyzing repository: {args.repo_path}[/cyan]")
            results = await engine.analyze_repository(args.repo_path)
            display_repo_results(results)
        else:
            # Web app testing mode
            await engine.initialize()
            
            if args.apps_file:
                # Test multiple apps
                with open(args.apps_file, "r") as f:
                    apps = json.load(f)
                results = await engine.test_multiple_apps(apps)
            elif args.app_url:
                # Test single app
                goals = args.goal or ["Explore the application"]
                results = await engine.test_app(args.app_url, goals)
            else:
                console.print("[red]Error: Must provide --app-url, --repo-path, or --apps-file[/red]")
                parser.print_help()
                sys.exit(1)
            
            # Display results
            display_results(results)
        
        # Display results
        display_results(results)
        
        # Save results if output specified
        if args.output:
            with open(args.output, "w") as f:
                json.dump(results, f, indent=2, default=str)
            console.print(f"\n[green]Results saved to {args.output}[/green]")
    
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        import traceback
        traceback.print_exc()
    finally:
        await engine.cleanup()


def display_results(results: dict):
    """Display test results in a formatted table"""
    console.print("\n" + "="*80)
    console.print(Panel.fit("[bold cyan]Sentinel Test Results[/bold cyan]", border_style="cyan"))
    console.print("="*80 + "\n")
    
    # Score
    if "score" in results:
        score = results["score"]
        score_value = score.get("score", 0)
        recommendation = score.get("recommendation", "")
        
        console.print(f"[bold]Sentinel Score:[/bold] {score_value:.1f}/100")
        console.print(f"[bold]Recommendation:[/bold] {recommendation}\n")
        
        # Score breakdown
        table = Table(title="Score Breakdown")
        table.add_column("Component", style="cyan")
        table.add_column("Value", style="green")
        table.add_column("Weight", style="yellow")
        table.add_column("Contribution", style="blue")
        
        components = score.get("components", {})
        for name, comp in components.items():
            table.add_row(
                name.capitalize(),
                f"{comp['value']:.2%}",
                f"{comp['weight']:.2f}",
                f"{comp['contribution']:.2f}",
            )
        
        console.print(table)
        console.print()
    
    # Bugs
    if "bugs" in results and results["bugs"]:
        bugs = results["bugs"]
        console.print(f"[bold red]Bugs Found: {len(bugs)}[/bold red]\n")
        
        bug_table = Table(title="Bugs")
        bug_table.add_column("Severity", style="red")
        bug_table.add_column("Goal", style="cyan")
        bug_table.add_column("Error", style="yellow")
        
        for bug in bugs[:10]:  # Show first 10
            bug_table.add_row(
                bug.get("severity", "unknown"),
                bug.get("goal", "unknown"),
                str(bug.get("error", ""))[:50],
            )
        
        console.print(bug_table)
        console.print()
    
    # Goal results
    if "goal_results" in results:
        goal_table = Table(title="Goal Execution")
        goal_table.add_column("Goal", style="cyan")
        goal_table.add_column("Status", style="green")
        goal_table.add_column("Iterations", style="yellow")
        
        for result in results["goal_results"]:
            status = result.get("status", "unknown")
            status_style = "green" if status == "success" else "red"
            goal_table.add_row(
                str(result.get("goal", "unknown"))[:50],
                f"[{status_style}]{status}[/{status_style}]",
                str(result.get("iterations", 0)),
            )
        
        console.print(goal_table)
        console.print()
    
    # Healing stats
    if "healing_stats" in results:
        healing = results["healing_stats"]
        console.print(f"[bold]Self-Healing Stats:[/bold]")
        console.print(f"  Total Failures: {healing.get('total_failures', 0)}")
        console.print(f"  Successful Heals: {healing.get('successful_heals', 0)}")
        console.print(f"  Healing Rate: {healing.get('healing_rate', 0):.2%}\n")


def display_repo_results(results: dict):
    """Display repository analysis results"""
    console.print("\n" + "="*80)
    console.print(Panel.fit("[bold cyan]Sentinel Code Analysis Results[/bold cyan]", border_style="cyan"))
    console.print("="*80 + "\n")
    
    # Repository info
    repo_info = results.get("repo_analysis", {})
    console.print(f"[bold]Repository Type:[/bold] {results.get('repo_type', 'unknown')}")
    console.print(f"[bold]Repository Path:[/bold] {results.get('repo_path', 'unknown')}\n")
    
    # Code metrics
    metrics = repo_info.get("code_metrics", {})
    if metrics:
        console.print(f"[bold]Code Metrics:[/bold]")
        console.print(f"  Total Files: {metrics.get('total_files', 0)}")
        console.print(f"  Total Lines: {metrics.get('total_lines', 0)}")
        if metrics.get("languages"):
            console.print(f"  Languages: {', '.join(metrics['languages'].keys())}")
        console.print()
    
    # Code analysis
    code_analysis = results.get("code_analysis", {})
    console.print(f"[bold]Code Analysis:[/bold]")
    console.print(f"  Functions: {len(code_analysis.get('functions', []))}")
    console.print(f"  Classes: {len(code_analysis.get('classes', []))}")
    console.print(f"  API Endpoints: {len(code_analysis.get('api_endpoints', []))}")
    console.print(f"  Test Targets: {len(code_analysis.get('test_targets', []))}\n")
    
    # Test suite
    test_suite = results.get("test_suite", {})
    console.print(f"[bold]Generated Tests:[/bold]")
    console.print(f"  Test Files: {len(test_suite.get('test_files', []))}")
    console.print(f"  Unit Tests: {len(test_suite.get('unit_tests', []))}")
    console.print(f"  API Tests: {len(test_suite.get('api_tests', []))}")
    console.print(f"  Integration Tests: {len(test_suite.get('integration_tests', []))}\n")
    
    # Test files
    if test_suite.get("test_files"):
        test_table = Table(title="Generated Test Files")
        test_table.add_column("File", style="cyan")
        test_table.add_column("Tests", style="green")
        
        for test_file in test_suite["test_files"]:
            test_table.add_row(
                test_file.get("file", "unknown"),
                str(len(test_file.get("tests", []))),
            )
        
        console.print(test_table)
        console.print()
    
    # Score
    if "score" in results:
        score = results["score"]
        score_value = score.get("score", 0)
        recommendation = score.get("recommendation", "")
        
        console.print(f"[bold]Sentinel Score:[/bold] {score_value:.1f}/100")
        console.print(f"[bold]Recommendation:[/bold] {recommendation}\n")
        
        # Score breakdown
        table = Table(title="Score Breakdown")
        table.add_column("Component", style="cyan")
        table.add_column("Value", style="green")
        table.add_column("Contribution", style="blue")
        
        components = score.get("components", {})
        for name, comp in components.items():
            table.add_row(
                name.capitalize(),
                f"{comp['value']:.2%}",
                f"{comp['contribution']:.2f}",
            )
        
        console.print(table)
        console.print()
    
    # Bugs
    if "bugs" in results and results["bugs"]:
        bugs = results["bugs"]
        console.print(f"[bold red]Issues Found: {len(bugs)}[/bold red]\n")
        
        bug_table = Table(title="Code Issues")
        bug_table.add_column("Severity", style="red")
        bug_table.add_column("Type", style="yellow")
        bug_table.add_column("Location", style="cyan")
        bug_table.add_column("Message", style="white")
        
        for bug in bugs[:20]:  # Show first 20
            bug_table.add_row(
                bug.get("severity", "unknown"),
                bug.get("type", "unknown"),
                f"{bug.get('file', 'unknown')}:{bug.get('function', '')}",
                str(bug.get("message", ""))[:60],
            )
        
        console.print(bug_table)
        console.print()
    
    # Recommendations
    if "recommendations" in results:
        console.print(f"[bold]Recommendations:[/bold]")
        for i, rec in enumerate(results["recommendations"], 1):
            console.print(f"  {i}. {rec}")
        console.print()
    
    # Test results
    test_results = results.get("test_results", {})
    if test_results.get("total", 0) > 0:
        console.print(f"[bold]Test Execution:[/bold]")
        console.print(f"  Total: {test_results.get('total', 0)}")
        console.print(f"  Passed: {test_results.get('passed', 0)}")
        console.print(f"  Failed: {test_results.get('failed', 0)}")
        console.print()


if __name__ == "__main__":
    asyncio.run(main())
