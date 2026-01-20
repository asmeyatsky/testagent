"""
Structural Analysis: Parsing HTML/Accessibility Tree
"""
from typing import Dict, List, Optional, Any
from playwright.async_api import Page, Locator
from bs4 import BeautifulSoup
import json


class StructuralAnalyzer:
    """Analyzes DOM structure and accessibility tree"""
    
    def __init__(self, page: Page):
        self.page = page
    
    async def analyze(self) -> Dict[str, Any]:
        """Perform comprehensive structural analysis"""
        return {
            "dom_tree": await self._extract_dom_tree(),
            "accessibility_tree": await self._extract_accessibility_tree(),
            "interactive_elements": await self._find_interactive_elements(),
            "forms": await self._analyze_forms(),
            "links": await self._analyze_links(),
            "buttons": await self._analyze_buttons(),
        }
    
    async def _extract_dom_tree(self) -> Dict[str, Any]:
        """Extract structured DOM tree"""
        dom_snapshot = await self.page.evaluate("""
            () => {
                function serializeNode(node) {
                    if (node.nodeType === Node.TEXT_NODE) {
                        return { type: 'text', content: node.textContent.trim() };
                    }
                    if (node.nodeType !== Node.ELEMENT_NODE) return null;
                    
                    const element = {
                        type: 'element',
                        tag: node.tagName.toLowerCase(),
                        attributes: {},
                        children: [],
                        text: node.textContent?.trim() || '',
                        boundingBox: null
                    };
                    
                    // Get attributes
                    for (let attr of node.attributes) {
                        element.attributes[attr.name] = attr.value;
                    }
                    
                    // Get bounding box
                    const rect = node.getBoundingClientRect();
                    if (rect.width > 0 && rect.height > 0) {
                        element.boundingBox = {
                            x: rect.x,
                            y: rect.y,
                            width: rect.width,
                            height: rect.height
                        };
                    }
                    
                    // Recursively process children
                    for (let child of node.childNodes) {
                        const serialized = serializeNode(child);
                        if (serialized) element.children.push(serialized);
                    }
                    
                    return element;
                }
                return serializeNode(document.body);
            }
        """)
        return dom_snapshot
    
    async def _extract_accessibility_tree(self) -> List[Dict[str, Any]]:
        """Extract accessibility tree with ARIA labels and roles"""
        accessibility_snapshot = await self.page.accessibility.snapshot()
        return self._flatten_accessibility_tree(accessibility_snapshot)
    
    def _flatten_accessibility_tree(self, node: Dict, result: List[Dict] = None) -> List[Dict]:
        """Flatten accessibility tree into list"""
        if result is None:
            result = []
        
        if node:
            result.append({
                "role": node.get("role"),
                "name": node.get("name"),
                "value": node.get("value"),
                "description": node.get("description"),
                "keyshortcuts": node.get("keyshortcuts"),
                "roledescription": node.get("roledescription"),
                "valuetext": node.get("valuetext"),
                "disabled": node.get("disabled"),
                "expanded": node.get("expanded"),
                "focused": node.get("focused"),
                "modal": node.get("modal"),
                "multiline": node.get("multiline"),
                "multiselectable": node.get("multiselectable"),
                "readonly": node.get("readonly"),
                "required": node.get("required"),
                "selected": node.get("selected"),
            })
            
            for child in node.get("children", []):
                self._flatten_accessibility_tree(child, result)
        
        return result
    
    async def _find_interactive_elements(self) -> List[Dict[str, Any]]:
        """Find all interactive elements (buttons, inputs, links, etc.)"""
        interactive = []
        
        # Buttons
        buttons = await self.page.locator("button, [role='button']").all()
        for btn in buttons:
            interactive.append({
                "type": "button",
                "text": await btn.text_content() or "",
                "aria_label": await btn.get_attribute("aria-label") or "",
                "selector": await self._generate_selector(btn),
                "bounding_box": await btn.bounding_box(),
            })
        
        # Inputs
        inputs = await self.page.locator("input, textarea, select").all()
        for inp in inputs:
            interactive.append({
                "type": "input",
                "input_type": await inp.get_attribute("type") or "text",
                "name": await inp.get_attribute("name") or "",
                "placeholder": await inp.get_attribute("placeholder") or "",
                "label": await self._find_label(inp),
                "selector": await self._generate_selector(inp),
                "bounding_box": await inp.bounding_box(),
            })
        
        # Links
        links = await self.page.locator("a[href]").all()
        for link in links:
            interactive.append({
                "type": "link",
                "text": await link.text_content() or "",
                "href": await link.get_attribute("href") or "",
                "selector": await self._generate_selector(link),
                "bounding_box": await link.bounding_box(),
            })
        
        return interactive
    
    async def _generate_selector(self, locator: Locator) -> str:
        """Generate a stable selector for an element"""
        try:
            # Try to use data-testid or id first
            test_id = await locator.get_attribute("data-testid")
            if test_id:
                return f"[data-testid='{test_id}']"
            
            element_id = await locator.get_attribute("id")
            if element_id:
                return f"#{element_id}"
            
            # Fallback to text-based selector
            text = await locator.text_content()
            tag = await locator.evaluate("el => el.tagName.toLowerCase()")
            if text:
                return f"{tag}:has-text('{text[:50]}')"
            
            return await locator.evaluate("el => {
                let path = [];
                while (el && el.nodeType === Node.ELEMENT_NODE) {
                    let selector = el.tagName.toLowerCase();
                    if (el.id) {
                        selector += '#' + el.id;
                        path.unshift(selector);
                        break;
                    }
                    if (el.className) {
                        selector += '.' + el.className.split(' ').join('.');
                    }
                    path.unshift(selector);
                    el = el.parentElement;
                }
                return path.join(' > ');
            }")
        except:
            return "unknown"
    
    async def _find_label(self, input_element: Locator) -> str:
        """Find associated label for an input"""
        try:
            # Try aria-label first
            aria_label = await input_element.get_attribute("aria-label")
            if aria_label:
                return aria_label
            
            # Try associated label element
            input_id = await input_element.get_attribute("id")
            if input_id:
                label = await self.page.locator(f"label[for='{input_id}']").first
                if await label.count() > 0:
                    return await label.text_content() or ""
            
            # Try parent label
            parent_label = await input_element.locator("xpath=ancestor::label").first
            if await parent_label.count() > 0:
                return await parent_label.text_content() or ""
            
            return ""
        except:
            return ""
    
    async def _analyze_forms(self) -> List[Dict[str, Any]]:
        """Analyze all forms on the page"""
        forms = []
        form_elements = await self.page.locator("form").all()
        
        for form in form_elements:
            form_data = {
                "action": await form.get_attribute("action") or "",
                "method": await form.get_attribute("method") or "get",
                "fields": [],
            }
            
            fields = await form.locator("input, textarea, select").all()
            for field in fields:
                form_data["fields"].append({
                    "type": await field.get_attribute("type") or "text",
                    "name": await field.get_attribute("name") or "",
                    "required": await field.get_attribute("required") is not None,
                    "label": await self._find_label(field),
                })
            
            forms.append(form_data)
        
        return forms
    
    async def _analyze_links(self) -> List[Dict[str, Any]]:
        """Analyze all links"""
        links = []
        link_elements = await self.page.locator("a[href]").all()
        
        for link in link_elements:
            links.append({
                "text": await link.text_content() or "",
                "href": await link.get_attribute("href") or "",
                "target": await link.get_attribute("target") or "_self",
            })
        
        return links
    
    async def _analyze_buttons(self) -> List[Dict[str, Any]]:
        """Analyze all buttons"""
        buttons = []
        button_elements = await self.page.locator("button, [role='button'], input[type='button'], input[type='submit']").all()
        
        for btn in button_elements:
            buttons.append({
                "text": await btn.text_content() or "",
                "aria_label": await btn.get_attribute("aria-label") or "",
                "type": await btn.get_attribute("type") or "button",
                "disabled": await btn.get_attribute("disabled") is not None,
            })
        
        return buttons
