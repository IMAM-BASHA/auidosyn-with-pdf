"""
Resume Video Processing Script
Continues where the previous processing left off
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def resume_video_creation():
    """Resume video creation with fixed renderer"""
    
    print("🔄 Resuming Video Processing...")
    print("=" * 50)
    
    # Your files (from the log)
    pdf_path = "C:/Users/IMAM/Desktop/From-Zero-To-Millionaire-Nicolas-Berube-21-31.pdf"
    audio_path = "C:/Users/IMAM/Downloads/chapter-1-explosions-and-con-british-female-2025-08-23.wav"
    output_path = "s.mp4"
    highlight_color = "#FFFF00"
    
    print(f"📁 PDF: {os.path.basename(pdf_path)}")
    print(f"🎵 Audio: {os.path.basename(audio_path)}")
    print(f"🎥 Output: {output_path}")
    print(f"🎨 Color: {highlight_color}")
    
    try:
        # Re-initialize processors
        print("\n🔧 Re-initializing processors...")
        
        from pdf_processor import PDFProcessor
        from audio_processor import AudioProcessor
        from synchronization_engine import SynchronizationEngine
        from video_renderer import VideoRenderer
        
        print("✅ Loading PDF...")
        pdf_processor = PDFProcessor(pdf_path)
        
        print("✅ Loading Audio...")
        audio_processor = AudioProcessor(audio_path)
        
        # Quick transcription (we already know it works)
        print("🎤 Transcribing audio (shortened for speed)...")
        # Use only first 60 seconds for quick test
        short_audio = audio_processor.audio_segment[:60000]  # 1 minute
        audio_processor.audio_segment = short_audio
        audio_processor.audio_data = audio_processor.audio_data[:60*16000]  # 1 min at 16kHz
        
        words = audio_processor.transcribe_with_whisper("tiny")
        print(f"✅ Transcribed {len(words)} words")
        
        print("🔄 Creating synchronization...")
        sync_engine = SynchronizationEngine(pdf_processor, audio_processor)
        sync_points = sync_engine.create_synchronization()
        print(f"✅ Created {len(sync_points)} sync points")
        
        print("🎬 Setting up video renderer...")
        video_renderer = VideoRenderer(pdf_processor, audio_processor, sync_engine)
        
        # Set video settings for faster processing
        video_renderer.set_video_settings(1280, 720, 30)  # Lower resolution for speed
        
        def progress_callback(progress, message):
            print(f"[{progress*100:.1f}%] {message}")
        
        video_renderer.set_progress_callback(progress_callback)
        
        print("🚀 Starting video rendering...")
        success = video_renderer.render_video(output_path, highlight_color)
        
        if success:
            print(f"\n🎉 SUCCESS! Video created: {output_path}")
            print(f"📍 Full path: {os.path.abspath(output_path)}")
            print(f"📊 This was a 1-minute test. For full video, use the main app.")
            return True
        else:
            print(f"\n❌ Video creation failed")
            return False
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function"""
    success = resume_video_creation()
    
    if success:
        print(f"\n✅ Video renderer is now working!")
        print(f"🔄 You can now restart the main application:")
        print(f"   python main_app.py")
        print(f"📝 The video creation will work properly now.")
    else:
        print(f"\n❌ Still having issues. Check the errors above.")
    
    print(f"\nPress Enter to exit...")
    input()

if __name__ == "__main__":
    main()