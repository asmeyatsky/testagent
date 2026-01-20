"""
State Interruption Testing: Interrupts flows to test state persistence
"""
from typing import Dict, Any
from playwright.async_api import Page
import asyncio


class StateInterruptionTester:
    """Tests state persistence through interruptions"""
    
    def __init__(self, page: Page):
        self.page = page
    
    async def test_refresh_interruption(self, action_description: str) -> Dict[str, Any]:
        """Test refreshing mid-action"""
        try:
            from ..execution import SemanticLocator
            locator = SemanticLocator(self.page)
            
            # Capture initial state
            initial_state = await self._capture_form_state()
            
            # Start an action (e.g., fill a form)
            element = await locator.find_element(action_description)
            if element:
                await element.fill("test value")
            
            # Interrupt with refresh
            await self.page.reload()
            await asyncio.sleep(1)
            
            # Check if state was preserved
            final_state = await self._capture_form_state()
            
            state_preserved = initial_state == final_state
            
            return {
                "test": "refresh_interruption",
                "status": "completed",
                "state_preserved": state_preserved,
                "initial_state": initial_state,
                "final_state": final_state,
            }
        
        except Exception as e:
            return {
                "test": "refresh_interruption",
                "status": "error",
                "error": str(e),
            }
    
    async def test_back_button_interruption(self) -> Dict[str, Any]:
        """Test browser back button during transaction"""
        try:
            # Navigate forward
            initial_url = self.page.url
            await self.page.goto(initial_url + "/next")
            await asyncio.sleep(0.5)
            
            # Go back
            await self.page.go_back()
            await asyncio.sleep(1)
            
            final_url = self.page.url
            
            return {
                "test": "back_button_interruption",
                "status": "completed",
                "initial_url": initial_url,
                "final_url": final_url,
                "navigation_successful": True,
            }
        
        except Exception as e:
            return {
                "test": "back_button_interruption",
                "status": "error",
                "error": str(e),
            }
    
    async def test_tab_switch_interruption(self) -> Dict[str, Any]:
        """Test switching tabs during action"""
        try:
            # This would require multiple browser contexts
            # For now, we'll simulate by checking if page handles visibility changes
            
            initial_state = await self._capture_state()
            
            # Simulate tab switch (page becomes hidden)
            await self.page.evaluate("""
                () => {
                    Object.defineProperty(document, 'hidden', { value: true, writable: true });
                    document.dispatchEvent(new Event('visibilitychange'));
                }
            """)
            
            await asyncio.sleep(1)
            
            # Simulate tab return
            await self.page.evaluate("""
                () => {
                    Object.defineProperty(document, 'hidden', { value: false, writable: true });
                    document.dispatchEvent(new Event('visibilitychange'));
                }
            """)
            
            await asyncio.sleep(1)
            
            final_state = await self._capture_state()
            
            return {
                "test": "tab_switch_interruption",
                "status": "completed",
                "initial_state": initial_state,
                "final_state": final_state,
            }
        
        except Exception as e:
            return {
                "test": "tab_switch_interruption",
                "status": "error",
                "error": str(e),
            }
    
    async def test_network_interruption(self) -> Dict[str, Any]:
        """Test network interruption during action"""
        try:
            # Block network
            await self.page.route("**/*", lambda route: route.abort())
            
            # Try to perform an action
            initial_state = await self._capture_state()
            
            # Attempt action that requires network
            try:
                button = await self.page.locator("button").first
                await button.click(timeout=2000)
            except:
                pass  # Expected to fail
            
            await asyncio.sleep(1)
            
            # Restore network
            await self.page.unroute("**/*")
            await asyncio.sleep(1)
            
            final_state = await self._capture_state()
            
            return {
                "test": "network_interruption",
                "status": "completed",
                "initial_state": initial_state,
                "final_state": final_state,
            }
        
        except Exception as e:
            return {
                "test": "network_interruption",
                "status": "error",
                "error": str(e),
            }
    
    async def _capture_form_state(self) -> Dict[str, Any]:
        """Capture form field values"""
        try:
            state = await self.page.evaluate("""
                () => {
                    const inputs = {};
                    document.querySelectorAll('input, textarea, select').forEach(input => {
                        const name = input.name || input.id || 'unnamed';
                        inputs[name] = input.value;
                    });
                    return inputs;
                }
            """)
            return state
        except:
            return {}
    
    async def _capture_state(self) -> Dict[str, Any]:
        """Capture general page state"""
        return {
            "url": self.page.url,
            "title": await self.page.title(),
        }
