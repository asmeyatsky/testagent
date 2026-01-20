"""
LLM Orchestrator: Translates goals into actions
"""
from typing import Dict, List, Optional, Any
import json
import logging
from ..config import SentinelConfig

logger = logging.getLogger(__name__)


class LLMOrchestrator:
    """Orchestrates LLM calls for decision making"""
    
    def __init__(self, config: SentinelConfig):
        self.config = config
        self._initialize_llm_client()
    
    def _initialize_llm_client(self):
        """Initialize LLM client based on config"""
        if self.config.llm.provider == "openai":
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=self.config.llm.api_key)
                self.model = self.config.llm.model
            except ImportError:
                logger.warning("OpenAI not available, using mock")
                self.client = None
        elif self.config.llm.provider == "anthropic":
            try:
                from anthropic import Anthropic
                self.client = Anthropic(api_key=self.config.llm.api_key)
                self.model = self.config.llm.model
            except ImportError:
                logger.warning("Anthropic not available, using mock")
                self.client = None
        else:
            self.client = None
    
    async def decide_action(
        self,
        goal: str,
        observation: Dict[str, Any],
        orientation: Dict[str, Any],
        history: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Use LLM to decide next action"""
        
        if not self.client:
            # Fallback to rule-based decision
            return self._rule_based_decision(goal, observation, orientation)
        
        # Prepare prompt
        prompt = self._build_decision_prompt(goal, observation, orientation, history)
        
        try:
            if self.config.llm.provider == "openai":
                response = await self._call_openai(prompt)
            elif self.config.llm.provider == "anthropic":
                response = await self._call_anthropic(prompt)
            else:
                response = self._rule_based_decision(goal, observation, orientation)
            
            # Parse response
            decision = self._parse_decision(response)
            return decision
        
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            return self._rule_based_decision(goal, observation, orientation)
    
    def _build_decision_prompt(
        self,
        goal: str,
        observation: Dict,
        orientation: Dict,
        history: List[Dict],
    ) -> str:
        """Build prompt for LLM decision"""
        semantic = observation.get("semantic", {})
        page_type = semantic.get("page_type", "unknown")
        key_actions = semantic.get("key_actions", [])
        
        prompt = f"""You are a test automation agent executing the goal: "{goal}"

Current Page:
- Type: {page_type}
- URL: {observation.get('url', 'unknown')}
- Title: {observation.get('title', 'unknown')}

Available Actions:
{self._format_actions(key_actions)}

Recent History:
{self._format_history(history[-3:])}

Based on the goal and current state, decide the next action. Respond with JSON:
{{
    "action": "click|fill|navigate|wait|scroll",
    "params": {{
        "description": "semantic description of element",
        "value": "value if filling input",
        "url": "url if navigating",
        "timeout": 5000,
        "duration": 1000,
        "amount": 500
    }},
    "reasoning": "brief explanation"
}}

Choose the most logical next step to achieve the goal."""
        
        return prompt
    
    def _format_actions(self, actions: List[Dict]) -> str:
        """Format available actions for prompt"""
        if not actions:
            return "No actions available"
        
        formatted = []
        for i, action in enumerate(actions[:10], 1):  # Limit to 10
            formatted.append(f"{i}. {action.get('type', 'unknown')}: {action.get('label', 'N/A')}")
        
        return "\n".join(formatted)
    
    def _format_history(self, history: List[Dict]) -> str:
        """Format history for prompt"""
        if not history:
            return "No previous actions"
        
        formatted = []
        for step in history:
            decision = step.get("decision", {})
            action = decision.get("action", "unknown")
            formatted.append(f"- {action}")
        
        return "\n".join(formatted)
    
    async def _call_openai(self, prompt: str) -> str:
        """Call OpenAI API"""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a test automation agent. Always respond with valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=self.config.llm.temperature,
            max_tokens=self.config.llm.max_tokens,
        )
        return response.choices[0].message.content
    
    async def _call_anthropic(self, prompt: str) -> str:
        """Call Anthropic API"""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.config.llm.max_tokens,
            messages=[
                {"role": "user", "content": prompt}
            ],
        )
        return response.content[0].text
    
    def _parse_decision(self, response: str) -> Dict[str, Any]:
        """Parse LLM response into decision"""
        try:
            # Extract JSON from response
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                decision = json.loads(json_str)
                return decision
        except Exception as e:
            logger.error(f"Failed to parse decision: {e}")
        
        # Fallback
        return {"action": "wait", "params": {"duration": 1000}}
    
    def _rule_based_decision(
        self,
        goal: str,
        observation: Dict,
        orientation: Dict,
    ) -> Dict[str, Any]:
        """Fallback rule-based decision making"""
        semantic = observation.get("semantic", {})
        key_actions = semantic.get("key_actions", [])
        page_type = semantic.get("page_type", "unknown")
        
        goal_lower = goal.lower()
        
        # Simple heuristics
        if "login" in goal_lower and page_type == "login_page":
            # Find login button
            for action in key_actions:
                if "login" in action.get("label", "").lower() or "sign in" in action.get("label", "").lower():
                    return {
                        "action": "click",
                        "params": {"description": action.get("label", "")},
                    }
        
        if "purchase" in goal_lower or "checkout" in goal_lower:
            # Find purchase/checkout button
            for action in key_actions:
                label = action.get("label", "").lower()
                if any(word in label for word in ["buy", "purchase", "checkout", "add to cart"]):
                    return {
                        "action": "click",
                        "params": {"description": action.get("label", "")},
                    }
        
        # Default: click first available button
        if key_actions:
            first_action = key_actions[0]
            return {
                "action": "click",
                "params": {"description": first_action.get("label", "")},
            }
        
        return {"action": "wait", "params": {"duration": 1000}}
