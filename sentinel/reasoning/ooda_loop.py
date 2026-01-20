"""
OODA Loop: Observe, Orient, Decide, Act
"""
from typing import Dict, List, Optional, Any
from playwright.async_api import Page
from ..perception import StructuralAnalyzer, VisualAnalyzer, SemanticMapper
from ..execution import SelfHealingExecutor
from .llm_orchestrator import LLMOrchestrator
import logging
import json

logger = logging.getLogger(__name__)


class OODALoop:
    """Implements the OODA reasoning loop"""
    
    def __init__(self, page: Page, executor: SelfHealingExecutor, llm_orchestrator: LLMOrchestrator):
        self.page = page
        self.executor = executor
        self.llm_orchestrator = llm_orchestrator
        self.session_history: List[Dict[str, Any]] = []
        self.app_map: Dict[str, Any] = {}
        self.current_goal: Optional[str] = None
    
    async def execute_goal(self, goal: str) -> Dict[str, Any]:
        """Execute a high-level goal using OODA loop"""
        self.current_goal = goal
        logger.info(f"Starting OODA loop for goal: {goal}")
        
        max_iterations = 50
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            logger.info(f"OODA Loop iteration {iteration}")
            
            # OBSERVE
            observation = await self._observe()
            
            # ORIENT
            orientation = await self._orient(observation)
            
            # DECIDE
            decision = await self._decide(observation, orientation, goal)
            
            if decision.get("action") == "complete":
                logger.info("Goal completed successfully")
                return {
                    "status": "success",
                    "goal": goal,
                    "iterations": iteration,
                    "history": self.session_history,
                }
            
            if decision.get("action") == "failed":
                logger.warning("Goal failed")
                return {
                    "status": "failed",
                    "goal": goal,
                    "iterations": iteration,
                    "history": self.session_history,
                    "error": decision.get("reason"),
                }
            
            # ACT
            action_result = await self._act(decision)
            
            # VALIDATE
            validation = await self._validate(action_result, decision)
            
            # Record in history
            self.session_history.append({
                "iteration": iteration,
                "observation": observation,
                "orientation": orientation,
                "decision": decision,
                "action_result": action_result,
                "validation": validation,
            })
            
            # Check for loops
            if self._detect_loop():
                logger.warning("Infinite loop detected")
                return {
                    "status": "failed",
                    "goal": goal,
                    "iterations": iteration,
                    "history": self.session_history,
                    "error": "Infinite loop detected",
                }
        
        return {
            "status": "timeout",
            "goal": goal,
            "iterations": iteration,
            "history": self.session_history,
        }
    
    async def _observe(self) -> Dict[str, Any]:
        """OBSERVE: Capture current state"""
        logger.debug("Observing current state...")
        
        url = self.page.url
        title = await self.page.title()
        screenshot = await self.page.screenshot()
        
        # Run perception engines
        structural = StructuralAnalyzer(self.page)
        visual = VisualAnalyzer(self.page)
        semantic = SemanticMapper(self.page)
        
        structural_data = await structural.analyze()
        visual_data = await visual.analyze()
        semantic_data = await semantic.analyze()
        
        observation = {
            "url": url,
            "title": title,
            "screenshot": screenshot,
            "structural": structural_data,
            "visual": visual_data,
            "semantic": semantic_data,
            "timestamp": self._get_timestamp(),
        }
        
        return observation
    
    async def _orient(self, observation: Dict[str, Any]) -> Dict[str, Any]:
        """ORIENT: Compare to app map and understand context"""
        logger.debug("Orienting to current context...")
        
        url = observation["url"]
        page_type = observation["semantic"]["page_type"]
        
        # Check if we've seen this page before
        is_new_page = url not in self.app_map
        
        if is_new_page:
            # Add to app map
            self.app_map[url] = {
                "page_type": page_type,
                "first_seen": observation["timestamp"],
                "visit_count": 1,
            }
        else:
            self.app_map[url]["visit_count"] += 1
        
        # Check if we're stuck (visiting same page too many times)
        visit_count = self.app_map[url]["visit_count"]
        is_stuck = visit_count > 5
        
        orientation = {
            "is_new_page": is_new_page,
            "page_type": page_type,
            "visit_count": visit_count,
            "is_stuck": is_stuck,
            "app_map_size": len(self.app_map),
            "current_url": url,
        }
        
        return orientation
    
    async def _decide(self, observation: Dict, orientation: Dict, goal: str) -> Dict[str, Any]:
        """DECIDE: Determine next action using LLM"""
        logger.debug("Deciding next action...")
        
        # Check if goal is complete
        if self._is_goal_complete(observation, goal):
            return {"action": "complete"}
        
        # Check if stuck
        if orientation.get("is_stuck"):
            return {
                "action": "failed",
                "reason": "Stuck in loop visiting same page",
            }
        
        # Use LLM to decide next action
        decision = await self.llm_orchestrator.decide_action(
            goal=goal,
            observation=observation,
            orientation=orientation,
            history=self.session_history[-5:],  # Last 5 steps
        )
        
        return decision
    
    async def _act(self, decision: Dict[str, Any]) -> Dict[str, Any]:
        """ACT: Execute the decided action"""
        logger.debug(f"Acting: {decision.get('action')}")
        
        action_type = decision.get("action")
        action_params = decision.get("params", {})
        
        try:
            if action_type == "click":
                success = await self.executor.click(
                    description=action_params.get("description", ""),
                    timeout=action_params.get("timeout", 5000),
                )
                return {"success": success, "action": "click"}
            
            elif action_type == "fill":
                success = await self.executor.fill(
                    description=action_params.get("description", ""),
                    value=action_params.get("value", ""),
                    timeout=action_params.get("timeout", 5000),
                )
                return {"success": success, "action": "fill"}
            
            elif action_type == "navigate":
                await self.page.goto(action_params.get("url", ""))
                return {"success": True, "action": "navigate"}
            
            elif action_type == "wait":
                await self.page.wait_for_timeout(action_params.get("duration", 1000))
                return {"success": True, "action": "wait"}
            
            elif action_type == "scroll":
                await self.page.evaluate(f"window.scrollBy(0, {action_params.get('amount', 500)})")
                return {"success": True, "action": "scroll"}
            
            else:
                return {"success": False, "action": action_type, "error": "Unknown action"}
        
        except Exception as e:
            logger.error(f"Action failed: {e}")
            return {"success": False, "action": action_type, "error": str(e)}
    
    async def _validate(self, action_result: Dict, decision: Dict) -> Dict[str, Any]:
        """VALIDATE: Check if action had expected effect"""
        logger.debug("Validating action result...")
        
        if not action_result.get("success"):
            return {
                "valid": False,
                "reason": "Action failed",
            }
        
        # Wait a bit for page to respond
        await self.page.wait_for_timeout(500)
        
        # Check for URL change
        new_url = self.page.url
        url_changed = new_url != decision.get("previous_url", "")
        
        # Check for loading indicators
        loading_indicators = await self.page.locator("[role='progressbar'], .loading, .spinner").count()
        is_loading = loading_indicators > 0
        
        # Check for error messages
        error_messages = await self.page.locator("[role='alert'], .error, .alert-danger").count()
        has_error = error_messages > 0
        
        validation = {
            "valid": action_result.get("success", False),
            "url_changed": url_changed,
            "is_loading": is_loading,
            "has_error": has_error,
        }
        
        return validation
    
    def _is_goal_complete(self, observation: Dict, goal: str) -> bool:
        """Check if goal has been achieved"""
        # Simple heuristics - can be enhanced with LLM
        goal_lower = goal.lower()
        
        if "login" in goal_lower:
            # Check if we're on a dashboard or authenticated page
            url = observation["url"]
            if any(word in url.lower() for word in ["dashboard", "home", "profile"]):
                return True
        
        if "purchase" in goal_lower or "checkout" in goal_lower:
            # Check if we see confirmation
            semantic = observation.get("semantic", {})
            if semantic.get("page_type") == "confirmation_page":
                return True
        
        return False
    
    def _detect_loop(self) -> bool:
        """Detect if we're in an infinite loop"""
        if len(self.session_history) < 3:
            return False
        
        # Check if last 3 URLs are the same
        last_3_urls = [
            step["observation"]["url"]
            for step in self.session_history[-3:]
        ]
        
        return len(set(last_3_urls)) == 1
    
    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()
