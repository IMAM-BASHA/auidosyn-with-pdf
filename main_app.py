"""
Main Application for Audio-PDF Synchronization Tool
Integrates all modules and provides complete functionality
"""

import os
import sys
import threading
import time
import traceback
from typing import Optional, Dict, Any
import json

# Import all custom modules
from pdf_processor import PDFProcessor
from audio_processor import AudioProcessor
from synchronization_engine import SynchronizationEngine
from video_renderer import VideoRenderer
from gui_interface import MainGUI

class AudioPDFSyncApp:
    """Main application class that coordinates all components"""
    
    def __init__(self):
        """Initialize the main application"""
        self.pdf_processor = None
        self.audio_processor = None
        self.sync_engine = None
        self.video_renderer = None
        self.gui = None
        
        # Application state
        self.is_playing = False
        self.current_time = 0.0
        self.playback_thread = None
        self.playback_speed = 1.0
        
        # Settings
        self.settings = {
            "video_width": 1920,
            "video_height": 1080,
            "video_fps": 30,
            "highlight_fade_duration": 0.3,
            "transcription_method": "auto"  # auto, whisper, speech_recognition
        }
        
        self.load_settings()
    
    def load_settings(self):
        """Load application settings from file"""
        settings_file = "app_settings.json"
        if os.path.exists(settings_file):
            try:
                with open(settings_file, 'r') as f:
                    self.settings.update(json.load(f))
            except Exception as e:
                print(f"Error loading settings: {e}")
    
    def save_settings(self):
        """Save application settings to file"""
        try:
            with open("app_settings.json", 'w') as f:
                json.dump(self.settings, f, indent=2)
        except Exception as e:
            print(f"Error saving settings: {e}")
    
    def run(self):
        """Run the main application"""
        try:
            # Create and configure GUI
            self.gui = MainGUI()
            
            # Set up GUI callbacks
            self.setup_gui_callbacks()
            
            # Start GUI main loop
            self.gui.mainloop()
            
        except Exception as e:
            print(f"Application error: {str(e)}")
            traceback.print_exc()
    
    def setup_gui_callbacks(self):
        """Set up callbacks between GUI and application logic"""
        
        # Processing callbacks
        self.gui.set_callback("start_processing", self.start_processing)
        
        # Playback callbacks
        self.gui.set_callback("play_pause", self.toggle_playback)
        self.gui.set_callback("stop", self.stop_playback)
        self.gui.set_callback("seek", self.seek_to_time)
        self.gui.set_callback("speed_change", self.set_playback_speed)
    
    def start_processing(self, pdf_path: str, audio_path: str, output_path: str, highlight_color: str):
        """Start the complete processing workflow"""
        try:
            self.log_message("Starting processing workflow...")
            
            # Step 1: Load and process PDF
            self.log_message("Loading PDF file...")
            self.pdf_processor = PDFProcessor(pdf_path)
            self.pdf_processor.extract_text_with_positions()
            
            pdf_text = self.pdf_processor.get_full_text()
            self.log_message(f"PDF loaded: {len(pdf_text)} characters extracted")
            
            # Step 2: Load and process audio
            self.log_message("Loading audio file...")
            self.audio_processor = AudioProcessor(audio_path)
            
            # Step 3: Transcribe audio
            self.log_message("Transcribing audio (this may take a while)...")
            transcription_method = self.settings.get("transcription_method", "auto")
            
            try:
                words = self.audio_processor.transcribe_audio(transcription_method)
            except Exception as e:
                self.log_message(f"Transcription error: {str(e)}")
                # Try fallback method
                if transcription_method == "auto":
                    self.log_message("Trying fallback transcription method...")
                    try:
                        words = self.audio_processor.transcribe_with_whisper("tiny")  # Use smaller model
                    except Exception as e2:
                        self.log_message(f"Fallback transcription also failed: {str(e2)}")
                        words = []
                else:
                    words = []
            
            if not words:
                # Create a more helpful error message
                error_msg = (
                    "Audio transcription failed or returned no results.\n\n"
                    "Possible solutions:\n"
                    "1. Check if your audio file contains clear speech\n"
                    "2. Try a shorter audio file (< 5 minutes) for testing\n"
                    "3. Ensure audio is in a supported format (WAV, MP3, M4A)\n"
                    "4. Check if Whisper model downloaded correctly\n"
                    "5. Try running: pip install --upgrade openai-whisper"
                )
                raise Exception(error_msg)
            
            self.log_message(f"Audio transcribed: {len(words)} words found")
            if words:
                # Show sample of transcribed text
                sample_text = " ".join([w["word"] for w in words[:20]])
                self.log_message(f"Sample transcription: {sample_text}...")
            
            # Set audio duration in GUI
            audio_duration = self.audio_processor.get_audio_duration()
            self.gui.set_audio_duration(audio_duration)
            
            # Step 4: Create synchronization
            self.log_message("Creating audio-text synchronization...")
            self.sync_engine = SynchronizationEngine(self.pdf_processor, self.audio_processor)
            sync_points = self.sync_engine.create_synchronization()
            
            if not sync_points:
                raise Exception("Synchronization failed - no matching points found")
            
            self.log_message(f"Synchronization created: {len(sync_points)} sync points")
            
            # Show synchronization quality info
            timeline_info = self.sync_engine.get_timeline_info()
            if timeline_info:
                avg_confidence = timeline_info.get('confidence_stats', {}).get('average', 0)
                self.log_message(f"Average sync confidence: {avg_confidence:.2f}")
                pages_covered = timeline_info.get('pages_involved', [])
                self.log_message(f"Pages with audio sync: {len(pages_covered)} of {len(self.pdf_processor.doc)}")
            
            # Step 5: Set up video renderer
            self.log_message("Setting up video renderer...")
            self.video_renderer = VideoRenderer(
                self.pdf_processor, 
                self.audio_processor, 
                self.sync_engine
            )
            
            # Configure video settings
            self.video_renderer.set_video_settings(
                self.settings["video_width"],
                self.settings["video_height"],
                self.settings["video_fps"]
            )
            
            # Set progress callback for video rendering
            self.video_renderer.set_progress_callback(self.on_video_progress)
            
            # Step 6: Render video
            self.log_message("Starting video rendering...")
            success = self.video_renderer.render_video(output_path, highlight_color)
            
            if success:
                self.log_message(f"[SUCCESS] Processing completed successfully!")
                self.log_message(f"Video saved to: {output_path}")
                
                # Verify file was actually created
                if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                    file_size = os.path.getsize(output_path) / (1024 * 1024)  # Size in MB
                    self.log_message(f"Video file size: {file_size:.1f} MB")
                    self.log_message("Video rendering and saving completed successfully!")
                    
                    # Enable preview functionality
                    self.start_preview_mode()
                    
                    # Show success message
                    import tkinter.messagebox as messagebox
                    messagebox.showinfo(
                        "Success", 
                        f"Video saved successfully!\n\nLocation: {output_path}\nSize: {file_size:.1f} MB\n\nYou can now play the video to see synchronized highlighting."
                    )
                else:
                    self.log_message("[WARNING] Video file was not created or is empty")
                    success = False
                
            else:
                self.log_message("[ERROR] Video rendering failed")
                
        except Exception as e:
            error_msg = f"Processing failed: {str(e)}"
            self.log_message(f"[ERROR] {error_msg}")
            print(f"Error details: {traceback.format_exc()}")
    
    def start_preview_mode(self):
        """Enable preview mode after successful processing"""
        if not all([self.pdf_processor, self.audio_processor, self.sync_engine, self.video_renderer]):
            return
        
        self.log_message("Preview mode enabled - use playback controls")
        
        # Show initial frame
        self.update_preview_frame(0.0)
    
    def update_preview_frame(self, current_time: float):
        """Update the PDF preview with current highlighting"""
        if not self.video_renderer:
            return
        
        try:
            # Create preview frame
            preview_image = self.video_renderer.create_preview_frame(
                current_time, 
                self.gui.selected_color
            )
            
            # Update GUI
            self.gui.update_pdf_preview(preview_image)
            
        except Exception as e:
            print(f"Error updating preview: {e}")
    
    def toggle_playback(self, is_playing: bool):
        """Toggle playback state"""
        self.is_playing = is_playing
        
        if is_playing:
            self.start_playback_thread()
        else:
            self.stop_playback_thread()
    
    def start_playback_thread(self):
        """Start playback in a separate thread"""
        if self.playback_thread and self.playback_thread.is_alive():
            return
        
        self.playback_thread = threading.Thread(target=self.playback_loop)
        self.playback_thread.daemon = True
        self.playback_thread.start()
    
    def playback_loop(self):
        """Main playback loop"""
        last_time = time.time()
        
        while self.is_playing:
            current_real_time = time.time()
            delta_time = (current_real_time - last_time) * self.playback_speed
            
            self.current_time += delta_time
            
            # Update GUI
            self.gui.update_playback_time(self.current_time)
            self.update_preview_frame(self.current_time)
            
            # Check if we've reached the end
            if (self.audio_processor and 
                self.current_time >= self.audio_processor.get_audio_duration()):
                self.stop_playback()
                break
            
            last_time = current_real_time
            time.sleep(1.0 / 60.0)  # 60 FPS update rate
    
    def stop_playback(self):
        """Stop playback"""
        self.is_playing = False
        self.stop_playback_thread()
    
    def stop_playback_thread(self):
        """Stop the playback thread"""
        if self.playback_thread and self.playback_thread.is_alive():
            self.playback_thread.join(timeout=1.0)
    
    def seek_to_time(self, target_time: float):
        """Seek to specific time"""
        self.current_time = target_time
        self.update_preview_frame(target_time)
    
    def set_playback_speed(self, speed: float):
        """Set playback speed"""
        self.playback_speed = speed
    
    def on_video_progress(self, progress: float, message: str):
        """Handle video rendering progress updates"""
        if self.gui:
            # Update GUI in the main thread
            self.gui.log_message(f"[{progress*100:.1f}%] {message}")
            # Force GUI update
            self.gui.update()
        else:
            print(f"[{progress*100:.1f}%] {message}")
    
    def log_message(self, message: str):
        """Log message to GUI"""
        if self.gui:
            self.gui.log_message(message)
        else:
            print(message)
    
    def cleanup(self):
        """Clean up resources"""
        try:
            # Stop playback
            self.stop_playback()
            
            # Close processors
            if self.pdf_processor:
                self.pdf_processor.close()
            
            # Save settings
            self.save_settings()
            
        except Exception as e:
            print(f"Cleanup error: {e}")

def check_dependencies():
    """Check if all required dependencies are available"""
    missing_deps = []
    warnings = []
    
    # Core dependencies
    try:
        import fitz
    except ImportError:
        missing_deps.append("PyMuPDF (PDF processing)")
    
    # Check for at least one transcription method
    has_transcription = False
    
    try:
        import speech_recognition
        has_transcription = True
        print("[OK] SpeechRecognition available")
    except ImportError:
        warnings.append("SpeechRecognition not available (expected on Python 3.13)")
    
    try:
        import whisper
        has_transcription = True
        print("[OK] OpenAI Whisper available")
    except ImportError:
        warnings.append("OpenAI Whisper not available")
    
    if not has_transcription:
        missing_deps.append("Speech recognition (install openai-whisper)")
    
    # Other core dependencies
    core_deps = [
        ("pydub", "Audio processing"),
        ("cv2", "Video processing (opencv-python)"),
        ("moviepy", "Video creation"),
        ("customtkinter", "Modern GUI"),
        ("PIL", "Image processing (Pillow)"),
        ("numpy", "Numerical computing"),
        ("scipy", "Scientific computing")
    ]
    
    for module_name, description in core_deps:
        try:
            __import__(module_name)
        except ImportError:
            missing_deps.append(f"{description} ({module_name})")
    
    # Show warnings
    if warnings:
        print("⚠️  Warnings:")
        for warning in warnings:
            print(f"  - {warning}")
    
    if missing_deps:
        print("❌ Missing critical dependencies:")
        for dep in missing_deps:
            print(f"  - {dep}")
        print("\nTo install dependencies:")
        print("  python install_python313.py   # For Python 3.13")
        print("  python setup.py               # For older Python versions")
        return False
    else:
        print("All critical dependencies are available")
        return True

def main():
    """Main entry point"""
    print("Audio-PDF Synchronization Tool")
    print("=" * 40)
    
    # Check dependencies
    if not check_dependencies():
        input("Press Enter to exit...")
        return
    
    try:
        # Create and run application
        app = AudioPDFSyncApp()
        app.run()
        
    except KeyboardInterrupt:
        print("\nApplication interrupted by user")
    except Exception as e:
        print(f"Fatal error: {str(e)}")
        traceback.print_exc()
    finally:
        # Cleanup
        try:
            if 'app' in locals():
                app.cleanup()
        except:
            pass

if __name__ == "__main__":
    main()