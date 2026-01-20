"""
Visual Analysis: Using Computer Vision (OCR + Object Detection)
"""
from typing import Dict, List, Optional, Tuple, Any
from playwright.async_api import Page
from PIL import Image
import numpy as np
import cv2
import pytesseract
import io
import base64


class VisualAnalyzer:
    """Analyzes visual layout and spatial relationships"""
    
    def __init__(self, page: Page):
        self.page = page
    
    async def analyze(self) -> Dict[str, Any]:
        """Perform comprehensive visual analysis"""
        screenshot = await self.page.screenshot()
        image = Image.open(io.BytesIO(screenshot))
        image_array = np.array(image)
        
        return {
            "screenshot": base64.b64encode(screenshot).decode(),
            "ocr_text": await self._extract_ocr_text(image),
            "spatial_relationships": await self._analyze_spatial_relationships(),
            "element_proximity": await self._detect_proximity_issues(),
            "visual_hierarchy": await self._analyze_visual_hierarchy(image_array),
            "color_analysis": await self._analyze_colors(image_array),
        }
    
    async def _extract_ocr_text(self, image: Image.Image) -> List[Dict[str, Any]]:
        """Extract text using OCR"""
        try:
            # Get OCR data with bounding boxes
            ocr_data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            
            text_elements = []
            n_boxes = len(ocr_data['text'])
            for i in range(n_boxes):
                if int(ocr_data['conf'][i]) > 0:  # Confidence > 0
                    text_elements.append({
                        "text": ocr_data['text'][i],
                        "confidence": ocr_data['conf'][i],
                        "bounding_box": {
                            "x": ocr_data['left'][i],
                            "y": ocr_data['top'][i],
                            "width": ocr_data['width'][i],
                            "height": ocr_data['height'][i],
                        }
                    })
            
            return text_elements
        except Exception as e:
            return []
    
    async def _analyze_spatial_relationships(self) -> List[Dict[str, Any]]:
        """Analyze spatial relationships between elements"""
        relationships = []
        
        # Get all interactive elements with their positions
        elements = await self.page.evaluate("""
            () => {
                const elements = [];
                const selectors = ['button', 'a', 'input', 'select', 'textarea'];
                
                selectors.forEach(selector => {
                    document.querySelectorAll(selector).forEach(el => {
                        const rect = el.getBoundingClientRect();
                        if (rect.width > 0 && rect.height > 0) {
                            elements.push({
                                tag: el.tagName.toLowerCase(),
                                text: el.textContent?.trim().substring(0, 50) || '',
                                x: rect.x,
                                y: rect.y,
                                width: rect.width,
                                height: rect.height,
                                centerX: rect.x + rect.width / 2,
                                centerY: rect.y + rect.height / 2
                            });
                        }
                    });
                });
                return elements;
            }
        """)
        
        # Calculate distances and relationships
        for i, elem1 in enumerate(elements):
            for j, elem2 in enumerate(elements[i+1:], i+1):
                distance = self._calculate_distance(
                    elem1['centerX'], elem1['centerY'],
                    elem2['centerX'], elem2['centerY']
                )
                
                # Check for proximity issues (too close buttons, etc.)
                if distance < 50:  # Elements very close
                    relationships.append({
                        "element1": elem1['text'] or elem1['tag'],
                        "element2": elem2['text'] or elem2['tag'],
                        "distance": distance,
                        "issue": "proximity_warning",
                        "message": f"Elements are very close ({distance:.1f}px apart)"
                    })
        
        return relationships
    
    def _calculate_distance(self, x1: float, y1: float, x2: float, y2: float) -> float:
        """Calculate Euclidean distance between two points"""
        return np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
    
    async def _detect_proximity_issues(self) -> List[Dict[str, Any]]:
        """Detect UI issues like buttons too close together"""
        issues = []
        
        buttons = await self.page.locator("button, [role='button']").all()
        button_positions = []
        
        for btn in buttons:
            box = await btn.bounding_box()
            if box:
                button_positions.append({
                    "element": btn,
                    "position": box,
                    "text": await btn.text_content() or ""
                })
        
        # Check for buttons that are too close
        for i, btn1 in enumerate(button_positions):
            for btn2 in button_positions[i+1:]:
                distance = self._calculate_distance(
                    btn1['position']['x'] + btn1['position']['width']/2,
                    btn1['position']['y'] + btn1['position']['height']/2,
                    btn2['position']['x'] + btn2['position']['width']/2,
                    btn2['position']['y'] + btn2['position']['height']/2
                )
                
                if distance < 30:  # Very close buttons
                    issues.append({
                        "type": "proximity_issue",
                        "severity": "warning",
                        "message": f"Buttons '{btn1['text']}' and '{btn2['text']}' are too close ({distance:.1f}px)",
                        "elements": [btn1['text'], btn2['text']]
                    })
        
        return issues
    
    async def _analyze_visual_hierarchy(self, image_array: np.ndarray) -> Dict[str, Any]:
        """Analyze visual hierarchy using image processing"""
        gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
        
        # Detect edges
        edges = cv2.Canny(gray, 50, 150)
        
        # Find contours (potential UI elements)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Analyze size distribution
        areas = [cv2.contourArea(c) for c in contours]
        
        return {
            "edge_count": len(contours),
            "largest_element_area": max(areas) if areas else 0,
            "average_element_area": np.mean(areas) if areas else 0,
        }
    
    async def _analyze_colors(self, image_array: np.ndarray) -> Dict[str, Any]:
        """Analyze color distribution"""
        # Convert to HSV for better color analysis
        hsv = cv2.cvtColor(image_array, cv2.COLOR_RGB2HSV)
        
        # Calculate dominant colors
        pixels = hsv.reshape(-1, 3)
        
        return {
            "average_hue": float(np.mean(pixels[:, 0])),
            "average_saturation": float(np.mean(pixels[:, 1])),
            "average_value": float(np.mean(pixels[:, 2])),
        }
