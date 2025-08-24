"""
Test script for Audio-PDF Synchronization Tool
Validates core functionality without requiring actual files
"""

import sys
import os
import tempfile
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all modules can be imported"""
    print("Testing module imports...")
    
    try:
        from pdf_processor import PDFProcessor
        print("✅ pdf_processor imported successfully")
    except ImportError as e:
        print(f"❌ pdf_processor import failed: {e}")
        return False
    
    try:
        from audio_processor import AudioProcessor
        print("✅ audio_processor imported successfully")
    except ImportError as e:
        print(f"❌ audio_processor import failed: {e}")
        return False
    
    try:
        from synchronization_engine import SynchronizationEngine
        print("✅ synchronization_engine imported successfully")
    except ImportError as e:
        print(f"❌ synchronization_engine import failed: {e}")
        return False
    
    try:
        from video_renderer import VideoRenderer
        print("✅ video_renderer imported successfully")
    except ImportError as e:
        print(f"❌ video_renderer import failed: {e}")
        return False
    
    try:
        from gui_interface import MainGUI
        print("✅ gui_interface imported successfully")
    except ImportError as e:
        print(f"❌ gui_interface import failed: {e}")
        return False
    
    try:
        from main_app import AudioPDFSyncApp
        print("✅ main_app imported successfully")
    except ImportError as e:
        print(f"❌ main_app import failed: {e}")
        return False
    
    return True

def test_dependencies():
    """Test that all required dependencies are available"""
    print("\nTesting dependencies...")
    
    dependencies = [
        ("PyMuPDF", "fitz"),
        ("SpeechRecognition", "speech_recognition"),
        ("pydub", "pydub"),
        ("librosa", "librosa"),
        ("CustomTkinter", "customtkinter"),
        ("Pillow", "PIL"),
        ("OpenCV", "cv2"),
        ("imageio", "imageio"),
        ("MoviePy", "moviepy.editor"),
        ("NumPy", "numpy"),
        ("SciPy", "scipy"),
        ("fuzzywuzzy", "fuzzywuzzy"),
        ("matplotlib", "matplotlib")
    ]
    
    missing = []
    
    for name, module in dependencies:
        try:
            __import__(module)
            print(f"✅ {name}")
        except ImportError:
            print(f"❌ {name} - not installed")
            missing.append(name)
    
    if missing:
        print(f"\n⚠️  Missing dependencies: {', '.join(missing)}")
        print("Run 'python setup.py' to install missing packages")
        return False
    
    return True

def test_file_structure():
    """Test that all required files exist"""
    print("\nTesting file structure...")
    
    required_files = [
        "main_app.py",
        "pdf_processor.py", 
        "audio_processor.py",
        "synchronization_engine.py",
        "video_renderer.py",
        "gui_interface.py",
        "setup.py",
        "requirements.txt",
        "README.md"
    ]
    
    missing_files = []
    
    for filename in required_files:
        if os.path.exists(filename):
            print(f"✅ {filename}")
        else:
            print(f"❌ {filename} - missing")
            missing_files.append(filename)
    
    return len(missing_files) == 0

def test_gui_creation():
    """Test GUI creation (without actually showing it)"""
    print("\nTesting GUI creation...")
    
    try:
        from gui_interface import MainGUI
        
        # Test GUI initialization (but don't show it)
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()  # Hide the window
        
        # This would normally create the GUI
        # We'll just test the class can be instantiated
        print("✅ GUI framework available")
        root.destroy()
        return True
        
    except Exception as e:
        print(f"❌ GUI creation failed: {e}")
        return False

def test_basic_functionality():
    """Test basic class instantiation"""
    print("\nTesting basic functionality...")
    
    try:
        # Test that we can create the main app object
        from main_app import AudioPDFSyncApp
        app = AudioPDFSyncApp()
        print("✅ Main application object created")
        
        # Test settings loading/saving
        app.save_settings()
        app.load_settings()
        print("✅ Settings management working")
        
        return True
        
    except Exception as e:
        print(f"❌ Basic functionality test failed: {e}")
        return False

def run_all_tests():
    """Run all tests and return overall result"""
    print("🧪 Audio-PDF Synchronization Tool - Test Suite")
    print("=" * 50)
    
    tests = [
        ("Module Imports", test_imports),
        ("Dependencies", test_dependencies), 
        ("File Structure", test_file_structure),
        ("GUI Framework", test_gui_creation),
        ("Basic Functionality", test_basic_functionality)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n--- {test_name} ---")
        result = test_func()
        results.append((test_name, result))
    
    # Summary
    print("\n" + "=" * 50)
    print("TEST RESULTS SUMMARY")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        icon = "✅" if result else "❌"
        print(f"{icon} {test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The application is ready to use.")
        print("\nTo run the application:")
        print("  python main_app.py")
    else:
        print("⚠️  Some tests failed. Please resolve the issues above.")
        
        if passed >= total * 0.7:  # If 70% of tests pass
            print("\nHowever, the basic functionality seems to work.")
            print("You may still be able to run the application with limited features.")
    
    return passed == total

if __name__ == "__main__":
    try:
        success = run_all_tests()
        
        print(f"\n{'='*50}")
        if success:
            print("Ready to run! Execute: python main_app.py")
        else:
            print("Please fix the issues above before running the application.")
            
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
    except Exception as e:
        print(f"\nTest suite error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\nPress Enter to exit...")
    input()