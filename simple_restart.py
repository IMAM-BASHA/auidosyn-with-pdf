"""
Simple Application Restart
Audio-PDF Synchronization Tool restart with fixed video renderer
"""

import subprocess
import sys
import os

def main():
    """Main restart function"""
    print("=== Audio-PDF Synchronization Tool Restart ===")
    print("Fixes Applied:")
    print("* PIL image format conversion issues fixed")
    print("* OpenCV video creation prioritized")
    print("* Enhanced error handling and recovery")
    print("* Unicode encoding issues resolved")
    print("=" * 50)
    
    try:
        # Change to the application directory
        app_dir = os.path.dirname(os.path.abspath(__file__))
        os.chdir(app_dir)
        
        # Start the main application
        print("Starting application...")
        subprocess.run([sys.executable, "main_app.py"], check=True)
        
    except KeyboardInterrupt:
        print("\\nApplication stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"\\nApplication exited with error code: {e.returncode}")
    except Exception as e:
        print(f"\\nError starting application: {str(e)}")
    
    print("\\nRestart completed")

if __name__ == "__main__":
    main()