"""
PII Masking: Masks personally identifiable information
"""
import re
from typing import Dict, Any, List
from ..config import SentinelConfig


class PIIMasker:
    """Masks PII in screenshots and logs"""
    
    def __init__(self, config: SentinelConfig):
        self.config = config
        self.patterns = []
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Compile PII detection patterns"""
        # Use patterns from config or defaults
        patterns = self.config.security.pii_patterns if self.config.security.pii_patterns else [
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
            r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',  # Credit card
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
            r'\b\d{3}-\d{3}-\d{4}\b',  # Phone
        ]
        
        self.patterns = [re.compile(pattern, re.IGNORECASE) for pattern in patterns]
    
    def mask_text(self, text: str) -> str:
        """Mask PII in text"""
        if not self.config.security.pii_masking_enabled:
            return text
        
        masked_text = text
        for pattern in self.patterns:
            masked_text = pattern.sub(self._mask_replacement, masked_text)
        
        return masked_text
    
    def mask_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively mask PII in dictionary"""
        if not self.config.security.pii_masking_enabled:
            return data
        
        masked = {}
        for key, value in data.items():
            if isinstance(value, str):
                masked[key] = self.mask_text(value)
            elif isinstance(value, dict):
                masked[key] = self.mask_dict(value)
            elif isinstance(value, list):
                masked[key] = [self.mask_dict(item) if isinstance(item, dict) else self.mask_text(item) if isinstance(item, str) else item for item in value]
            else:
                masked[key] = value
        
        return masked
    
    def _mask_replacement(self, match: re.Match) -> str:
        """Generate mask replacement for matched PII"""
        matched_text = match.group(0)
        # Replace with asterisks, keeping first and last character for context
        if len(matched_text) <= 4:
            return "****"
        else:
            return matched_text[0] + "*" * (len(matched_text) - 2) + matched_text[-1]
    
    def detect_pii(self, text: str) -> List[Dict[str, Any]]:
        """Detect PII in text without masking"""
        detected = []
        for pattern in self.patterns:
            for match in pattern.finditer(text):
                detected.append({
                    "type": self._classify_pii(match.group(0)),
                    "value": match.group(0),
                    "start": match.start(),
                    "end": match.end(),
                })
        return detected
    
    def _classify_pii(self, text: str) -> str:
        """Classify type of PII"""
        if re.match(r'\b\d{3}-\d{2}-\d{4}\b', text):
            return "SSN"
        elif re.match(r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b', text):
            return "Credit Card"
        elif re.match(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text):
            return "Email"
        elif re.match(r'\b\d{3}-\d{3}-\d{4}\b', text):
            return "Phone"
        else:
            return "Unknown"
