"""
Semantic Mapping: Identifying page purpose and context
"""
from typing import Dict, List, Optional, Any
from playwright.async_api import Page
import re


class SemanticMapper:
    """Maps pages to semantic types and purposes"""
    
    PAGE_TYPES = [
        "landing_page",
        "login_page",
        "dashboard",
        "data_grid",
        "form_page",
        "settings_modal",
        "checkout_page",
        "product_page",
        "search_results",
        "profile_page",
        "error_page",
        "confirmation_page",
    ]
    
    def __init__(self, page: Page):
        self.page = page
    
    async def analyze(self) -> Dict[str, Any]:
        """Perform semantic analysis"""
        return {
            "page_type": await self._identify_page_type(),
            "page_purpose": await self._identify_purpose(),
            "key_actions": await self._identify_key_actions(),
            "user_flows": await self._identify_user_flows(),
            "content_semantics": await self._analyze_content_semantics(),
        }
    
    async def _identify_page_type(self) -> str:
        """Identify the type of page"""
        url = self.page.url
        title = await self.page.title()
        content = await self.page.content()
        
        # URL-based detection
        url_lower = url.lower()
        if any(word in url_lower for word in ["login", "signin", "auth"]):
            return "login_page"
        if any(word in url_lower for word in ["checkout", "cart", "payment"]):
            return "checkout_page"
        if any(word in url_lower for word in ["dashboard", "home"]):
            return "dashboard"
        if any(word in url_lower for word in ["settings", "preferences"]):
            return "settings_modal"
        if any(word in url_lower for word in ["search", "results"]):
            return "search_results"
        if any(word in url_lower for word in ["product", "item"]):
            return "product_page"
        if any(word in url_lower for word in ["profile", "account"]):
            return "profile_page"
        
        # Content-based detection
        content_lower = content.lower()
        
        # Check for forms
        form_count = len(await self.page.locator("form").all())
        if form_count > 0:
            # Check if it's a login form
            has_email = "email" in content_lower or "username" in content_lower
            has_password = "password" in content_lower
            if has_email and has_password:
                return "login_page"
            return "form_page"
        
        # Check for data tables
        table_count = len(await self.page.locator("table").all())
        if table_count > 0:
            return "data_grid"
        
        # Check for modals
        modal_count = len(await self.page.locator("[role='dialog'], .modal").all())
        if modal_count > 0:
            return "settings_modal"
        
        # Default to landing page
        return "landing_page"
    
    async def _identify_purpose(self) -> str:
        """Identify the purpose of the page"""
        page_type = await self._identify_page_type()
        
        purpose_map = {
            "login_page": "Authenticate user",
            "checkout_page": "Complete purchase transaction",
            "dashboard": "Display user overview and navigation",
            "data_grid": "Display and manage tabular data",
            "form_page": "Collect user input",
            "settings_modal": "Configure application settings",
            "product_page": "Display product information",
            "search_results": "Show search query results",
            "profile_page": "Display and edit user profile",
            "error_page": "Display error information",
            "confirmation_page": "Confirm completed action",
            "landing_page": "Introduce product/service",
        }
        
        return purpose_map.get(page_type, "Unknown purpose")
    
    async def _identify_key_actions(self) -> List[Dict[str, Any]]:
        """Identify key actions available on the page"""
        actions = []
        
        # Analyze buttons
        buttons = await self.page.locator("button, [role='button'], input[type='submit']").all()
        for btn in buttons:
            text = await btn.text_content() or ""
            if text.strip():
                actions.append({
                    "type": "button_click",
                    "label": text.strip(),
                    "element": "button",
                    "semantic_intent": self._infer_intent(text),
                })
        
        # Analyze links
        links = await self.page.locator("a[href]").all()
        for link in links:
            text = await link.text_content() or ""
            href = await link.get_attribute("href") or ""
            if text.strip():
                actions.append({
                    "type": "link_click",
                    "label": text.strip(),
                    "href": href,
                    "element": "link",
                    "semantic_intent": self._infer_intent(text),
                })
        
        # Analyze form submissions
        forms = await self.page.locator("form").all()
        for form in forms:
            submit_btn = await form.locator("button[type='submit'], input[type='submit']").first
            if await submit_btn.count() > 0:
                text = await submit_btn.text_content() or ""
                actions.append({
                    "type": "form_submit",
                    "label": text.strip() or "Submit",
                    "element": "form",
                    "semantic_intent": "submit_data",
                })
        
        return actions
    
    def _infer_intent(self, text: str) -> str:
        """Infer semantic intent from button/link text"""
        text_lower = text.lower()
        
        intent_patterns = {
            "navigate": ["go to", "view", "see", "show", "open"],
            "purchase": ["buy", "purchase", "checkout", "add to cart", "order"],
            "submit": ["submit", "save", "confirm", "apply"],
            "cancel": ["cancel", "close", "dismiss", "back"],
            "delete": ["delete", "remove", "clear"],
            "edit": ["edit", "modify", "change", "update"],
            "search": ["search", "find", "lookup"],
            "login": ["login", "sign in", "authenticate"],
            "logout": ["logout", "sign out"],
        }
        
        for intent, patterns in intent_patterns.items():
            if any(pattern in text_lower for pattern in patterns):
                return intent
        
        return "unknown"
    
    async def _identify_user_flows(self) -> List[Dict[str, Any]]:
        """Identify potential user flows from this page"""
        flows = []
        page_type = await self._identify_page_type()
        
        if page_type == "login_page":
            flows.append({
                "name": "Login Flow",
                "steps": ["Enter credentials", "Click login", "Navigate to dashboard"],
                "expected_outcome": "Successful authentication"
            })
        elif page_type == "checkout_page":
            flows.append({
                "name": "Checkout Flow",
                "steps": ["Review cart", "Enter payment info", "Complete purchase"],
                "expected_outcome": "Order confirmation"
            })
        elif page_type == "product_page":
            flows.append({
                "name": "Purchase Flow",
                "steps": ["View product", "Add to cart", "Go to checkout"],
                "expected_outcome": "Item added to cart"
            })
        
        return flows
    
    async def _analyze_content_semantics(self) -> Dict[str, Any]:
        """Analyze semantic content structure"""
        headings = await self.page.locator("h1, h2, h3, h4, h5, h6").all()
        heading_texts = []
        for h in headings:
            text = await h.text_content()
            if text:
                heading_texts.append(text.strip())
        
        return {
            "headings": heading_texts,
            "heading_count": len(heading_texts),
            "has_navigation": len(await self.page.locator("nav, [role='navigation']").all()) > 0,
            "has_footer": len(await self.page.locator("footer, [role='contentinfo']").all()) > 0,
            "has_search": len(await self.page.locator("input[type='search'], [role='search']").all()) > 0,
        }
