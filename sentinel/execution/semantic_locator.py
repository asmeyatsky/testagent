"""
Semantic Locators: Finding elements by meaning, not CSS classes
"""
from typing import Optional, Dict, List, Any
from playwright.async_api import Page, Locator
import re


class SemanticLocator:
    """Locates elements using semantic descriptions"""
    
    def __init__(self, page: Page):
        self.page = page
        self.locator_cache: Dict[str, str] = {}
    
    async def find_element(self, description: str) -> Optional[Locator]:
        """
        Find element by semantic description.
        
        Examples:
        - "The button containing text related to 'Payment' near the credit card input"
        - "Submit button in the login form"
        - "Cancel button close to the submit button"
        """
        # Check cache first
        if description in self.locator_cache:
            cached_selector = self.locator_cache[description]
            locator = self.page.locator(cached_selector)
            if await locator.count() > 0:
                return locator.first
        
        # Try different strategies
        locator = await self._find_by_text_similarity(description)
        if locator:
            return locator
        
        locator = await self._find_by_proximity(description)
        if locator:
            return locator
        
        locator = await self._find_by_role_and_label(description)
        if locator:
            return locator
        
        return None
    
    async def _find_by_text_similarity(self, description: str) -> Optional[Locator]:
        """Find element by matching text content"""
        # Extract keywords from description
        keywords = self._extract_keywords(description)
        
        # Try to find buttons/links with matching text
        all_elements = await self.page.locator("button, a, [role='button']").all()
        
        for element in all_elements:
            text = await element.text_content() or ""
            text_lower = text.lower()
            
            # Check if any keyword matches
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    # Cache the selector
                    selector = await self._generate_selector(element)
                    self.locator_cache[description] = selector
                    return element
        
        return None
    
    async def _find_by_proximity(self, description: str) -> Optional[Locator]:
        """Find element by proximity to another element"""
        # Parse "near X" or "close to Y" patterns
        proximity_pattern = r"(?:near|close to|next to|beside)\s+(?:the\s+)?([^,]+)"
        match = re.search(proximity_pattern, description, re.IGNORECASE)
        
        if match:
            reference_description = match.group(1).strip()
            reference_element = await self._find_by_text_similarity(reference_description)
            
            if reference_element:
                ref_box = await reference_element.bounding_box()
                if ref_box:
                    # Find elements near the reference
                    all_elements = await self.page.locator("button, a, [role='button'], input").all()
                    
                    best_match = None
                    min_distance = float('inf')
                    
                    for element in all_elements:
                        if element == reference_element:
                            continue
                        
                        box = await element.bounding_box()
                        if box:
                            distance = self._calculate_distance(
                                ref_box['x'] + ref_box['width']/2,
                                ref_box['y'] + ref_box['height']/2,
                                box['x'] + box['width']/2,
                                box['y'] + box['height']/2
                            )
                            
                            if distance < min_distance and distance < 200:  # Within 200px
                                min_distance = distance
                                best_match = element
                    
                    if best_match:
                        selector = await self._generate_selector(best_match)
                        self.locator_cache[description] = selector
                        return best_match
        
        return None
    
    async def _find_by_role_and_label(self, description: str) -> Optional[Locator]:
        """Find element by ARIA role and label"""
        # Extract element type and label
        element_type = None
        if "button" in description.lower():
            element_type = "button"
        elif "input" in description.lower() or "field" in description.lower():
            element_type = "input"
        elif "link" in description.lower():
            element_type = "link"
        
        if element_type:
            keywords = self._extract_keywords(description)
            
            if element_type == "button":
                elements = await self.page.locator("button, [role='button']").all()
            elif element_type == "input":
                elements = await self.page.locator("input, textarea, select").all()
            elif element_type == "link":
                elements = await self.page.locator("a[href]").all()
            else:
                return None
            
            for element in elements:
                # Check text content
                text = await element.text_content() or ""
                aria_label = await element.get_attribute("aria-label") or ""
                
                for keyword in keywords:
                    if keyword.lower() in text.lower() or keyword.lower() in aria_label.lower():
                        selector = await self._generate_selector(element)
                        self.locator_cache[description] = selector
                        return element
        
        return None
    
    def _extract_keywords(self, description: str) -> List[str]:
        """Extract meaningful keywords from description"""
        # Remove common words
        stop_words = {"the", "a", "an", "button", "link", "input", "field", "element", 
                     "containing", "related", "to", "near", "close", "next", "beside"}
        
        words = re.findall(r'\b\w+\b', description.lower())
        keywords = [w for w in words if w not in stop_words and len(w) > 2]
        
        return keywords
    
    def _calculate_distance(self, x1: float, y1: float, x2: float, y2: float) -> float:
        """Calculate Euclidean distance"""
        return ((x2 - x1)**2 + (y2 - y1)**2)**0.5
    
    async def _generate_selector(self, locator: Locator) -> str:
        """Generate a stable selector"""
        try:
            test_id = await locator.get_attribute("data-testid")
            if test_id:
                return f"[data-testid='{test_id}']"
            
            element_id = await locator.get_attribute("id")
            if element_id:
                return f"#{element_id}"
            
            text = await locator.text_content()
            tag = await locator.evaluate("el => el.tagName.toLowerCase()")
            if text:
                return f"{tag}:has-text('{text[:30]}')"
            
            return await locator.evaluate("el => {
                let path = [];
                while (el && el.nodeType === Node.ELEMENT_NODE) {
                    let selector = el.tagName.toLowerCase();
                    if (el.id) {
                        selector += '#' + el.id;
                        path.unshift(selector);
                        break;
                    }
                    path.unshift(selector);
                    el = el.parentElement;
                }
                return path.join(' > ');
            }")
        except:
            return "unknown"
