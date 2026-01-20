"""
Launch Readiness Scoring: S = (W1 * C) + (W2 * R) - (W3 * B)
"""
from typing import Dict, List, Any
from ..config import SentinelConfig


class ScoringEngine:
    """Calculates Sentinel Score for launch readiness"""
    
    def __init__(self, config: SentinelConfig):
        self.config = config
    
    def calculate_score(
        self,
        coverage: float,
        reliability: float,
        bugs: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Calculate Sentinel Score
        
        S = (W1 * C) + (W2 * R) - (W3 * B)
        
        Where:
        - C = Coverage (% of interactive elements exercised)
        - R = Reliability (success rate of happy path flows)
        - B = Weighted bug count (Critical = 10, Warning = 1)
        - W = Weights (user-defined)
        """
        # Calculate weighted bug score
        bug_score = self._calculate_bug_score(bugs)
        
        # Calculate components
        coverage_component = self.config.scoring.w_coverage * coverage
        reliability_component = self.config.scoring.w_reliability * reliability
        bug_component = self.config.scoring.w_bugs * bug_score
        
        # Calculate final score
        score = coverage_component + reliability_component - bug_component
        
        # Normalize to 0-100 scale
        normalized_score = max(0, min(100, score * 100))
        
        return {
            "score": normalized_score,
            "components": {
                "coverage": {
                    "value": coverage,
                    "weight": self.config.scoring.w_coverage,
                    "contribution": coverage_component * 100,
                },
                "reliability": {
                    "value": reliability,
                    "weight": self.config.scoring.w_reliability,
                    "contribution": reliability_component * 100,
                },
                "bugs": {
                    "value": bug_score,
                    "weight": self.config.scoring.w_bugs,
                    "contribution": bug_component * 100,
                },
            },
            "bugs": {
                "total": len(bugs),
                "critical": len([b for b in bugs if b.get("severity") == "critical"]),
                "warning": len([b for b in bugs if b.get("severity") == "warning"]),
            },
            "recommendation": self._get_recommendation(normalized_score),
        }
    
    def _calculate_bug_score(self, bugs: List[Dict[str, Any]]) -> float:
        """Calculate weighted bug score"""
        total_score = 0
        
        for bug in bugs:
            severity = bug.get("severity", "warning")
            if severity == "critical":
                total_score += self.config.scoring.critical_bug_weight
            elif severity == "warning":
                total_score += self.config.scoring.warning_bug_weight
        
        # Normalize to 0-1 scale (assuming max reasonable bugs)
        # This is a heuristic - adjust based on your needs
        max_reasonable_bugs = 50
        normalized = min(1.0, total_score / max_reasonable_bugs)
        
        return normalized
    
    def _get_recommendation(self, score: float) -> str:
        """Get recommendation based on score"""
        if score >= 90:
            return "Ready for launch"
        elif score >= 75:
            return "Near ready - address critical bugs"
        elif score >= 60:
            return "Needs improvement - fix bugs and increase coverage"
        elif score >= 40:
            return "Not ready - significant issues to address"
        else:
            return "Critical issues - do not launch"
    
    def calculate_coverage(
        self,
        total_elements: int,
        exercised_elements: int,
    ) -> float:
        """Calculate coverage percentage"""
        if total_elements == 0:
            return 0.0
        return exercised_elements / total_elements
    
    def calculate_reliability(
        self,
        total_flows: int,
        successful_flows: int,
    ) -> float:
        """Calculate reliability percentage"""
        if total_flows == 0:
            return 0.0
        return successful_flows / total_flows
