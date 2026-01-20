"""
Repository Analyzer: Analyzes code repositories
"""
from typing import Dict, List, Any, Optional
from pathlib import Path
import subprocess
import os
import json
import logging

logger = logging.getLogger(__name__)


class RepoAnalyzer:
    """Analyzes code repositories to understand structure and type"""
    
    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)
        self.repo_type: Optional[str] = None
        self.project_structure: Dict[str, Any] = {}
    
    def analyze(self) -> Dict[str, Any]:
        """Perform comprehensive repository analysis"""
        if not self.repo_path.exists():
            raise ValueError(f"Repository path does not exist: {self.repo_path}")
        
        return {
            "repo_type": self._detect_repo_type(),
            "project_structure": self._analyze_structure(),
            "dependencies": self._analyze_dependencies(),
            "entry_points": self._find_entry_points(),
            "test_coverage": self._analyze_existing_tests(),
            "code_metrics": self._calculate_metrics(),
        }
    
    def _detect_repo_type(self) -> str:
        """Detect the type of project"""
        # Check for package.json (Node.js/JavaScript)
        if (self.repo_path / "package.json").exists():
            return "javascript"
        
        # Check for requirements.txt or pyproject.toml (Python)
        if (self.repo_path / "requirements.txt").exists() or (self.repo_path / "pyproject.toml").exists():
            return "python"
        
        # Check for Cargo.toml (Rust)
        if (self.repo_path / "Cargo.toml").exists():
            return "rust"
        
        # Check for go.mod (Go)
        if (self.repo_path / "go.mod").exists():
            return "go"
        
        # Check for pom.xml (Java/Maven)
        if (self.repo_path / "pom.xml").exists():
            return "java"
        
        # Check for Gemfile (Ruby)
        if (self.repo_path / "Gemfile").exists():
            return "ruby"
        
        # Check for web app indicators
        if (self.repo_path / "index.html").exists() or (self.repo_path / "public").exists():
            return "web_app"
        
        return "unknown"
    
    def _analyze_structure(self) -> Dict[str, Any]:
        """Analyze project structure"""
        structure = {
            "files": [],
            "directories": [],
            "main_files": [],
            "config_files": [],
        }
        
        # Walk through repository
        for root, dirs, files in os.walk(self.repo_path):
            # Skip hidden directories and common ignore patterns
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__', 'venv', '.git']]
            
            root_path = Path(root)
            rel_path = root_path.relative_to(self.repo_path)
            
            for file in files:
                if file.startswith('.'):
                    continue
                
                file_path = root_path / file
                rel_file_path = rel_path / file
                
                structure["files"].append(str(rel_file_path))
                
                # Identify main files
                if file in ["main.py", "app.py", "index.js", "main.rs", "main.go"]:
                    structure["main_files"].append(str(rel_file_path))
                
                # Identify config files
                if file.endswith(('.json', '.yaml', '.yml', '.toml', '.ini', '.env')):
                    structure["config_files"].append(str(rel_file_path))
        
        return structure
    
    def _analyze_dependencies(self) -> Dict[str, Any]:
        """Analyze project dependencies"""
        dependencies = {
            "runtime": [],
            "dev": [],
            "package_manager": None,
        }
        
        repo_type = self._detect_repo_type()
        
        if repo_type == "python":
            dependencies["package_manager"] = "pip"
            req_file = self.repo_path / "requirements.txt"
            if req_file.exists():
                with open(req_file, "r") as f:
                    dependencies["runtime"] = [line.strip() for line in f if line.strip() and not line.startswith("#")]
        
        elif repo_type == "javascript":
            package_json = self.repo_path / "package.json"
            if package_json.exists():
                with open(package_json, "r") as f:
                    pkg_data = json.load(f)
                    dependencies["package_manager"] = "npm"
                    dependencies["runtime"] = list(pkg_data.get("dependencies", {}).keys())
                    dependencies["dev"] = list(pkg_data.get("devDependencies", {}).keys())
        
        return dependencies
    
    def _find_entry_points(self) -> List[str]:
        """Find application entry points"""
        entry_points = []
        
        repo_type = self._detect_repo_type()
        
        if repo_type == "python":
            # Look for common entry points
            for pattern in ["main.py", "app.py", "run.py", "manage.py", "wsgi.py", "asgi.py"]:
                if (self.repo_path / pattern).exists():
                    entry_points.append(pattern)
            
            # Look for __main__ modules
            for py_file in self.repo_path.rglob("*.py"):
                if self._has_main_block(py_file):
                    entry_points.append(str(py_file.relative_to(self.repo_path)))
        
        elif repo_type == "javascript":
            package_json = self.repo_path / "package.json"
            if package_json.exists():
                with open(package_json, "r") as f:
                    pkg_data = json.load(f)
                    if "main" in pkg_data:
                        entry_points.append(pkg_data["main"])
                    if "scripts" in pkg_data:
                        # Entry points might be in scripts
                        for script_name, script_cmd in pkg_data["scripts"].items():
                            if "start" in script_name.lower() or "dev" in script_name.lower():
                                entry_points.append(script_cmd)
        
        elif repo_type == "web_app":
            # Look for index files
            for pattern in ["index.html", "index.js", "index.tsx", "index.ts"]:
                if (self.repo_path / pattern).exists():
                    entry_points.append(pattern)
        
        return entry_points
    
    def _has_main_block(self, file_path: Path) -> bool:
        """Check if Python file has __main__ block"""
        try:
            with open(file_path, "r") as f:
                content = f.read()
                return 'if __name__ == "__main__"' in content
        except:
            return False
    
    def _analyze_existing_tests(self) -> Dict[str, Any]:
        """Analyze existing test coverage"""
        test_info = {
            "test_files": [],
            "test_frameworks": [],
            "coverage_exists": False,
        }
        
        # Find test files
        test_patterns = ["test_*.py", "*_test.py", "*.test.js", "*.spec.js", "*.test.ts", "*.spec.ts"]
        
        for pattern in test_patterns:
            for test_file in self.repo_path.rglob(pattern):
                if "node_modules" not in str(test_file) and "__pycache__" not in str(test_file):
                    test_info["test_files"].append(str(test_file.relative_to(self.repo_path)))
        
        # Detect test frameworks
        if any("pytest" in str(f) or "unittest" in str(f) for f in test_info["test_files"]):
            test_info["test_frameworks"].append("pytest")
        
        if any("jest" in str(f) or ".test." in str(f) for f in test_info["test_files"]):
            test_info["test_frameworks"].append("jest")
        
        # Check for coverage files
        coverage_files = list(self.repo_path.rglob(".coverage")) + list(self.repo_path.rglob("coverage.xml"))
        test_info["coverage_exists"] = len(coverage_files) > 0
        
        return test_info
    
    def _calculate_metrics(self) -> Dict[str, Any]:
        """Calculate basic code metrics"""
        metrics = {
            "total_files": 0,
            "total_lines": 0,
            "languages": {},
        }
        
        # Count files and lines by language
        language_extensions = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".jsx": "javascript",
            ".tsx": "typescript",
            ".rs": "rust",
            ".go": "go",
            ".java": "java",
            ".rb": "ruby",
            ".html": "html",
            ".css": "css",
        }
        
        for file_path in self.repo_path.rglob("*"):
            if file_path.is_file() and not any(skip in str(file_path) for skip in [".git", "node_modules", "__pycache__", "venv"]):
                ext = file_path.suffix
                if ext in language_extensions:
                    lang = language_extensions[ext]
                    metrics["total_files"] += 1
                    metrics["languages"][lang] = metrics["languages"].get(lang, 0) + 1
                    
                    # Count lines
                    try:
                        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                            lines = len(f.readlines())
                            metrics["total_lines"] += lines
                    except:
                        pass
        
        return metrics
