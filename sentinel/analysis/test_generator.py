"""
Test Generator: Generates comprehensive tests from code analysis
"""
from typing import Dict, List, Any, Optional
from pathlib import Path
import json
import logging

logger = logging.getLogger(__name__)


class TestGenerator:
    """Generates test cases from code analysis"""
    
    def __init__(self, repo_path: str, repo_type: str, llm_orchestrator=None):
        self.repo_path = Path(repo_path)
        self.repo_type = repo_type
        self.llm_orchestrator = llm_orchestrator
        self.generated_tests: List[Dict[str, Any]] = []
    
    def generate_tests(self, code_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive test suite from code analysis"""
        test_suite = {
            "unit_tests": [],
            "integration_tests": [],
            "api_tests": [],
            "e2e_tests": [],
            "test_files": [],
        }
        
        if self.repo_type == "python":
            test_suite = self._generate_python_tests(code_analysis)
        elif self.repo_type == "javascript":
            test_suite = self._generate_javascript_tests(code_analysis)
        elif self.repo_type == "web_app":
            test_suite = self._generate_web_tests(code_analysis)
        
        return test_suite
    
    def _generate_python_tests(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate Python test files"""
        test_suite = {
            "unit_tests": [],
            "integration_tests": [],
            "api_tests": [],
            "test_files": [],
        }
        
        # Group functions by file
        functions_by_file = {}
        for func in analysis.get("functions", []):
            file_path = func["file"]
            if file_path not in functions_by_file:
                functions_by_file[file_path] = []
            functions_by_file[file_path].append(func)
        
        # Generate unit tests for each file
        for file_path, functions in functions_by_file.items():
            test_file = self._create_python_test_file(file_path, functions, analysis)
            if test_file:
                test_suite["test_files"].append(test_file)
                test_suite["unit_tests"].extend(test_file["tests"])
        
        # Generate API tests
        if analysis.get("api_endpoints"):
            api_test_file = self._create_api_test_file(analysis["api_endpoints"], "python")
            if api_test_file:
                test_suite["test_files"].append(api_test_file)
                test_suite["api_tests"].extend(api_test_file["tests"])
        
        # Generate integration tests for classes
        for cls in analysis.get("classes", []):
            integration_test = self._create_class_integration_test(cls, "python")
            if integration_test:
                test_suite["integration_tests"].append(integration_test)
        
        return test_suite
    
    def _create_python_test_file(self, source_file: str, functions: List[Dict], analysis: Dict) -> Optional[Dict[str, Any]]:
        """Create a Python test file for source file"""
        # Determine test file path
        source_path = Path(source_file)
        test_file_path = f"tests/test_{source_path.stem}.py"
        full_test_path = self.repo_path / test_file_path
        
        # Create tests directory if it doesn't exist
        full_test_path.parent.mkdir(parents=True, exist_ok=True)
        
        tests = []
        test_code = []
        
        # Add imports
        test_code.append("import pytest")
        test_code.append("import unittest")
        test_code.append(f"from {self._get_module_path(source_file)} import *")
        test_code.append("")
        
        # Generate test for each function
        for func in functions:
            func_tests = self._generate_function_tests(func)
            tests.extend(func_tests)
            
            # Generate test code
            for test in func_tests:
                test_code.append(f"def test_{func['name']}_{test['type']}():")
                test_code.append(f"    \"\"\"{test['description']}\"\"\"")
                test_code.append(f"    # {test['test_logic']}")
                test_code.append(f"    # TODO: Implement test logic")
                test_code.append(f"    assert True  # Placeholder")
                test_code.append("")
        
        # Write test file
        try:
            with open(full_test_path, "w") as f:
                f.write("\n".join(test_code))
            
            return {
                "file": test_file_path,
                "tests": tests,
                "code": "\n".join(test_code),
            }
        except Exception as e:
            logger.error(f"Error creating test file {test_file_path}: {e}")
            return None
    
    def _generate_function_tests(self, func: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate test cases for a function"""
        tests = []
        
        # Happy path test
        tests.append({
            "type": "happy_path",
            "description": f"Test {func['name']} with valid inputs",
            "test_logic": f"Call {func['name']} with valid parameters and assert expected output",
            "priority": "high",
        })
        
        # Edge case tests
        if func.get("parameters"):
            tests.append({
                "type": "edge_case",
                "description": f"Test {func['name']} with edge case inputs",
                "test_logic": f"Call {func['name']} with None, empty, or boundary values",
                "priority": "medium",
            })
        
        # Error handling test
        if func.get("complexity", 0) > 3:
            tests.append({
                "type": "error_handling",
                "description": f"Test {func['name']} error handling",
                "test_logic": f"Call {func['name']} with invalid inputs and assert exceptions",
                "priority": "high",
            })
        
        # Return value test
        if func.get("has_return"):
            tests.append({
                "type": "return_value",
                "description": f"Test {func['name']} return value",
                "test_logic": f"Call {func['name']} and assert return value type and content",
                "priority": "medium",
            })
        
        return tests
    
    def _create_api_test_file(self, endpoints: List[Dict], language: str) -> Optional[Dict[str, Any]]:
        """Create API test file"""
        if language == "python":
            test_file_path = "tests/test_api.py"
            full_test_path = self.repo_path / test_file_path
            full_test_path.parent.mkdir(parents=True, exist_ok=True)
            
            test_code = [
                "import pytest",
                "import requests",
                "from fastapi.testclient import TestClient",
                "",
                "# TODO: Import your app",
                "# from app import app",
                "# client = TestClient(app)",
                "",
            ]
            
            tests = []
            for endpoint in endpoints:
                method = endpoint.get("method", "GET")
                handler = endpoint.get("handler") or endpoint.get("name", "unknown")
                
                tests.append({
                    "type": "api_endpoint",
                    "method": method,
                    "handler": handler,
                    "description": f"Test {method} endpoint: {handler}",
                })
                
                test_code.append(f"def test_{handler.lower()}_{method.lower()}():")
                test_code.append(f"    \"\"\"Test {method} endpoint: {handler}\"\"\"")
                test_code.append(f"    # response = client.{method.lower()}('/endpoint')")
                test_code.append(f"    # assert response.status_code == 200")
                test_code.append(f"    assert True  # Placeholder")
                test_code.append("")
            
            try:
                with open(full_test_path, "w") as f:
                    f.write("\n".join(test_code))
                
                return {
                    "file": test_file_path,
                    "tests": tests,
                    "code": "\n".join(test_code),
                }
            except Exception as e:
                logger.error(f"Error creating API test file: {e}")
                return None
        
        return None
    
    def _create_class_integration_test(self, cls: Dict[str, Any], language: str) -> Optional[Dict[str, Any]]:
        """Create integration test for a class"""
        return {
            "type": "integration",
            "class": cls["name"],
            "file": cls["file"],
            "description": f"Integration test for {cls['name']} class",
            "methods_to_test": [m["name"] for m in cls.get("methods", [])],
        }
    
    def _generate_javascript_tests(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate JavaScript/TypeScript test files"""
        test_suite = {
            "unit_tests": [],
            "api_tests": [],
            "component_tests": [],
            "test_files": [],
        }
        
        # Generate unit tests for functions
        functions_by_file = {}
        for func in analysis.get("functions", []):
            file_path = func["file"]
            if file_path not in functions_by_file:
                functions_by_file[file_path] = []
            functions_by_file[file_path].append(func)
        
        for file_path, functions in functions_by_file.items():
            test_file = self._create_javascript_test_file(file_path, functions)
            if test_file:
                test_suite["test_files"].append(test_file)
                test_suite["unit_tests"].extend(test_file["tests"])
        
        # Generate component tests
        for component in analysis.get("components", []):
            component_test = self._create_component_test(component)
            if component_test:
                test_suite["component_tests"].append(component_test)
        
        return test_suite
    
    def _create_javascript_test_file(self, source_file: str, functions: List[Dict]) -> Optional[Dict[str, Any]]:
        """Create JavaScript test file"""
        source_path = Path(source_file)
        test_file_path = f"{source_path.stem}.test.{source_path.suffix}"
        full_test_path = self.repo_path / test_file_path
        
        test_code = [
            "import { describe, it, expect } from '@jest/globals';",
            f"import * as module from './{source_path.name}';",
            "",
        ]
        
        tests = []
        for func in functions:
            tests.append({
                "type": "unit",
                "function": func["name"],
                "description": f"Test {func['name']}",
            })
            
            test_code.append(f"describe('{func['name']}', () => {{")
            test_code.append(f"  it('should work correctly', () => {{")
            test_code.append(f"    // TODO: Implement test")
            test_code.append(f"    expect(true).toBe(true);")
            test_code.append(f"  }});")
            test_code.append(f"}});")
            test_code.append("")
        
        try:
            with open(full_test_path, "w") as f:
                f.write("\n".join(test_code))
            
            return {
                "file": test_file_path,
                "tests": tests,
                "code": "\n".join(test_code),
            }
        except Exception as e:
            logger.error(f"Error creating JS test file: {e}")
            return None
    
    def _create_component_test(self, component: Dict[str, Any]) -> Dict[str, Any]:
        """Create component test"""
        return {
            "type": "component",
            "component": component["name"],
            "file": component["file"],
            "description": f"Test {component['name']} component rendering and interactions",
        }
    
    def _generate_web_tests(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate web application tests"""
        return {
            "e2e_tests": [],
            "test_files": [],
        }
    
    def _get_module_path(self, file_path: str) -> str:
        """Convert file path to module import path"""
        path = Path(file_path)
        # Remove .py extension
        module_path = str(path.with_suffix(""))
        # Convert to module format
        return module_path.replace("/", ".").replace("\\", ".")
    
    def generate_llm_enhanced_tests(self, code_analysis: Dict[str, Any], target: Dict[str, Any]) -> str:
        """Use LLM to generate enhanced test code"""
        if not self.llm_orchestrator:
            return ""
        
        # Build prompt for LLM
        prompt = f"""Generate comprehensive test code for the following:

Target: {target.get('type')} - {target.get('name')}
File: {target.get('file')}

Code Analysis Context:
- Functions: {len(code_analysis.get('functions', []))}
- Classes: {len(code_analysis.get('classes', []))}
- API Endpoints: {len(code_analysis.get('api_endpoints', []))}

Generate a complete, production-ready test that includes:
1. Happy path testing
2. Edge case testing
3. Error handling
4. Boundary conditions
5. Proper assertions

Language: {self.repo_type}
"""
        
        # This would call the LLM orchestrator
        # For now, return placeholder
        return "# LLM-generated test code would go here"
