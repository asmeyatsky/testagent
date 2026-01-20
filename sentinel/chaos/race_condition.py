"""
Race Condition Testing: Rapid interactions to find race conditions
"""
from typing import Dict, List, Any
from playwright.async_api import Page
import asyncio


class RaceConditionTester:
    """Tests for race conditions through rapid interactions"""
    
    def __init__(self, page: Page):
        self.page = page
    
    async def test_double_click(self, element_description: str) -> Dict[str, Any]:
        """Test double-clicking a button rapidly"""
        try:
            # Find the element
            from ..execution import SemanticLocator
            locator = SemanticLocator(self.page)
            element = await locator.find_element(element_description)
            
            if not element:
                return {
                    "test": "double_click",
                    "status": "skipped",
                    "reason": "Element not found",
                }
            
            # Get initial state
            initial_state = await self._capture_state()
            
            # Rapid double click
            await element.click()
            await asyncio.sleep(0.1)  # Very short delay
            await element.click()
            
            # Wait for any async operations
            await asyncio.sleep(1)
            
            # Check final state
            final_state = await self._capture_state()
            
            # Analyze results
            duplicate_created = final_state.get("item_count", 0) > initial_state.get("item_count", 0) + 1
            error_occurred = final_state.get("error_count", 0) > initial_state.get("error_count", 0)
            
            return {
                "test": "double_click",
                "status": "completed",
                "element": element_description,
                "duplicate_detected": duplicate_created,
                "error_occurred": error_occurred,
                "initial_state": initial_state,
                "final_state": final_state,
            }
        
        except Exception as e:
            return {
                "test": "double_click",
                "status": "error",
                "error": str(e),
            }
    
    async def test_rapid_form_submission(self, form_description: str) -> Dict[str, Any]:
        """Test rapid form submissions"""
        try:
            from ..execution import SemanticLocator
            locator = SemanticLocator(self.page)
            
            # Find form and submit button
            form = await locator.find_element(form_description)
            submit_button = await locator.find_element("submit button in form")
            
            if not form or not submit_button:
                return {
                    "test": "rapid_form_submission",
                    "status": "skipped",
                    "reason": "Form or submit button not found",
                }
            
            initial_state = await self._capture_state()
            
            # Rapid submissions
            for _ in range(3):
                await submit_button.click()
                await asyncio.sleep(0.1)
            
            await asyncio.sleep(1)
            
            final_state = await self._capture_state()
            
            duplicate_submissions = final_state.get("submission_count", 0) > initial_state.get("submission_count", 0) + 1
            
            return {
                "test": "rapid_form_submission",
                "status": "completed",
                "duplicate_detected": duplicate_submissions,
                "initial_state": initial_state,
                "final_state": final_state,
            }
        
        except Exception as e:
            return {
                "test": "rapid_form_submission",
                "status": "error",
                "error": str(e),
            }
    
    async def test_concurrent_actions(self, actions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Test multiple actions happening concurrently"""
        try:
            from ..execution import SemanticLocator
            locator = SemanticLocator(self.page)
            
            initial_state = await self._capture_state()
            
            # Execute actions concurrently
            tasks = []
            for action in actions:
                element = await locator.find_element(action.get("description", ""))
                if element:
                    if action.get("type") == "click":
                        tasks.append(element.click())
                    elif action.get("type") == "fill":
                        tasks.append(element.fill(action.get("value", "")))
            
            await asyncio.gather(*tasks)
            await asyncio.sleep(1)
            
            final_state = await self._capture_state()
            
            return {
                "test": "concurrent_actions",
                "status": "completed",
                "actions_count": len(actions),
                "initial_state": initial_state,
                "final_state": final_state,
            }
        
        except Exception as e:
            return {
                "test": "concurrent_actions",
                "status": "error",
                "error": str(e),
            }
    
    async def _capture_state(self) -> Dict[str, Any]:
        """Capture current page state"""
        try:
            # Count various elements
            item_count = await self.page.locator("[data-item], .item, .list-item").count()
            error_count = await self.page.locator("[role='alert'], .error, .alert").count()
            loading_count = await self.page.locator(".loading, .spinner, [role='progressbar']").count()
            
            # Check for duplicate IDs (potential issue)
            duplicate_ids = await self.page.evaluate("""
                () => {
                    const ids = [];
                    const duplicates = [];
                    document.querySelectorAll('[id]').forEach(el => {
                        const id = el.id;
                        if (ids.includes(id)) {
                            duplicates.push(id);
                        }
                        ids.push(id);
                    });
                    return duplicates;
                }
            """)
            
            return {
                "item_count": item_count,
                "error_count": error_count,
                "loading_count": loading_count,
                "duplicate_ids": duplicate_ids,
                "url": self.page.url,
            }
        except:
            return {
                "item_count": 0,
                "error_count": 0,
                "loading_count": 0,
                "duplicate_ids": [],
                "url": self.page.url,
            }
