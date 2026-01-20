"""
Sentinel Engine: Main orchestrator
"""
from typing import Dict, List, Any, Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from ..config import SentinelConfig
from ..perception import StructuralAnalyzer, VisualAnalyzer, SemanticMapper
from ..execution import SemanticLocator, SelfHealingExecutor
from ..reasoning import OODALoop, LLMOrchestrator
from ..chaos import BoundaryAnalyzer, RaceConditionTester, StateInterruptionTester
from ..scoring import ScoringEngine
from ..storage import VectorDB, TelemetryStore
from ..security import CredentialVault, PIIMasker
from ..analysis import RepoAnalyzer, CodeAnalyzer, TestGenerator
import logging
import asyncio

logger = logging.getLogger(__name__)


class SentinelEngine:
    """Main Sentinel testing engine"""
    
    def __init__(self, config: Optional[SentinelConfig] = None):
        self.config = config or SentinelConfig.from_env()
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        
        # Initialize components
        self.llm_orchestrator = LLMOrchestrator(self.config)
        self.vector_db = VectorDB(self.config)
        self.telemetry = TelemetryStore(self.config)
        self.vault = CredentialVault(self.config)
        self.pii_masker = PIIMasker(self.config)
        self.scoring_engine = ScoringEngine(self.config)
        
        # Runtime state
        self.test_results: List[Dict[str, Any]] = []
        self.bugs: List[Dict[str, Any]] = []
        
        # Analysis components (for repo analysis mode)
        self.repo_analyzer: Optional[RepoAnalyzer] = None
        self.code_analyzer: Optional[CodeAnalyzer] = None
        self.test_generator: Optional[TestGenerator] = None
    
    async def initialize(self):
        """Initialize browser and context"""
        self.playwright = await async_playwright().start()
        
        # Launch browser (default to chromium)
        browser_type = getattr(self.playwright, self.config.browser.browsers[0])
        self.browser = await browser_type.launch(
            headless=self.config.browser.headless,
        )
        
        # Create context with video recording
        self.context = await self.browser.new_context(
            viewport={
                "width": self.config.browser.viewport_width,
                "height": self.config.browser.viewport_height,
            },
            record_video_dir="./data/videos",
        )
        
        self.page = await self.context.new_page()
        
        # Set up console logging
        self.page.on("console", lambda msg: logger.debug(f"Console: {msg.text}"))
        self.page.on("pageerror", lambda err: logger.error(f"Page error: {err}"))
    
    async def test_app(self, app_url: str, goals: List[str]) -> Dict[str, Any]:
        """Test an application with given goals"""
        if not self.page:
            await self.initialize()
        
        # Start telemetry
        run_id = self.telemetry.start_run({
            "app_url": app_url,
            "goals": goals,
            "timestamp": self._get_timestamp(),
        })
        
        logger.info(f"Starting test run {run_id} for {app_url}")
        
        # Navigate to app
        await self.page.goto(app_url)
        await self.page.wait_for_load_state("networkidle")
        
        # Initialize execution components
        semantic_locator = SemanticLocator(self.page)
        executor = SelfHealingExecutor(self.page, semantic_locator)
        ooda_loop = OODALoop(self.page, executor, self.llm_orchestrator)
        
        # Execute goals
        goal_results = []
        for goal in goals:
            logger.info(f"Executing goal: {goal}")
            result = await ooda_loop.execute_goal(goal)
            goal_results.append(result)
            
            # Collect bugs from failures
            if result.get("status") == "failed":
                self.bugs.append({
                    "severity": "critical",
                    "goal": goal,
                    "error": result.get("error", "Unknown error"),
                    "iteration": result.get("iterations", 0),
                })
        
        # Run chaos tests
        chaos_results = await self._run_chaos_tests()
        
        # Calculate coverage and reliability
        coverage = self._calculate_coverage()
        reliability = self._calculate_reliability(goal_results)
        
        # Calculate score
        score = self.scoring_engine.calculate_score(
            coverage=coverage,
            reliability=reliability,
            bugs=self.bugs,
        )
        
        # Save results
        results = {
            "run_id": run_id,
            "app_url": app_url,
            "goals": goals,
            "goal_results": goal_results,
            "chaos_results": chaos_results,
            "coverage": coverage,
            "reliability": reliability,
            "score": score,
            "bugs": self.bugs,
            "healing_stats": executor.get_healing_stats(),
        }
        
        self.telemetry.save_test_results(results)
        
        return results
    
    async def _run_chaos_tests(self) -> Dict[str, Any]:
        """Run adversarial chaos tests"""
        if not self.page:
            return {}
        
        logger.info("Running chaos tests...")
        
        chaos_results = {
            "boundary_tests": [],
            "race_condition_tests": [],
            "state_interruption_tests": [],
        }
        
        # Boundary tests
        boundary_analyzer = BoundaryAnalyzer(self.page)
        inputs = await self.page.locator("input, textarea, select").all()
        for inp in inputs[:5]:  # Limit to 5 inputs
            try:
                label = await inp.get_attribute("name") or await inp.get_attribute("id") or "input"
                test_cases = await boundary_analyzer.generate_test_cases(label)
                chaos_results["boundary_tests"].extend(test_cases)
            except:
                pass
        
        # Race condition tests
        race_tester = RaceConditionTester(self.page)
        buttons = await self.page.locator("button, [role='button']").all()
        for btn in buttons[:3]:  # Limit to 3 buttons
            try:
                text = await btn.text_content() or "button"
                result = await race_tester.test_double_click(text)
                chaos_results["race_condition_tests"].append(result)
            except:
                pass
        
        # State interruption tests
        interruption_tester = StateInterruptionTester(self.page)
        try:
            refresh_result = await interruption_tester.test_refresh_interruption("form input")
            chaos_results["state_interruption_tests"].append(refresh_result)
        except:
            pass
        
        return chaos_results
    
    def _calculate_coverage(self) -> float:
        """Calculate test coverage"""
        # This is a simplified calculation
        # In production, track which elements were actually exercised
        if not self.page:
            return 0.0
        
        # Placeholder: would track exercised elements
        return 0.75  # 75% coverage
    
    def _calculate_reliability(self, goal_results: List[Dict]) -> float:
        """Calculate reliability from goal results"""
        if not goal_results:
            return 0.0
        
        successful = sum(1 for r in goal_results if r.get("status") == "success")
        return successful / len(goal_results)
    
    async def test_multiple_apps(self, apps: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Test multiple apps in parallel"""
        tasks = []
        for app in apps:
            task = self.test_app(
                app_url=app["url"],
                goals=app.get("goals", []),
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        return {
            "apps": apps,
            "results": results,
        }
    
    async def analyze_repository(self, repo_path: str) -> Dict[str, Any]:
        """Analyze a code repository and generate comprehensive tests"""
        logger.info(f"Analyzing repository: {repo_path}")
        
        # Start telemetry
        run_id = self.telemetry.start_run({
            "repo_path": repo_path,
            "mode": "code_analysis",
            "timestamp": self._get_timestamp(),
        })
        
        # Step 1: Analyze repository structure
        self.repo_analyzer = RepoAnalyzer(repo_path)
        repo_analysis = self.repo_analyzer.analyze()
        
        logger.info(f"Repository type detected: {repo_analysis['repo_type']}")
        
        # Step 2: Deep code analysis
        self.code_analyzer = CodeAnalyzer(repo_path, repo_analysis['repo_type'])
        code_analysis = self.code_analyzer.analyze()
        
        logger.info(f"Found {len(code_analysis.get('functions', []))} functions, {len(code_analysis.get('classes', []))} classes")
        
        # Step 3: Generate tests
        self.test_generator = TestGenerator(repo_path, repo_analysis['repo_type'], self.llm_orchestrator)
        test_suite = self.test_generator.generate_tests(code_analysis)
        
        logger.info(f"Generated {len(test_suite.get('test_files', []))} test files")
        
        # Step 4: Run generated tests (if possible)
        test_results = await self._run_generated_tests(repo_path, repo_analysis['repo_type'])
        
        # Step 5: Calculate metrics
        coverage = self._calculate_code_coverage(code_analysis, test_suite)
        reliability = self._calculate_code_reliability(test_results)
        
        # Step 6: Identify issues and bugs
        bugs = self._identify_code_issues(code_analysis, test_results)
        self.bugs.extend(bugs)
        
        # Step 7: Calculate score
        score = self.scoring_engine.calculate_score(
            coverage=coverage,
            reliability=reliability,
            bugs=bugs,
        )
        
        # Compile results
        results = {
            "run_id": run_id,
            "repo_path": repo_path,
            "repo_type": repo_analysis['repo_type'],
            "repo_analysis": repo_analysis,
            "code_analysis": code_analysis,
            "test_suite": test_suite,
            "test_results": test_results,
            "coverage": coverage,
            "reliability": reliability,
            "score": score,
            "bugs": bugs,
            "recommendations": self._generate_recommendations(code_analysis, test_suite, bugs),
        }
        
        self.telemetry.save_test_results(results)
        
        return results
    
    async def _run_generated_tests(self, repo_path: str, repo_type: str) -> Dict[str, Any]:
        """Run the generated tests"""
        test_results = {
            "total": 0,
            "passed": 0,
            "failed": 0,
            "errors": [],
        }
        
        try:
            if repo_type == "python":
                # Try to run pytest
                import subprocess
                result = subprocess.run(
                    ["pytest", "tests/", "-v", "--tb=short"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=300,
                )
                
                test_results["total"] = len([line for line in result.stdout.split("\n") if "PASSED" in line or "FAILED" in line])
                test_results["passed"] = len([line for line in result.stdout.split("\n") if "PASSED" in line])
                test_results["failed"] = len([line for line in result.stdout.split("\n") if "FAILED" in line])
                test_results["output"] = result.stdout
                test_results["errors"] = result.stderr.split("\n") if result.stderr else []
            
            elif repo_type == "javascript":
                # Try to run jest or npm test
                import subprocess
                result = subprocess.run(
                    ["npm", "test", "--", "--passWithNoTests"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=300,
                )
                
                test_results["output"] = result.stdout
                test_results["errors"] = result.stderr.split("\n") if result.stderr else []
        
        except Exception as e:
            logger.warning(f"Could not run tests: {e}")
            test_results["error"] = str(e)
        
        return test_results
    
    def _calculate_code_coverage(self, code_analysis: Dict, test_suite: Dict) -> float:
        """Calculate code coverage from analysis"""
        total_functions = len(code_analysis.get("functions", []))
        total_classes = len(code_analysis.get("classes", []))
        total_endpoints = len(code_analysis.get("api_endpoints", []))
        
        total_code_units = total_functions + total_classes + total_endpoints
        
        if total_code_units == 0:
            return 0.0
        
        # Count what's being tested
        tested_units = 0
        
        # Count functions with tests
        for test_file in test_suite.get("test_files", []):
            for test in test_file.get("tests", []):
                if test.get("type") in ["happy_path", "edge_case", "error_handling"]:
                    tested_units += 1
        
        # Simple coverage calculation
        coverage = min(1.0, tested_units / total_code_units) if total_code_units > 0 else 0.0
        
        return coverage
    
    def _calculate_code_reliability(self, test_results: Dict) -> float:
        """Calculate reliability from test results"""
        total = test_results.get("total", 0)
        passed = test_results.get("passed", 0)
        
        if total == 0:
            return 0.0
        
        return passed / total
    
    def _identify_code_issues(self, code_analysis: Dict, test_results: Dict) -> List[Dict[str, Any]]:
        """Identify issues in the code"""
        bugs = []
        
        # Check for high complexity functions
        for func in code_analysis.get("functions", []):
            if func.get("complexity", 0) > 10:
                bugs.append({
                    "severity": "warning",
                    "type": "high_complexity",
                    "file": func["file"],
                    "function": func["name"],
                    "complexity": func["complexity"],
                    "message": f"Function {func['name']} has high cyclomatic complexity ({func['complexity']})",
                })
        
        # Check for functions without error handling
        for func in code_analysis.get("functions", []):
            if func.get("complexity", 0) > 5 and not func.get("has_error_handling", False):
                bugs.append({
                    "severity": "warning",
                    "type": "missing_error_handling",
                    "file": func["file"],
                    "function": func["name"],
                    "message": f"Function {func['name']} may need error handling",
                })
        
        # Check for failed tests
        if test_results.get("failed", 0) > 0:
            bugs.append({
                "severity": "critical",
                "type": "test_failure",
                "count": test_results["failed"],
                "message": f"{test_results['failed']} test(s) failed",
            })
        
        return bugs
    
    def _generate_recommendations(self, code_analysis: Dict, test_suite: Dict, bugs: List[Dict]) -> List[str]:
        """Generate recommendations for production readiness"""
        recommendations = []
        
        # Check test coverage
        total_functions = len(code_analysis.get("functions", []))
        test_files = len(test_suite.get("test_files", []))
        
        if test_files == 0:
            recommendations.append("No tests found. Generate comprehensive test suite before production.")
        elif test_files < total_functions / 2:
            recommendations.append(f"Low test coverage. Only {test_files} test files for {total_functions} functions.")
        
        # Check for API endpoints without tests
        endpoints = code_analysis.get("api_endpoints", [])
        api_tests = len([t for t in test_suite.get("api_tests", [])])
        if endpoints and api_tests == 0:
            recommendations.append(f"API endpoints found but no API tests generated. Add API testing.")
        
        # Check for critical bugs
        critical_bugs = [b for b in bugs if b.get("severity") == "critical"]
        if critical_bugs:
            recommendations.append(f"{len(critical_bugs)} critical issue(s) found. Fix before production.")
        
        # Check for high complexity
        high_complexity = [b for b in bugs if b.get("type") == "high_complexity"]
        if high_complexity:
            recommendations.append(f"{len(high_complexity)} function(s) with high complexity. Consider refactoring.")
        
        if not recommendations:
            recommendations.append("Code appears production-ready. Continue with deployment.")
        
        return recommendations
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
    
    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()
