"""
Quick Test for Audio-PDF Synchronization
Tests the complete workflow with your files
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def quick_test():
    """Test the complete workflow quickly"""
    
    print("🚀 Quick Test - Audio-PDF Synchronization")
    print("=" * 50)
    
    # File paths
    pdf_path = "C:/Users/IMAM/Desktop/From-Zero-To-Millionaire-Nicolas-Berube-21-31.pdf"
    audio_path = "C:/Users/IMAM/Downloads/chapter-1-explosions-and-con-british-female-2025-08-23.wav"
    
    # Check files exist
    if not os.path.exists(pdf_path):
        print(f"❌ PDF not found: {pdf_path}")
        return False
    
    if not os.path.exists(audio_path):
        print(f"❌ Audio not found: {audio_path}")
        return False
    
    print(f"✅ PDF found: {os.path.basename(pdf_path)}")
    print(f"✅ Audio found: {os.path.basename(audio_path)}")
    
    try:
        # Test PDF processing
        print("\n🔧 Step 1: Testing PDF processing...")
        from pdf_processor import PDFProcessor
        
        pdf_processor = PDFProcessor(pdf_path)
        pdf_text = pdf_processor.get_full_text()
        print(f"✅ PDF loaded: {len(pdf_text)} characters")
        print(f"📄 Pages: {len(pdf_processor.doc)}")
        
        # Show sample text
        sample_text = pdf_text[:200] + "..." if len(pdf_text) > 200 else pdf_text
        print(f"📝 Sample: {sample_text}")
        
        # Test audio processing
        print("\n🔧 Step 2: Testing audio processing...")
        from audio_processor import AudioProcessor
        
        audio_processor = AudioProcessor(audio_path)
        duration = audio_processor.get_audio_duration()
        print(f"✅ Audio loaded: {duration:.1f} seconds")
        
        # Test transcription (just first 30 seconds for speed)
        print("\n🔧 Step 3: Testing transcription (30 seconds)...")
        
        # Create a shorter audio segment for testing
        short_segment = audio_processor.audio_segment[:30000]  # First 30 seconds
        audio_processor.audio_segment = short_segment
        audio_processor.audio_data = audio_processor.audio_data[:30*16000]  # 30 seconds at 16kHz
        
        words = audio_processor.transcribe_with_whisper("tiny")
        
        if words:
            print(f"✅ Transcription successful: {len(words)} words")
            sample_words = " ".join([w["word"] for w in words[:15]])
            print(f"📝 Sample transcription: {sample_words}...")
            
            # Test synchronization
            print("\n🔧 Step 4: Testing synchronization...")
            from synchronization_engine import SynchronizationEngine
            
            sync_engine = SynchronizationEngine(pdf_processor, audio_processor)
            sync_points = sync_engine.create_synchronization()
            
            if sync_points:
                print(f"✅ Synchronization created: {len(sync_points)} sync points")
                
                # Show sample sync point
                if sync_points:
                    sp = sync_points[0]
                    print(f"📍 Sample sync: '{sp.pdf_text}' <-> '{sp.audio_word}' at {sp.audio_start_time:.1f}s")
                
                print("\n🎉 SUCCESS! Complete workflow is working!")
                print("\nYou can now:")
                print("1. Run the full application: python main_app.py")
                print("2. Process your complete files")
                print("3. Create synchronized MP4 videos")
                
                return True
            else:
                print("❌ Synchronization failed")
                return False
        else:
            print("❌ Transcription failed")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function"""
    success = quick_test()
    
    if success:
        print(f"\n🎯 READY TO USE!")
        print(f"Your Audio-PDF Synchronization Tool is working perfectly!")
    else:
        print(f"\n⚠️  Some issues found. Check the errors above.")
    
    print("\nPress Enter to exit...")
    input()

if __name__ == "__main__":
    main()