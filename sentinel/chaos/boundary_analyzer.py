"""
Boundary Value Analysis: Tests edge cases
"""
from typing import Dict, List, Any, Optional
from playwright.async_api import Page
import random
import re


class BoundaryAnalyzer:
    """Generates boundary test cases for inputs"""
    
    def __init__(self, page: Page):
        self.page = page
    
    async def generate_test_cases(self, input_description: str) -> List[Dict[str, Any]]:
        """Generate boundary test cases for an input"""
        test_cases = []
        
        # Detect input type
        input_type = await self._detect_input_type(input_description)
        
        if input_type == "numeric":
            test_cases.extend(self._generate_numeric_boundaries())
        elif input_type == "age":
            test_cases.extend(self._generate_age_boundaries())
        elif input_type == "email":
            test_cases.extend(self._generate_email_boundaries())
        elif input_type == "password":
            test_cases.extend(self._generate_password_boundaries())
        elif input_type == "text":
            test_cases.extend(self._generate_text_boundaries())
        elif input_type == "date":
            test_cases.extend(self._generate_date_boundaries())
        
        return test_cases
    
    async def _detect_input_type(self, description: str) -> str:
        """Detect the type of input from description"""
        desc_lower = description.lower()
        
        if "age" in desc_lower:
            return "age"
        elif "email" in desc_lower:
            return "email"
        elif "password" in desc_lower:
            return "password"
        elif any(word in desc_lower for word in ["date", "birthday", "dob"]):
            return "date"
        elif any(word in desc_lower for word in ["number", "count", "quantity", "amount", "price"]):
            return "numeric"
        else:
            return "text"
    
    def _generate_numeric_boundaries(self) -> List[Dict[str, Any]]:
        """Generate numeric boundary values"""
        return [
            {"value": "-1", "expected": "error", "reason": "Negative number"},
            {"value": "0", "expected": "valid_or_error", "reason": "Zero boundary"},
            {"value": "1", "expected": "valid", "reason": "Minimum positive"},
            {"value": "999999999", "expected": "valid_or_error", "reason": "Very large number"},
            {"value": "abc", "expected": "error", "reason": "Non-numeric"},
            {"value": "1.5", "expected": "valid_or_error", "reason": "Decimal"},
            {"value": "", "expected": "error", "reason": "Empty"},
            {"value": " ", "expected": "error", "reason": "Whitespace"},
        ]
    
    def _generate_age_boundaries(self) -> List[Dict[str, Any]]:
        """Generate age boundary values"""
        return [
            {"value": "-1", "expected": "error", "reason": "Negative age"},
            {"value": "0", "expected": "error", "reason": "Zero age"},
            {"value": "1", "expected": "valid", "reason": "Minimum valid age"},
            {"value": "17", "expected": "valid", "reason": "Below 18"},
            {"value": "18", "expected": "valid", "reason": "Exactly 18"},
            {"value": "150", "expected": "error", "reason": "Unrealistic age"},
            {"value": "abc", "expected": "error", "reason": "Non-numeric"},
            {"value": "", "expected": "error", "reason": "Empty"},
        ]
    
    def _generate_email_boundaries(self) -> List[Dict[str, Any]]:
        """Generate email boundary values"""
        return [
            {"value": "test@example.com", "expected": "valid", "reason": "Valid email"},
            {"value": "invalid", "expected": "error", "reason": "No @ symbol"},
            {"value": "@example.com", "expected": "error", "reason": "No local part"},
            {"value": "test@", "expected": "error", "reason": "No domain"},
            {"value": "test@example", "expected": "error", "reason": "No TLD"},
            {"value": "test..test@example.com", "expected": "error", "reason": "Double dots"},
            {"value": "test@example..com", "expected": "error", "reason": "Double dots in domain"},
            {"value": "", "expected": "error", "reason": "Empty"},
            {"value": "test@example.co.uk", "expected": "valid", "reason": "Multi-part TLD"},
            {"value": "test+tag@example.com", "expected": "valid", "reason": "Plus sign"},
            {"value": "a" * 100 + "@example.com", "expected": "valid_or_error", "reason": "Very long local part"},
        ]
    
    def _generate_password_boundaries(self) -> List[Dict[str, Any]]:
        """Generate password boundary values"""
        return [
            {"value": "", "expected": "error", "reason": "Empty password"},
            {"value": "a", "expected": "error", "reason": "Too short"},
            {"value": "abc", "expected": "error", "reason": "Too short"},
            {"value": "password123", "expected": "valid", "reason": "Valid password"},
            {"value": "P@ssw0rd!", "expected": "valid", "reason": "Complex password"},
            {"value": "a" * 1000, "expected": "valid_or_error", "reason": "Very long password"},
            {"value": " ", "expected": "error", "reason": "Whitespace only"},
            {"value": "password", "expected": "valid_or_error", "reason": "Common password"},
        ]
    
    def _generate_text_boundaries(self) -> List[Dict[str, Any]]:
        """Generate text boundary values"""
        return [
            {"value": "", "expected": "valid_or_error", "reason": "Empty string"},
            {"value": " ", "expected": "valid_or_error", "reason": "Whitespace"},
            {"value": "a", "expected": "valid", "reason": "Single character"},
            {"value": "a" * 1000, "expected": "valid_or_error", "reason": "Very long text"},
            {"value": "test<script>alert('xss')</script>", "expected": "error_or_sanitized", "reason": "XSS attempt"},
            {"value": "test' OR '1'='1", "expected": "error_or_sanitized", "reason": "SQL injection attempt"},
            {"value": "test\nnewline", "expected": "valid_or_error", "reason": "Newline character"},
            {"value": "test\t tab", "expected": "valid_or_error", "reason": "Tab character"},
        ]
    
    def _generate_date_boundaries(self) -> List[Dict[str, Any]]:
        """Generate date boundary values"""
        from datetime import datetime, timedelta
        
        today = datetime.now()
        past = today - timedelta(days=365*100)  # 100 years ago
        future = today + timedelta(days=365*100)  # 100 years from now
        
        return [
            {"value": today.strftime("%Y-%m-%d"), "expected": "valid", "reason": "Today"},
            {"value": past.strftime("%Y-%m-%d"), "expected": "valid_or_error", "reason": "Very old date"},
            {"value": future.strftime("%Y-%m-%d"), "expected": "valid_or_error", "reason": "Future date"},
            {"value": "invalid-date", "expected": "error", "reason": "Invalid format"},
            {"value": "2024-13-45", "expected": "error", "reason": "Invalid date values"},
            {"value": "", "expected": "error", "reason": "Empty"},
        ]
    
    async def test_boundaries(self, input_description: str) -> List[Dict[str, Any]]:
        """Test all boundary cases and return results"""
        test_cases = await self.generate_test_cases(input_description)
        results = []
        
        for test_case in test_cases:
            result = {
                "test_case": test_case,
                "executed": False,
                "actual_result": None,
                "passed": None,
            }
            
            # In a real implementation, we would execute the test
            # For now, we just return the test cases
            results.append(result)
        
        return results
