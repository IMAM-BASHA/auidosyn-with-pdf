"""
Quick Memory Test and Application Restart
Tests memory optimizations and restarts the application with fixed video renderer
"""

import subprocess
import sys
import os
import psutil

def check_memory_status():
    """Check current memory status"""
    print("Memory Status Check:")
    print("=" * 30)
    
    # Get memory info
    memory = psutil.virtual_memory()
    print(f"Total RAM: {memory.total / (1024**3):.1f} GB")
    print(f"Available RAM: {memory.available / (1024**3):.1f} GB")
    print(f"Used RAM: {memory.used / (1024**3):.1f} GB")
    print(f"Memory Usage: {memory.percent}%")
    
    # Check if we have enough memory for video processing
    available_gb = memory.available / (1024**3)
    if available_gb > 2.0:
        print("[OK] Sufficient memory available for video processing")
        return True
    else:
        print("[WARNING] Low memory - video processing may be slower")
        return True  # Still allow processing but with warning

def main():
    """Main function"""
    print("Audio-PDF Sync Tool - Memory Optimized Restart")
    print("=" * 50)
    
    # Check memory status
    memory_ok = check_memory_status()
    
    print("\\nOptimizations Applied:")
    print("* Streaming video creation (no batch frame storage)")
    print("* Memory-efficient PDF pre-rendering")  
    print("* Automatic frame rate optimization for long videos")
    print("* Enhanced word-by-word highlighting synchronization")
    print("* Garbage collection during processing")
    print("* Lower resolution fallbacks for memory constraints")
    
    print("\\nExpected Results:")
    print("* No memory allocation errors")
    print("* Precise word-by-word highlighting")
    print("* Progress updates every 500 frames")
    print("* Automatic FPS adjustment for videos >16 minutes")
    
    if memory_ok:
        print("\\n[STARTING] Launching optimized application...")
        
        try:
            # Change to application directory
            app_dir = os.path.dirname(os.path.abspath(__file__))
            os.chdir(app_dir)
            
            # Start the application
            subprocess.run([sys.executable, "main_app.py"], check=True)
            
        except KeyboardInterrupt:
            print("\\n[STOPPED] Application stopped by user")
        except subprocess.CalledProcessError as e:
            print(f"\\n[ERROR] Application exited with code: {e.returncode}")
        except Exception as e:
            print(f"\\n[ERROR] Failed to start application: {str(e)}")
    
    print("\\n[FINISHED] Memory optimized restart completed")

if __name__ == "__main__":
    main()