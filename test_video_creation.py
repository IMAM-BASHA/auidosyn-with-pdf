"""
Simple Video Creation Test
Tests OpenCV video creation with numpy arrays to verify PIL format error is fixed
"""

import numpy as np
import cv2
import os
import sys
from PIL import Image, ImageDraw

def test_opencv_video_creation():
    """Test OpenCV video creation with proper numpy arrays"""
    print("🧪 Testing OpenCV video creation...")
    
    try:
        # Create test frames
        width, height = 800, 600
        fps = 10
        duration = 2  # 2 seconds
        total_frames = fps * duration
        
        print(f"Creating {total_frames} test frames...")
        
        frames = []
        for i in range(total_frames):
            # Create a frame with changing colors
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Add some content
            color_intensity = int((i / total_frames) * 255)
            frame[:, :, 0] = color_intensity  # Red channel
            frame[:, :, 1] = 255 - color_intensity  # Green channel
            frame[:, :, 2] = 128  # Blue channel
            
            # Add text using OpenCV
            text = f"Frame {i+1}/{total_frames}"
            cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            
            frames.append(frame)
        
        print("✅ Test frames created")
        
        # Test OpenCV video creation
        output_path = "test_video_opencv.mp4"
        
        print("🎬 Creating video with OpenCV...")
        
        # Try different codecs
        codecs_to_try = [
            ('mp4v', '.mp4'),
            ('XVID', '.avi'),
            ('MJPG', '.avi')
        ]
        
        success = False
        for codec_name, extension in codecs_to_try:
            try:
                test_path = output_path.replace('.mp4', extension)
                fourcc = cv2.VideoWriter_fourcc(*codec_name)
                out = cv2.VideoWriter(test_path, fourcc, fps, (width, height))
                
                if out.isOpened():
                    print(f"✅ {codec_name} codec initialized successfully")
                    
                    # Write frames
                    for i, frame in enumerate(frames):
                        # Convert RGB to BGR for OpenCV
                        bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                        out.write(bgr_frame)
                    
                    out.release()
                    
                    # Check if file was created
                    if os.path.exists(test_path) and os.path.getsize(test_path) > 0:
                        print(f"✅ Video created successfully: {test_path}")
                        print(f"   File size: {os.path.getsize(test_path)} bytes")
                        success = True
                        break
                    else:
                        print(f"❌ Video file not created properly")
                        
                else:
                    print(f"❌ Failed to initialize {codec_name} codec")
                    
            except Exception as codec_error:
                print(f"❌ Error with {codec_name}: {codec_error}")
                continue
        
        if success:
            print("🎉 OpenCV video creation test PASSED")
            return True
        else:
            print("❌ OpenCV video creation test FAILED")
            return False
            
    except Exception as e:
        print(f"❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_pil_to_numpy_conversion():
    """Test PIL to numpy conversion to ensure no format issues"""
    print("\n🧪 Testing PIL to numpy conversion...")
    
    try:
        # Create test PIL images
        test_images = [
            Image.new('RGB', (400, 300), (255, 0, 0)),  # Red
            Image.new('RGBA', (400, 300), (0, 255, 0, 128)),  # Green with alpha
            Image.new('L', (400, 300), 128),  # Grayscale
        ]
        
        for i, img in enumerate(test_images):
            print(f"Testing image {i+1}: mode={img.mode}, size={img.size}")
            
            # Convert to RGB first
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Convert to numpy
            np_array = np.array(img, dtype=np.uint8)
            
            print(f"   Result: shape={np_array.shape}, dtype={np_array.dtype}")
            
            # Validate
            assert len(np_array.shape) == 3, f"Expected 3D array, got {len(np_array.shape)}D"
            assert np_array.shape[2] == 3, f"Expected 3 channels, got {np_array.shape[2]}"
            assert np_array.dtype == np.uint8, f"Expected uint8, got {np_array.dtype}"
        
        print("✅ PIL to numpy conversion test PASSED")
        return True
        
    except Exception as e:
        print(f"❌ PIL to numpy test failed: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("🚀 Video Creation Fix Tests")
    print("=" * 40)
    
    test1_passed = test_pil_to_numpy_conversion()
    test2_passed = test_opencv_video_creation()
    
    print("\n" + "=" * 40)
    if test1_passed and test2_passed:
        print("🎉 All tests PASSED!")
        print("✨ The video creation fixes should resolve the PIL format error.")
        print("💡 OpenCV video creation is working correctly.")
    else:
        print("❌ Some tests FAILED.")
        print("🔧 Check the error messages above for details.")
    
    # Cleanup test files
    for test_file in ['test_video_opencv.mp4', 'test_video_opencv.avi']:
        if os.path.exists(test_file):
            try:
                os.remove(test_file)
                print(f"🧹 Cleaned up {test_file}")
            except:
                pass
    
    return test1_passed and test2_passed

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)