"""
Quick Installation Script for Python 3.13
Installs only the essential packages that work with Python 3.13
"""

import subprocess
import sys
import os

def install_package(package):
    """Install a package using pip"""
    try:
        print(f"Installing {package}...")
        result = subprocess.run([
            sys.executable, "-m", "pip", "install", package, "--upgrade", "--user"
        ], capture_output=True, text=True, check=True)
        print(f"✅ {package} installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install {package}")
        if e.stderr:
            print(f"Error: {e.stderr}")
        return False

def main():
    print("🎥 Audio-PDF Sync Tool - Python 3.13 Quick Install")
    print("=" * 50)
    print("Installing essential packages compatible with Python 3.13...")
    
    # Essential packages that work with Python 3.13
    essential_packages = [
        "numpy>=1.24.0",
        "scipy>=1.11.0", 
        "Pillow>=10.0.0",
        "customtkinter>=5.2.0",
        "matplotlib>=3.7.0",
        "pydub>=0.25.1",
        "librosa>=0.10.1",
        "soundfile>=0.12.1",
        "opencv-python>=4.8.0",
        "imageio[ffmpeg]>=2.31.0",
        "moviepy>=1.0.3",
        "ffmpeg-python>=0.2.0",
        "nltk>=3.8.1",
        "fuzzywuzzy[speedup]>=0.18.0",
        "requests>=2.31.0",
        "openai-whisper>=20231117"  # Essential for Python 3.13
    ]
    
    failed = []
    
    for package in essential_packages:
        if not install_package(package):
            failed.append(package)
    
    # Try PyMuPDF with different approaches
    print("\n🔧 Installing PyMuPDF (PDF processing)...")
    pymupdf_installed = False
    
    # Try pre-compiled version first
    if install_package("--only-binary=all PyMuPDF>=1.24.0"):
        pymupdf_installed = True
    elif install_package("PyMuPDF>=1.24.0"):
        pymupdf_installed = True
    
    if not pymupdf_installed:
        print("⚠️  PyMuPDF installation failed.")
        print("This may be due to missing Visual Studio Build Tools.")
        failed.append("PyMuPDF")
    
    print("\n" + "=" * 50)
    if failed:
        print(f"⚠️  Failed to install: {', '.join(failed)}")
        print("\nWorkarounds:")
        if "PyMuPDF" in failed:
            print("- For PyMuPDF: Install Visual Studio Build Tools or use Python 3.8-3.11")
        print("- The application may still work with limited functionality")
    else:
        print("🎉 All packages installed successfully!")
    
    print(f"\nTo test the installation, run:")
    print(f"  python test_app.py")
    print(f"\nTo start the application, run:")
    print(f"  python main_app.py")
    
    input("\nPress Enter to exit...")

if __name__ == "__main__":
    main()