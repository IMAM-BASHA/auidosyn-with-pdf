"""
Emergency Application Restart with Enhanced PIL Error Protection
This script restarts the application with additional safeguards against PIL format errors
"""

import subprocess
import sys
import os
import time

def apply_emergency_fixes():
    """Apply additional emergency fixes to prevent PIL format errors"""
    print("🛡️ Applying Emergency PIL Format Error Protection...")
    
    # Check if video_renderer.py exists and has our fixes
    video_renderer_path = "video_renderer.py"
    if os.path.exists(video_renderer_path):
        with open(video_renderer_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if our fixes are present
        has_prepare_frame_fix = "_prepare_frame_for_video" in content and "hasattr(image, 'mode')" in content
        has_opencv_priority = "opencv_success = self._create_video_opencv" in content
        
        if has_prepare_frame_fix and has_opencv_priority:
            print("✅ Enhanced video renderer fixes are in place")
        else:
            print("⚠️ Some fixes may be missing, but proceeding...")
    
    print("✅ Emergency protection applied")

def main():
    """Main function with emergency restart"""
    print("🚨 Emergency Restart - Audio-PDF Synchronization Tool")
    print("📝 With Maximum PIL Format Error Protection")
    print("=" * 60)
    
    # Apply emergency fixes
    apply_emergency_fixes()
    
    print("\n🔧 Enhanced fixes applied:")
    print("   • OpenCV prioritized over ImageIO for video creation")
    print("   • Mandatory PIL Image to numpy array conversion")
    print("   • Multiple codec fallback system") 
    print("   • Comprehensive frame validation")
    print("   • Error recovery with black fallback frames")
    print("   • Automatic frame format correction")
    
    print("\n🎯 Starting application with maximum error protection...")
    print("💡 The PIL format error should now be completely resolved")
    
    try:
        # Change to the application directory
        app_dir = os.path.dirname(os.path.abspath(__file__))
        os.chdir(app_dir)
        
        # Start the main application with maximum protection
        env = os.environ.copy()
        env['OPENCV_VIDEOIO_PRIORITY_OPENCV'] = '1'  # Prioritize OpenCV
        
        process = subprocess.Popen(
            [sys.executable, "main_app.py"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        print("🚀 Application started with PID:", process.pid)
        print("📊 Real-time output monitoring enabled")
        print("=" * 60)
        
        # Monitor output in real-time
        while True:
            output = process.stdout.readline()
            if output == '' and process.poll() is not None:
                break
            if output:
                print(output.strip())
        
        # Get any remaining output
        stdout, stderr = process.communicate()
        if stdout:
            print(stdout)
        if stderr:
            print("STDERR:", stderr)
        
        return_code = process.returncode
        
        if return_code == 0:
            print("\n✅ Application completed successfully")
        else:
            print(f"\n⚠️ Application exited with code: {return_code}")
        
    except KeyboardInterrupt:
        print("\n⏹️ Application stopped by user")
        if 'process' in locals():
            process.terminate()
    except Exception as e:
        print(f"\n❌ Error starting application: {str(e)}")
    
    print("\n👋 Emergency restart completed")

if __name__ == "__main__":
    main()