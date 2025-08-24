"""
Test script to verify video renderer fixes for PIL image format issues
"""

import numpy as np
from PIL import Image, ImageDraw
import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_frame_preparation():
    """Test the _prepare_frame_for_video method with different input types"""
    print("🧪 Testing frame preparation fixes...")
    
    try:
        # Import the video renderer
        from video_renderer import VideoRenderer
        
        # Create a mock video renderer instance
        class MockPDFProcessor:
            def __init__(self):
                self.doc = ["page1"]
            def get_page_dimensions(self, page_num):
                return (800, 600)
        
        class MockAudioProcessor:
            def get_audio_duration(self):
                return 10.0
        
        class MockSyncEngine:
            def __init__(self):
                self.sync_points = []
        
        # Create renderer instance
        renderer = VideoRenderer(
            MockPDFProcessor(), 
            MockAudioProcessor(), 
            MockSyncEngine()
        )
        
        print("✅ Video renderer imported successfully")
        
        # Test 1: PIL Image input
        print("\n🔧 Test 1: PIL Image RGB")
        pil_image_rgb = Image.new('RGB', (800, 600), (255, 255, 0))
        draw = ImageDraw.Draw(pil_image_rgb)
        draw.text((10, 10), "Test RGB Image", fill=(0, 0, 0))
        
        result = renderer._prepare_frame_for_video(pil_image_rgb)
        print(f"Result shape: {result.shape}, dtype: {result.dtype}")
        # Frame gets resized to match video settings (1920x1080)
        assert result.shape == (1080, 1920, 3), f"Expected (1080, 1920, 3), got {result.shape}"
        assert result.dtype == np.uint8, f"Expected uint8, got {result.dtype}"
        print("✅ PIL RGB image test passed")
        
        # Test 2: PIL Image RGBA input
        print("\n🔧 Test 2: PIL Image RGBA")
        pil_image_rgba = Image.new('RGBA', (800, 600), (255, 255, 0, 128))
        result = renderer._prepare_frame_for_video(pil_image_rgba)
        print(f"Result shape: {result.shape}, dtype: {result.dtype}")
        assert result.shape == (1080, 1920, 3), f"Expected (1080, 1920, 3), got {result.shape}"
        assert result.dtype == np.uint8, f"Expected uint8, got {result.dtype}"
        print("✅ PIL RGBA image test passed")
        
        # Test 3: Numpy array input (matching video dimensions)
        print("\n🔧 Test 3: Numpy array (correct dimensions)")
        numpy_array = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        result = renderer._prepare_frame_for_video(numpy_array)
        print(f"Result shape: {result.shape}, dtype: {result.dtype}")
        assert result.shape == (1080, 1920, 3), f"Expected (1080, 1920, 3), got {result.shape}"
        assert result.dtype == np.uint8, f"Expected uint8, got {result.dtype}"
        print("✅ Numpy array test passed")
        
        # Test 4: Float array input
        print("\n🔧 Test 4: Float array (0-1 range)")
        float_array = np.random.random((1080, 1920, 3)).astype(np.float32)
        result = renderer._prepare_frame_for_video(float_array)
        print(f"Result shape: {result.shape}, dtype: {result.dtype}")
        assert result.shape == (1080, 1920, 3), f"Expected (1080, 1920, 3), got {result.shape}"
        assert result.dtype == np.uint8, f"Expected uint8, got {result.dtype}"
        print("✅ Float array test passed")
        
        # Test 5: Different sized PIL image to test resizing
        print("\n🔧 Test 5: Different sized image (tests resizing)")
        small_image = Image.new('RGB', (400, 300), (0, 255, 0))
        result = renderer._prepare_frame_for_video(small_image)
        print(f"Result shape: {result.shape}, dtype: {result.dtype}")
        assert result.shape == (1080, 1920, 3), f"Expected (1080, 1920, 3), got {result.shape}"
        assert result.dtype == np.uint8, f"Expected uint8, got {result.dtype}"
        print("✅ Image resizing test passed")
        
        # Test 6: Error handling
        print("\n🔧 Test 6: Error handling with invalid input")
        invalid_input = "not an image"
        result = renderer._prepare_frame_for_video(invalid_input)
        print(f"Result shape: {result.shape}, dtype: {result.dtype}")
        assert result.shape == (1080, 1920, 3), f"Expected fallback shape (1080, 1920, 3), got {result.shape}"
        assert result.dtype == np.uint8, f"Expected uint8, got {result.dtype}"
        print("✅ Error handling test passed")
        
        print("\n🎉 All frame preparation tests passed!")
        print("🔧 The frame preparation method correctly:")
        print("   ✓ Handles PIL Images (RGB, RGBA)")
        print("   ✓ Handles numpy arrays (uint8, float)")
        print("   ✓ Automatically resizes to video dimensions")
        print("   ✓ Provides error recovery with fallback frames")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_preview_frame():
    """Test preview frame creation"""
    print("\n🧪 Testing preview frame creation...")
    
    try:
        from video_renderer import VideoRenderer
        from PIL import Image
        
        # Create mock objects
        class MockPDFProcessor:
            def __init__(self):
                self.doc = ["page1"]
                
            def render_page_as_image(self, page_num, zoom):
                # Return a simple test image
                img = Image.new('RGB', (800, 600), 'white')
                draw = ImageDraw.Draw(img)
                draw.text((10, 10), f"Page {page_num + 1}", fill='black')
                return img
                
            def highlight_words_on_page(self, page_num, words, color, zoom):
                # Return a highlighted test image
                img = Image.new('RGB', (800, 600), 'white')
                draw = ImageDraw.Draw(img)
                draw.text((10, 10), f"Page {page_num + 1} - Highlighted", fill='red')
                return img
        
        class MockSyncEngine:
            def __init__(self):
                self.sync_points = []
                
            def get_page_words_for_time(self, page_num, current_time):
                return ["test", "words"]
                
            def get_words_for_time(self, current_time):
                return ["test", "words"]
        
        # Create renderer
        renderer = VideoRenderer(MockPDFProcessor(), None, MockSyncEngine())
        
        # Test preview creation
        preview_image = renderer.create_preview_frame(1.0, "#FFFF00")
        
        # Verify it's a PIL Image
        assert hasattr(preview_image, 'mode'), "Preview should be a PIL Image"
        assert preview_image.mode == 'RGB', f"Expected RGB mode, got {preview_image.mode}"
        
        print("✅ Preview frame creation test passed")
        return True
        
    except Exception as e:
        print(f"❌ Preview test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    print("🚀 Starting Video Renderer Fix Tests")
    print("=" * 50)
    
    test1_passed = test_frame_preparation()
    test2_passed = test_preview_frame()
    
    print("\n" + "=" * 50)
    if test1_passed and test2_passed:
        print("🎉 All tests passed! Video renderer fixes are working correctly.")
        print("\n✨ The PIL image format error should now be resolved.")
        print("💡 You can now run the main application with confidence.")
    else:
        print("❌ Some tests failed. Please check the errors above.")
    
    return test1_passed and test2_passed

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)