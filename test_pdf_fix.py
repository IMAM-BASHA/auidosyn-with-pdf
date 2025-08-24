"""
PDF Processor Fix Test
Tests the fixed PDF processor to ensure PIL format errors are resolved
"""

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_pdf_processor():
    """Test the fixed PDF processor"""
    print("Testing PDF Processor Fix...")
    print("=" * 40)
    
    try:
        from pdf_processor import PDFProcessor
        
        # Test with the actual PDF file
        pdf_path = "C:/Users/IMAM/Desktop/From-Zero-To-Millionaire-Nicolas-Berube-21-31.pdf"
        
        if not os.path.exists(pdf_path):
            print(f"Error: PDF file not found: {pdf_path}")
            return False
        
        print(f"Loading PDF: {os.path.basename(pdf_path)}")
        processor = PDFProcessor(pdf_path)
        
        print(f"PDF loaded successfully: {len(processor.doc)} pages")
        
        # Test rendering the first page
        print("\\nTesting page rendering...")
        try:
            page_image = processor.render_page_as_image(0, zoom=1.0)
            print(f"Page 0 rendered successfully: {page_image.size} pixels, mode: {page_image.mode}")
            
            # Verify it's a valid PIL Image
            assert hasattr(page_image, 'mode'), "Result should be a PIL Image"
            assert page_image.mode == 'RGB', f"Expected RGB mode, got {page_image.mode}"
            assert page_image.size[0] > 0 and page_image.size[1] > 0, "Image should have valid dimensions"
            
            print("[OK] Page rendering test passed")
            
        except Exception as render_error:
            print(f"[ERROR] Page rendering failed: {render_error}")
            return False
        
        # Test highlighting
        print("\\nTesting word highlighting...")
        try:
            # Extract text first
            processor.extract_text_with_positions()
            
            # Try highlighting with some common words
            test_words = ["Chapter", "the", "and"]
            highlighted_image = processor.highlight_words_on_page(0, test_words, "#FFFF00", 1.0)
            
            print(f"Highlighting test completed: {highlighted_image.size} pixels, mode: {highlighted_image.mode}")
            
            # Verify highlighting result
            assert hasattr(highlighted_image, 'mode'), "Highlighted result should be a PIL Image"
            assert highlighted_image.mode == 'RGB', f"Expected RGB mode, got {highlighted_image.mode}"
            
            print("[OK] Word highlighting test passed")
            
        except Exception as highlight_error:
            print(f"[ERROR] Word highlighting failed: {highlight_error}")
            return False
        
        # Test multiple pages
        print("\\nTesting multiple page rendering...")
        try:
            max_pages_to_test = min(3, len(processor.doc))
            for page_num in range(max_pages_to_test):
                page_img = processor.render_page_as_image(page_num, zoom=0.5)  # Lower zoom for speed
                print(f"  Page {page_num}: {page_img.size} pixels")
            
            print(f"[OK] Multiple page test passed ({max_pages_to_test} pages)")
            
        except Exception as multi_error:
            print(f"[ERROR] Multiple page test failed: {multi_error}")
            return False
        
        processor.close()
        print("\\n[SUCCESS] All PDF processor tests passed!")
        print("The PIL format error should now be resolved.")
        return True
        
    except Exception as e:
        print(f"[ERROR] PDF processor test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main test function"""
    print("PDF Processor PIL Format Fix Test")
    print("=" * 50)
    
    success = test_pdf_processor()
    
    print("\\n" + "=" * 50)
    if success:
        print("[SUCCESS] PDF processor is working correctly!")
        print("The PIL format error has been fixed.")
        print("You can now restart the main application.")
    else:
        print("[FAILED] PDF processor still has issues.")
        print("Please check the error messages above.")
    
    return success

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)