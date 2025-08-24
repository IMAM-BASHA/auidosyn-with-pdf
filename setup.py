"""
Setup and Installation Script for Audio-PDF Synchronization Tool
Installs all required dependencies and configures the application
"""

import os
import sys
import subprocess
import platform
import urllib.request
import zipfile
import tempfile
from pathlib import Path

def print_header():
    """Print application header"""
    print("🎥 Audio-PDF Synchronization Tool - Setup")
    print("=" * 50)
    print("This script will install all required dependencies")
    print("and configure the application for your system.\n")

def check_python_version():
    """Check Python version compatibility"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 7):
        print(f"❌ Python 3.7+ required. Current version: {version.major}.{version.minor}")
        return False
    else:
        print(f"✅ Python version: {version.major}.{version.minor}.{version.micro}")
        return True

def install_package(package_name, pip_name=None):
    """Install a package using pip"""
    if pip_name is None:
        pip_name = package_name
    
    try:
        print(f"Installing {package_name}...")
        result = subprocess.run([
            sys.executable, "-m", "pip", "install", pip_name, "--upgrade"
        ], capture_output=True, text=True, check=True)
        print(f"✅ {package_name} installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install {package_name}")
        print(f"Error: {e.stderr}")
        return False

def install_dependencies():
    """Install all required dependencies"""
    print("\n📦 Installing dependencies...")
    
    # Core dependencies that should work on Python 3.13
    dependencies = [
        ("NumPy", "numpy>=1.24.0"),
        ("SciPy", "scipy>=1.11.0"),
        ("Pillow", "Pillow>=10.0.0"),
        ("CustomTkinter", "customtkinter>=5.2.0"),
        ("matplotlib", "matplotlib>=3.7.0"),
        ("pydub", "pydub>=0.25.1"),
        ("librosa", "librosa>=0.10.1"),
        ("soundfile", "soundfile>=0.12.1"),
        ("opencv-python", "opencv-python>=4.8.0"),
        ("imageio", "imageio[ffmpeg]>=2.31.0"),
        ("moviepy", "moviepy>=1.0.3"),
        ("ffmpeg-python", "ffmpeg-python>=0.2.0"),
        ("nltk", "nltk>=3.8.1"),
        ("fuzzywuzzy", "fuzzywuzzy[speedup]>=0.18.0"),
        ("requests", "requests>=2.31.0")
    ]
    
    failed_packages = []
    
    for package_name, pip_name in dependencies:
        if not install_package(package_name, pip_name):
            failed_packages.append(package_name)
    
    # Try PyMuPDF with fallback
    print("\n🔧 Installing PyMuPDF (PDF processing)...")
    if not install_package("PyMuPDF", "PyMuPDF>=1.24.0"):
        print("⚠️  PyMuPDF installation failed. Trying alternative...")
        if not install_package("PyMuPDF (binary)", "--only-binary=all PyMuPDF"):
            failed_packages.append("PyMuPDF")
            print("❌ PyMuPDF installation failed. You may need to:")
            print("   1. Install Visual Studio Build Tools")
            print("   2. Or use a different Python version (3.8-3.11)")
    
    # Try to install Whisper (recommended for Python 3.13)
    print("\n🎙️ Installing OpenAI Whisper (recommended for Python 3.13)...")
    if not install_package("OpenAI Whisper", "openai-whisper>=20231117"):
        print("⚠️  Whisper installation failed. This may limit transcription capabilities.")
    
    if failed_packages:
        print(f"\n⚠️  Some packages failed to install: {', '.join(failed_packages)}")
        print("You may need to install them manually or check your system configuration.")
    
    return len(failed_packages) == 0

def setup_ffmpeg():
    """Setup FFmpeg if not available"""
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        print("✅ FFmpeg is already available")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ FFmpeg not found")
        
        if platform.system() == "Windows":
            print("📥 For Windows, FFmpeg will be downloaded automatically by imageio")
            return True
        else:
            print("Please install FFmpeg manually:")
            print("  Ubuntu/Debian: sudo apt install ffmpeg")
            print("  macOS: brew install ffmpeg")
            print("  Or download from: https://ffmpeg.org/download.html")
            return False

def create_sample_files():
    """Create sample files for testing"""
    print("\n📄 Creating sample files...")
    
    # Create a simple sample PDF content guide
    sample_guide = """# Audio-PDF Synchronization Tool - Usage Guide

## How to Use

1. **Select Files**:
   - Click "Browse" next to "PDF File" to select your PDF document
   - Click "Browse" next to "Audio File" to select your audio file (MP3, WAV, etc.)
   - Choose where to save the output MP4 video

2. **Choose Highlight Color**:
   - Select from predefined colors or choose a custom color
   - The selected color will highlight text as the audio plays

3. **Start Processing**:
   - Click "Start Processing" to begin
   - The application will:
     * Extract text from the PDF
     * Transcribe the audio file
     * Align audio with PDF text
     * Create a synchronized MP4 video

4. **Preview and Playback**:
   - After processing, use the playback controls to preview
   - Adjust playback speed as needed
   - See real-time highlighting synchronized with audio

## Supported File Formats

**PDF Files**: .pdf
**Audio Files**: .wav, .mp3, .m4a, .ogg, .flac
**Output**: .mp4 video

## Tips for Best Results

- Use clear, high-quality audio recordings
- Ensure PDF text is searchable (not scanned images)
- Audio should match the PDF content as closely as possible
- Avoid background noise in audio files

## Troubleshooting

If you encounter issues:
1. Check that all files are accessible
2. Ensure sufficient disk space for processing
3. Try using simpler PDF files for testing
4. Check the status log for detailed error messages
"""
    
    try:
        with open("usage_guide.txt", "w", encoding="utf-8") as f:
            f.write(sample_guide)
        print("✅ Created usage_guide.txt")
    except Exception as e:
        print(f"❌ Failed to create sample files: {e}")

def verify_installation():
    """Verify that the installation was successful"""
    print("\n🔍 Verifying installation...")
    
    test_imports = [
        "fitz",
        "speech_recognition", 
        "pydub",
        "librosa",
        "customtkinter",
        "PIL",
        "cv2",
        "imageio",
        "moviepy.editor",
        "numpy",
        "scipy"
    ]
    
    failed_imports = []
    
    for module_name in test_imports:
        try:
            __import__(module_name)
            print(f"✅ {module_name}")
        except ImportError as e:
            print(f"❌ {module_name}: {e}")
            failed_imports.append(module_name)
    
    if failed_imports:
        print(f"\n⚠️  Some modules failed to import: {', '.join(failed_imports)}")
        print("The application may not work correctly.")
        return False
    else:
        print("\n🎉 All modules imported successfully!")
        return True

def main():
    """Main setup function"""
    print_header()
    
    # Check Python version
    if not check_python_version():
        input("Press Enter to exit...")
        return
    
    # Install dependencies
    print("\n" + "="*50)
    if not install_dependencies():
        print("\n⚠️  Some dependencies failed to install.")
        print("You may need to install them manually.")
    
    # Setup FFmpeg
    print("\n" + "="*50)
    setup_ffmpeg()
    
    # Create sample files
    print("\n" + "="*50)
    create_sample_files()
    
    # Verify installation
    print("\n" + "="*50)
    success = verify_installation()
    
    print("\n" + "="*50)
    if success:
        print("🎉 Setup completed successfully!")
        print("\nTo run the application:")
        print("  python main_app.py")
        print("\nOr double-click main_app.py if Python is configured correctly.")
    else:
        print("⚠️  Setup completed with some issues.")
        print("Check the error messages above and try to resolve them.")
    
    print("\nPress Enter to exit...")
    input()

if __name__ == "__main__":
    main()