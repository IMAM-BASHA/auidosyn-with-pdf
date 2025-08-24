"""
Application Restart Script
Restarts the Audio-PDF Synchronization Tool with fixed video renderer
"""

import subprocess
import sys
import os
import time

def main():
    print("🔄 Restarting Audio-PDF Synchronization Tool")
    print("📝 With Fixed Video Renderer")
    print("=" * 50)
    
    print("✅ Video renderer fixes applied:")
    print("   • Fixed PIL image format conversion issues")
    print("   • Improved frame preparation with robust error handling")
    print("   • Enhanced video creation with multiple codec fallbacks")
    print("   • Added proper preview frame error recovery")
    print("   • Implemented automatic frame resizing")
    
    print("\n🚀 Starting main application...")
    
    try:
        # Change to the application directory
        app_dir = os.path.dirname(os.path.abspath(__file__))
        os.chdir(app_dir)
        
        # Start the main application
        subprocess.run([sys.executable, "main_app.py"], check=True)
        
    except KeyboardInterrupt:
        print("\n⏹️ Application stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Application exited with error code: {e.returncode}")
    except Exception as e:
        print(f"\n❌ Error starting application: {str(e)}")
    
    print("\n👋 Application finished")

if __name__ == "__main__":
    main()