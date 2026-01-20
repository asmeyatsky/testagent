"""
Code Analyzer: Deep analysis of code structure and logic
"""
from typing import Dict, List, Any, Optional, Set
from pathlib import Path
import ast
import re
import logging

logger = logging.getLogger(__name__)


class CodeAnalyzer:
    """Analyzes code to understand functions, classes, and logic flow"""
    
    def __init__(self, repo_path: str, repo_type: str):
        self.repo_path = Path(repo_path)
        self.repo_type = repo_type
        self.functions: List[Dict[str, Any]] = []
        self.classes: List[Dict[str, Any]] = []
        self.imports: Dict[str, List[str]] = {}
        self.api_endpoints: List[Dict[str, Any]] = []
        self.database_models: List[Dict[str, Any]] = []
    
    def analyze(self) -> Dict[str, Any]:
        """Perform comprehensive code analysis"""
        if self.repo_type == "python":
            return self._analyze_python()
        elif self.repo_type == "javascript":
            return self._analyze_javascript()
        elif self.repo_type == "web_app":
            return self._analyze_web_app()
        else:
            return {"error": f"Unsupported repo type: {self.repo_type}"}
    
    def _analyze_python(self) -> Dict[str, Any]:
        """Analyze Python codebase"""
        analysis = {
            "functions": [],
            "classes": [],
            "api_endpoints": [],
            "database_models": [],
            "dependencies": [],
            "test_targets": [],
        }
        
        # Find all Python files
        python_files = list(self.repo_path.rglob("*.py"))
        python_files = [f for f in python_files if "test" not in str(f).lower() and "__pycache__" not in str(f)]
        
        for py_file in python_files:
            try:
                with open(py_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    tree = ast.parse(content, filename=str(py_file))
                    
                    file_analysis = self._analyze_python_file(tree, py_file)
                    analysis["functions"].extend(file_analysis["functions"])
                    analysis["classes"].extend(file_analysis["classes"])
                    analysis["api_endpoints"].extend(file_analysis["api_endpoints"])
                    analysis["database_models"].extend(file_analysis["database_models"])
                    analysis["dependencies"].extend(file_analysis["dependencies"])
            except Exception as e:
                logger.warning(f"Error analyzing {py_file}: {e}")
        
        # Identify test targets
        analysis["test_targets"] = self._identify_test_targets(analysis)
        
        return analysis
    
    def _analyze_python_file(self, tree: ast.AST, file_path: Path) -> Dict[str, Any]:
        """Analyze a single Python file"""
        file_analysis = {
            "functions": [],
            "classes": [],
            "api_endpoints": [],
            "database_models": [],
            "dependencies": [],
        }
        
        rel_path = str(file_path.relative_to(self.repo_path))
        
        for node in ast.walk(tree):
            # Analyze functions
            if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                func_info = self._analyze_function(node, rel_path)
                file_analysis["functions"].append(func_info)
                
                # Check if it's an API endpoint
                if self._is_api_endpoint(node, tree):
                    file_analysis["api_endpoints"].append({
                        "type": "function",
                        "name": node.name,
                        "file": rel_path,
                        "decorators": [d.id if isinstance(d, ast.Name) else "unknown" for d in node.decorator_list if isinstance(d, ast.Name)],
                        "parameters": [arg.arg for arg in node.args.args],
                    })
            
            # Analyze classes
            elif isinstance(node, ast.ClassDef):
                class_info = self._analyze_class(node, rel_path)
                file_analysis["classes"].append(class_info)
                
                # Check if it's a database model
                if self._is_database_model(node):
                    file_analysis["database_models"].append({
                        "name": node.name,
                        "file": rel_path,
                        "fields": self._extract_model_fields(node),
                    })
            
            # Analyze imports
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    file_analysis["dependencies"].append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    file_analysis["dependencies"].append(node.module)
        
        return file_analysis
    
    def _analyze_function(self, node: ast.FunctionDef, file_path: str) -> Dict[str, Any]:
        """Analyze a function definition"""
        parameters = []
        for arg in node.args.args:
            param_info = {"name": arg.arg}
            if arg.annotation:
                try:
                    if hasattr(ast, 'unparse'):
                        param_info["type"] = ast.unparse(arg.annotation)
                    else:
                        # Fallback for older Python versions
                        param_info["type"] = self._ast_to_string(arg.annotation)
                except:
                    param_info["type"] = "unknown"
            parameters.append(param_info)
        
        return {
            "name": node.name,
            "file": file_path,
            "parameters": parameters,
            "is_async": isinstance(node, ast.AsyncFunctionDef),
            "decorators": [self._get_decorator_name(d) for d in node.decorator_list],
            "complexity": self._calculate_complexity(node),
            "has_return": any(isinstance(n, ast.Return) for n in ast.walk(node)),
        }
    
    def _analyze_class(self, node: ast.ClassDef, file_path: str) -> Dict[str, Any]:
        """Analyze a class definition"""
        methods = []
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                methods.append({
                    "name": item.name,
                    "is_async": isinstance(item, ast.AsyncFunctionDef),
                    "parameters": [arg.arg for arg in item.args.args],
                })
        
        return {
            "name": node.name,
            "file": file_path,
            "methods": methods,
            "bases": [self._get_base_name(b) for b in node.bases],
        }
    
    def _get_decorator_name(self, decorator: ast.AST) -> str:
        """Extract decorator name"""
        if isinstance(decorator, ast.Name):
            return decorator.id
        elif isinstance(decorator, ast.Attribute):
            return decorator.attr
        elif isinstance(decorator, ast.Call):
            if isinstance(decorator.func, ast.Name):
                return decorator.func.id
            elif isinstance(decorator.func, ast.Attribute):
                return decorator.func.attr
        return "unknown"
    
    def _get_base_name(self, base: ast.AST) -> str:
        """Extract base class name"""
        if isinstance(base, ast.Name):
            return base.id
        elif isinstance(base, ast.Attribute):
            return base.attr
        return "unknown"
    
    def _is_api_endpoint(self, node: ast.FunctionDef, tree: ast.AST) -> bool:
        """Check if function is an API endpoint"""
        # Check decorators
        decorator_names = [self._get_decorator_name(d) for d in node.decorator_list]
        api_decorators = ["route", "get", "post", "put", "delete", "patch", "app.route", "router.get", "router.post"]
        return any(dec in str(decorator_names) for dec in api_decorators)
    
    def _is_database_model(self, node: ast.ClassDef) -> bool:
        """Check if class is a database model"""
        # Check base classes
        base_names = [self._get_base_name(b) for b in node.bases]
        model_bases = ["Model", "Base", "db.Model", "SQLModel"]
        return any(base in str(base_names) for base in model_bases)
    
    def _extract_model_fields(self, node: ast.ClassDef) -> List[Dict[str, Any]]:
        """Extract fields from a database model"""
        fields = []
        for item in node.body:
            if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                field_name = item.target.id
                field_type = "unknown"
                if item.annotation:
                    try:
                        if hasattr(ast, 'unparse'):
                            field_type = ast.unparse(item.annotation)
                        else:
                            field_type = self._ast_to_string(item.annotation)
                    except:
                        field_type = "unknown"
                fields.append({"name": field_name, "type": field_type})
        return fields
    
    def _calculate_complexity(self, node: ast.AST) -> int:
        """Calculate cyclomatic complexity"""
        complexity = 1  # Base complexity
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor, ast.ExceptHandler)):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1
        return complexity
    
    def _analyze_javascript(self) -> Dict[str, Any]:
        """Analyze JavaScript/TypeScript codebase"""
        analysis = {
            "functions": [],
            "classes": [],
            "api_endpoints": [],
            "components": [],
            "test_targets": [],
        }
        
        # Find JS/TS files
        js_files = list(self.repo_path.rglob("*.js")) + list(self.repo_path.rglob("*.ts"))
        js_files = [f for f in js_files if "test" not in str(f).lower() and "node_modules" not in str(f)]
        
        for js_file in js_files:
            try:
                with open(js_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    file_analysis = self._analyze_javascript_file(content, js_file)
                    analysis["functions"].extend(file_analysis["functions"])
                    analysis["api_endpoints"].extend(file_analysis["api_endpoints"])
                    analysis["components"].extend(file_analysis["components"])
            except Exception as e:
                logger.warning(f"Error analyzing {js_file}: {e}")
        
        analysis["test_targets"] = self._identify_test_targets(analysis)
        
        return analysis
    
    def _analyze_javascript_file(self, content: str, file_path: Path) -> Dict[str, Any]:
        """Analyze a JavaScript/TypeScript file"""
        file_analysis = {
            "functions": [],
            "api_endpoints": [],
            "components": [],
        }
        
        rel_path = str(file_path.relative_to(self.repo_path))
        
        # Extract functions
        function_pattern = r'(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\([^)]*\)'
        for match in re.finditer(function_pattern, content):
            file_analysis["functions"].append({
                "name": match.group(1),
                "file": rel_path,
            })
        
        # Extract arrow functions
        arrow_pattern = r'(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\([^)]*\)\s*=>'
        for match in re.finditer(arrow_pattern, content):
            file_analysis["functions"].append({
                "name": match.group(1),
                "file": rel_path,
            })
        
        # Check for API routes (Express, Fastify, etc.)
        if "app.get" in content or "app.post" in content or "router." in content:
            route_pattern = r'(?:app|router)\.(get|post|put|delete|patch)\s*\([^,]+,\s*(\w+)'
            for match in re.finditer(route_pattern, content):
                file_analysis["api_endpoints"].append({
                    "method": match.group(1).upper(),
                    "handler": match.group(2),
                    "file": rel_path,
                })
        
        # Check for React components
        if "React" in content or "export default" in content:
            component_pattern = r'(?:export\s+)?(?:default\s+)?(?:function|const)\s+(\w+)\s*[=\(]'
            for match in re.finditer(component_pattern, content):
                if match.group(1)[0].isupper():  # React components start with uppercase
                    file_analysis["components"].append({
                        "name": match.group(1),
                        "file": rel_path,
                    })
        
        return file_analysis
    
    def _analyze_web_app(self) -> Dict[str, Any]:
        """Analyze web application structure"""
        return {
            "html_files": list(self.repo_path.rglob("*.html")),
            "css_files": list(self.repo_path.rglob("*.css")),
            "js_files": list(self.repo_path.rglob("*.js")),
        }
    
    def _identify_test_targets(self, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify what should be tested"""
        targets = []
        
        # Functions that should be tested
        for func in analysis.get("functions", []):
            if not func["name"].startswith("_"):  # Skip private functions
                targets.append({
                    "type": "function",
                    "name": func["name"],
                    "file": func["file"],
                    "priority": "high" if func.get("complexity", 0) > 5 else "medium",
                })
        
        # API endpoints should be tested
        for endpoint in analysis.get("api_endpoints", []):
            targets.append({
                "type": "api_endpoint",
                "name": endpoint.get("name") or endpoint.get("handler", "unknown"),
                "file": endpoint["file"],
                "priority": "high",
            })
        
        # Classes should be tested
        for cls in analysis.get("classes", []):
            targets.append({
                "type": "class",
                "name": cls["name"],
                "file": cls["file"],
                "priority": "high",
            })
        
        return targets
    
    def _ast_to_string(self, node: ast.AST) -> str:
        """Convert AST node to string (fallback for older Python)"""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._ast_to_string(node.value)}.{node.attr}"
        elif isinstance(node, ast.Constant):
            return str(node.value)
        else:
            return "unknown"
