"""
Automatic Restart Script for Audio-PDF Synchronization
Restarts processing from where it left off with fixed video renderer
"""

import os
import sys
import time
import threading

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def auto_restart_processing():
    """Automatically restart the main application with your files pre-loaded"""
    
    print("🔄 Auto-Restarting Audio-PDF Synchronization...")
    print("=" * 60)
    
    try:
        # Import the main application
        from main_app import AudioPDFSyncApp
        
        print("✅ Initializing application...")
        app = AudioPDFSyncApp()
        
        # Set your file paths
        pdf_path = r"C:\Users\IMAM\Desktop\From-Zero-To-Millionaire-Nicolas-Berube-21-31.pdf"
        audio_path = r"C:\Users\IMAM\Downloads\chapter-1-explosions-and-con-british-female-2025-08-23.wav"
        output_path = "s.mp4"
        highlight_color = "#FFFF00"
        
        print("📁 Files configured:")
        print(f"   PDF: {os.path.basename(pdf_path)}")
        print(f"   Audio: {os.path.basename(audio_path)}")
        print(f"   Output: {output_path}")
        print(f"   Color: {highlight_color}")
        
        # Create GUI
        print("🖥️ Starting GUI...")
        app.gui = app.MainGUI()
        
        # Pre-fill the file paths in GUI
        app.gui.pdf_path = pdf_path
        app.gui.audio_path = audio_path
        app.gui.output_path = output_path
        app.gui.selected_color = highlight_color
        
        # Update GUI fields
        app.gui.pdf_entry.delete(0, 'end')
        app.gui.pdf_entry.insert(0, os.path.basename(pdf_path))
        
        app.gui.audio_entry.delete(0, 'end')
        app.gui.audio_entry.insert(0, os.path.basename(audio_path))
        
        app.gui.output_entry.delete(0, 'end')
        app.gui.output_entry.insert(0, output_path)
        
        # Log ready message
        app.gui.log_message("✅ Files pre-loaded and ready!")
        app.gui.log_message("🔧 Video renderer has been fixed!")
        app.gui.log_message("🚀 Click 'Start Processing' to continue")
        
        # Set up the processing callback
        def auto_process():
            """Auto-start processing after GUI is ready"""
            time.sleep(2)  # Wait for GUI to fully load
            if all([app.gui.pdf_path, app.gui.audio_path, app.gui.output_path]):
                app.gui.log_message("🔄 Auto-starting processing...")
                app.start_processing(
                    app.gui.pdf_path,
                    app.gui.audio_path,
                    app.gui.output_path,
                    app.gui.selected_color
                )
        
        # Start auto-processing in background
        auto_thread = threading.Thread(target=auto_process)
        auto_thread.daemon = True
        auto_thread.start()
        
        # Run the GUI
        print("🎬 Starting processing automatically...")
        app.gui.mainloop()
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        print("\n🔧 Fallback: Starting normal GUI...")
        try:
            import subprocess
            subprocess.run([sys.executable, "main_app.py"])
        except:
            print("❌ Could not start fallback GUI")

def main():
    """Main entry point"""
    print("🎥 Audio-PDF Synchronization - Auto Restart")
    print("This will automatically continue your processing with the fixed video renderer.")
    print()
    
    auto_restart_processing()

if __name__ == "__main__":
    main()