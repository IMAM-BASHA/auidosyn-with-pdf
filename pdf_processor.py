"""
PDF Processing Module for Audio-PDF Synchronization
Handles PDF text extraction, page rendering, and highlighting
"""

import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from typing import List, Dict, Tuple, Optional
import json
import os
import io

class PDFProcessor:
    def __init__(self, pdf_path: str):
        """Initialize PDF processor with path to PDF file"""
        self.pdf_path = pdf_path
        self.doc = None
        self.pages_text = []
        self.page_images = []
        self.word_positions = []
        self.load_pdf()
    
    def load_pdf(self):
        """Load PDF document and extract initial data"""
        try:
            self.doc = fitz.open(self.pdf_path)
            print(f"Successfully loaded PDF: {self.pdf_path}")
            print(f"Number of pages: {len(self.doc)}")
        except Exception as e:
            raise Exception(f"Failed to load PDF: {str(e)}")
    
    def extract_text_with_positions(self) -> List[Dict]:
        """Extract text from all pages with word positions"""
        self.pages_text = []
        self.word_positions = []
        
        for page_num in range(len(self.doc)):
            page = self.doc[page_num]
            
            # Extract text blocks with position information
            text_dict = page.get_text("dict")
            page_words = []
            page_text = ""
            
            for block in text_dict["blocks"]:
                if "lines" in block:
                    for line in block["lines"]:
                        for span in line["spans"]:
                            text = span["text"].strip()
                            if text:
                                bbox = span["bbox"]
                                word_info = {
                                    "text": text,
                                    "bbox": bbox,  # (x0, y0, x1, y1)
                                    "page": page_num,
                                    "font_size": span["size"],
                                    "font_name": span["font"]
                                }
                                page_words.append(word_info)
                                page_text += text + " "
            
            self.pages_text.append(page_text.strip())
            self.word_positions.append(page_words)
        
        return self.word_positions
    
    def get_full_text(self) -> str:
        """Get complete text from all pages"""
        if not self.pages_text:
            self.extract_text_with_positions()
        return " ".join(self.pages_text)
    
    def render_page_as_image(self, page_num: int, zoom: float = 2.0) -> Image.Image:
        """Render a PDF page as PIL Image with proper format handling"""
        try:
            if page_num >= len(self.doc):
                raise ValueError(f"Page {page_num} does not exist")
            
            page = self.doc[page_num]
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)
            
            # Convert PyMuPDF pixmap to PIL Image properly
            # Method 1: Use numpy array as intermediate
            try:
                import numpy as np
                # Get image data as numpy array
                img_array = np.frombuffer(pix.samples, dtype=np.uint8)
                img_array = img_array.reshape(pix.height, pix.width, pix.n)
                
                # Handle different color spaces
                if pix.n == 4:  # RGBA
                    # Convert RGBA to RGB
                    img_array = img_array[:, :, :3]
                elif pix.n == 1:  # Grayscale
                    # Convert to RGB
                    img_array = np.stack([img_array[:, :, 0]] * 3, axis=-1)
                
                # Create PIL Image from numpy array
                image = Image.fromarray(img_array, mode='RGB')
                
            except ImportError:
                # Fallback method: Use PNG bytes
                try:
                    png_data = pix.tobytes("png")
                    import io
                    image = Image.open(io.BytesIO(png_data))
                    # Ensure RGB mode
                    if image.mode != 'RGB':
                        image = image.convert('RGB')
                        
                except Exception as png_error:
                    print(f"PNG fallback failed: {png_error}")
                    # Last resort: create a blank image
                    image = Image.new('RGB', (int(pix.width), int(pix.height)), 'white')
                    draw = ImageDraw.Draw(image)
                    draw.text((10, 10), f"Error rendering page {page_num}", fill='red')
            
            return image
            
        except Exception as e:
            print(f"Error rendering PDF page {page_num}: {str(e)}")
            # Return a fallback error image
            fallback_image = Image.new('RGB', (800, 600), 'white')
            draw = ImageDraw.Draw(fallback_image)
            draw.text((10, 10), f"Error loading page {page_num + 1}", fill='red')
            draw.text((10, 40), f"Error: {str(e)}", fill='red')
            return fallback_image
    
    def highlight_words_on_page(self, page_num: int, words_to_highlight: List[str], 
                              highlight_color: str = "#FFFF00", zoom: float = 2.0) -> Image.Image:
        """Highlight specific words on a page and return the image"""
        try:
            # Get base page image with error handling
            base_image = self.render_page_as_image(page_num, zoom)
            
            # Ensure we have a valid PIL Image
            if not hasattr(base_image, 'mode'):
                raise ValueError("Failed to get valid PIL Image from PDF rendering")
            
            if page_num >= len(self.word_positions):
                return base_image
            
            # Create overlay for highlights
            overlay = Image.new("RGBA", base_image.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)
            
            # Convert highlight color to RGBA
            if highlight_color.startswith("#"):
                try:
                    color = tuple(int(highlight_color[i:i+2], 16) for i in (1, 3, 5))
                    color = color + (100,)  # Add alpha for transparency
                except ValueError:
                    color = (255, 255, 0, 100)  # Default yellow with transparency
            else:
                color = (255, 255, 0, 100)  # Default yellow with transparency
            
            page_words = self.word_positions[page_num]
            
            for word_info in page_words:
                word_text = word_info["text"].lower()
                
                # Check if any of the words to highlight match
                for highlight_word in words_to_highlight:
                    if highlight_word.lower() in word_text or word_text in highlight_word.lower():
                        # Scale bbox coordinates by zoom factor
                        bbox = word_info["bbox"]
                        x0, y0, x1, y1 = [coord * zoom for coord in bbox]
                        
                        # Draw highlight rectangle
                        draw.rectangle([x0, y0, x1, y1], fill=color)
                        break
            
            # Composite the highlight overlay onto the base image
            try:
                highlighted_image = Image.alpha_composite(
                    base_image.convert("RGBA"), overlay
                ).convert("RGB")
                return highlighted_image
            except Exception as composite_error:
                print(f"Error compositing highlights: {composite_error}")
                return base_image
                
        except Exception as e:
            print(f"Error highlighting words on page {page_num}: {str(e)}")
            # Return a simple error image
            error_image = Image.new('RGB', (800, 600), 'white')
            draw = ImageDraw.Draw(error_image)
            draw.text((10, 10), f"Error highlighting page {page_num + 1}", fill='red')
            return error_image
    
    def find_word_positions_for_text(self, text_segment: str, page_num: int = None) -> List[Dict]:
        """Find positions of words in a text segment"""
        words = text_segment.lower().split()
        positions = []
        
        pages_to_search = [page_num] if page_num is not None else range(len(self.word_positions))
        
        for page_idx in pages_to_search:
            if page_idx >= len(self.word_positions):
                continue
                
            page_words = self.word_positions[page_idx]
            
            for word_info in page_words:
                word_text = word_info["text"].lower()
                for search_word in words:
                    if search_word in word_text or word_text in search_word:
                        positions.append({
                            **word_info,
                            "search_word": search_word,
                            "match_confidence": self._calculate_match_confidence(search_word, word_text)
                        })
        
        return positions
    
    def _calculate_match_confidence(self, search_word: str, found_word: str) -> float:
        """Calculate confidence score for word matching"""
        if search_word == found_word:
            return 1.0
        elif search_word in found_word or found_word in search_word:
            return 0.8
        else:
            # Use simple similarity metric
            common_chars = set(search_word) & set(found_word)
            max_len = max(len(search_word), len(found_word))
            return len(common_chars) / max_len if max_len > 0 else 0.0
    
    def get_page_dimensions(self, page_num: int) -> Tuple[float, float]:
        """Get page dimensions (width, height)"""
        if page_num >= len(self.doc):
            raise ValueError(f"Page {page_num} does not exist")
        
        page = self.doc[page_num]
        rect = page.rect
        return (rect.width, rect.height)
    
    def close(self):
        """Close the PDF document"""
        if self.doc:
            self.doc.close()
    
    def __del__(self):
        """Ensure PDF is closed when object is destroyed"""
        self.close()

# Test function
def test_pdf_processor():
    """Test the PDF processor with a sample PDF"""
    try:
        # This would work with an actual PDF file
        processor = PDFProcessor("sample.pdf")
        text = processor.get_full_text()
        print(f"Extracted text length: {len(text)}")
        
        # Extract word positions
        positions = processor.extract_text_with_positions()
        print(f"Found {len(positions)} pages with word positions")
        
        # Test highlighting
        if len(positions) > 0 and len(positions[0]) > 0:
            sample_word = positions[0][0]["text"]
            highlighted_image = processor.highlight_words_on_page(0, [sample_word])
            print(f"Created highlight for word: {sample_word}")
        
        processor.close()
        return True
        
    except Exception as e:
        print(f"Test failed: {str(e)}")
        return False

if __name__ == "__main__":
    test_pdf_processor()