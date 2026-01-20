"""
Self-Healing Execution: Auto-corrects when locators fail
"""
from typing import Optional, Dict, Any, List
from playwright.async_api import Page, Locator, TimeoutError as PlaywrightTimeoutError
from .semantic_locator import SemanticLocator
import asyncio
import logging

logger = logging.getLogger(__name__)


class SelfHealingExecutor:
    """Executes actions with automatic self-healing"""
    
    def __init__(self, page: Page, semantic_locator: SemanticLocator):
        self.page = page
        self.semantic_locator = semantic_locator
        self.failed_actions: List[Dict[str, Any]] = []
        self.healed_actions: List[Dict[str, Any]] = []
    
    async def click(self, description: str, timeout: int = 5000) -> bool:
        """Click an element, with self-healing if it fails"""
        try:
            locator = await self.semantic_locator.find_element(description)
            if not locator:
                return await self._heal_and_retry("click", description, timeout)
            
            await locator.click(timeout=timeout)
            return True
        except PlaywrightTimeoutError:
            logger.warning(f"Timeout clicking: {description}")
            return await self._heal_and_retry("click", description, timeout)
        except Exception as e:
            logger.error(f"Error clicking: {description}, {e}")
            return await self._heal_and_retry("click", description, timeout)
    
    async def fill(self, description: str, value: str, timeout: int = 5000) -> bool:
        """Fill an input field, with self-healing if it fails"""
        try:
            locator = await self.semantic_locator.find_element(description)
            if not locator:
                return await self._heal_and_retry("fill", description, timeout, value=value)
            
            await locator.fill(value, timeout=timeout)
            return True
        except PlaywrightTimeoutError:
            logger.warning(f"Timeout filling: {description}")
            return await self._heal_and_retry("fill", description, timeout, value=value)
        except Exception as e:
            logger.error(f"Error filling: {description}, {e}")
            return await self._heal_and_retry("fill", description, timeout, value=value)
    
    async def select_option(self, description: str, value: str, timeout: int = 5000) -> bool:
        """Select an option, with self-healing if it fails"""
        try:
            locator = await self.semantic_locator.find_element(description)
            if not locator:
                return await self._heal_and_retry("select", description, timeout, value=value)
            
            await locator.select_option(value, timeout=timeout)
            return True
        except PlaywrightTimeoutError:
            logger.warning(f"Timeout selecting: {description}")
            return await self._heal_and_retry("select", description, timeout, value=value)
        except Exception as e:
            logger.error(f"Error selecting: {description}, {e}")
            return await self._heal_and_retry("select", description, timeout, value=value)
    
    async def _heal_and_retry(self, action_type: str, description: str, timeout: int, **kwargs) -> bool:
        """Attempt to heal a failed action"""
        logger.info(f"Attempting to heal {action_type} action: {description}")
        
        # Record the failure
        self.failed_actions.append({
            "action": action_type,
            "description": description,
            "kwargs": kwargs,
        })
        
        # Wait a bit for dynamic content
        await asyncio.sleep(1)
        
        # Re-scan the page
        await self._rescan_page()
        
        # Try alternative strategies
        locator = await self._try_alternative_strategies(description)
        
        if locator:
            try:
                if action_type == "click":
                    await locator.click(timeout=timeout)
                elif action_type == "fill":
                    await locator.fill(kwargs.get("value", ""), timeout=timeout)
                elif action_type == "select":
                    await locator.select_option(kwargs.get("value", ""), timeout=timeout)
                
                # Record successful healing
                self.healed_actions.append({
                    "action": action_type,
                    "original_description": description,
                    "healed": True,
                })
                
                logger.info(f"Successfully healed {action_type} action: {description}")
                return True
            except Exception as e:
                logger.error(f"Healing attempt failed: {e}")
        
        return False
    
    async def _rescan_page(self):
        """Re-scan the page to update element locations"""
        # Wait for any loading to complete
        try:
            await self.page.wait_for_load_state("networkidle", timeout=5000)
        except:
            pass
        
        # Clear the locator cache to force re-discovery
        self.semantic_locator.locator_cache.clear()
    
    async def _try_alternative_strategies(self, description: str) -> Optional[Locator]:
        """Try alternative strategies to find the element"""
        # Strategy 1: Try with more generic description
        generic_keywords = self._extract_keywords(description)
        if len(generic_keywords) > 1:
            generic_desc = " ".join(generic_keywords[:2])
            locator = await self.semantic_locator.find_element(generic_desc)
            if locator:
                return locator
        
        # Strategy 2: Try finding by partial text match
        all_buttons = await self.page.locator("button, [role='button']").all()
        for btn in all_buttons:
            text = await btn.text_content() or ""
            if any(kw.lower() in text.lower() for kw in generic_keywords):
                return btn
        
        # Strategy 3: Try finding by ARIA label
        for btn in all_buttons:
            aria_label = await btn.get_attribute("aria-label") or ""
            if any(kw.lower() in aria_label.lower() for kw in generic_keywords):
                return btn
        
        return None
    
    def _extract_keywords(self, description: str) -> List[str]:
        """Extract keywords from description"""
        import re
        stop_words = {"the", "a", "an", "button", "link", "input", "field"}
        words = re.findall(r'\b\w+\b', description.lower())
        return [w for w in words if w not in stop_words and len(w) > 2]
    
    def get_healing_stats(self) -> Dict[str, Any]:
        """Get statistics about healing attempts"""
        return {
            "total_failures": len(self.failed_actions),
            "successful_heals": len(self.healed_actions),
            "healing_rate": len(self.healed_actions) / len(self.failed_actions) if self.failed_actions else 0,
        }
