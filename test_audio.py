"""
Audio Transcription Diagnostic Tool
Helps identify and fix audio transcription issues
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_audio_file(audio_path):
    """Test audio file and transcription"""
    
    print("🎵 Audio Transcription Diagnostic Tool")
    print("=" * 50)
    
    if not os.path.exists(audio_path):
        print(f"❌ Audio file not found: {audio_path}")
        return False
    
    print(f"📁 Testing audio file: {os.path.basename(audio_path)}")
    print(f"📏 File size: {os.path.getsize(audio_path) / (1024*1024):.1f} MB")
    
    try:
        # Test basic audio loading
        print("\n🔧 Step 1: Testing audio loading...")
        from audio_processor import AudioProcessor
        
        processor = AudioProcessor(audio_path)
        duration = processor.get_audio_duration()
        print(f"✅ Audio loaded successfully")
        print(f"⏱️  Duration: {duration:.1f} seconds ({duration/60:.1f} minutes)")
        
        # Test audio segment
        if hasattr(processor, 'audio_segment') and processor.audio_segment:
            segment = processor.audio_segment
            print(f"🔊 Channels: {segment.channels}")
            print(f"📊 Sample rate: {segment.frame_rate} Hz")
            print(f"🎚️  Sample width: {segment.sample_width} bytes")
        
        # Test transcription
        print("\n🔧 Step 2: Testing transcription...")
        
        # Try with tiny model first (faster)
        try:
            print("Trying Whisper 'tiny' model...")
            words = processor.transcribe_with_whisper("tiny")
            
            if words:
                print(f"✅ Transcription successful: {len(words)} words")
                
                # Show sample
                sample_words = [w["word"] for w in words[:15]]
                print(f"📝 Sample text: {' '.join(sample_words)}...")
                
                # Show timing info
                if len(words) > 0:
                    first_word = words[0]
                    last_word = words[-1]
                    print(f"⏰ First word: '{first_word['word']}' at {first_word['start']:.1f}s")
                    print(f"⏰ Last word: '{last_word['word']}' at {last_word['end']:.1f}s")
                
                return True
            else:
                print("❌ Transcription returned no words")
                
        except Exception as e:
            print(f"❌ Transcription failed: {str(e)}")
            import traceback
            traceback.print_exc()
        
        # If tiny model failed, try base model
        print("\n🔧 Step 3: Trying 'base' model...")
        try:
            words = processor.transcribe_with_whisper("base")
            if words:
                print(f"✅ Base model successful: {len(words)} words")
                return True
            else:
                print("❌ Base model returned no words")
        except Exception as e:
            print(f"❌ Base model failed: {str(e)}")
        
        return False
        
    except Exception as e:
        print(f"❌ Audio processor failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def suggest_solutions():
    """Suggest solutions for common issues"""
    print("\n💡 Troubleshooting Suggestions:")
    print("=" * 50)
    
    print("1. 🎤 Audio Quality Issues:")
    print("   - Ensure audio contains clear speech")
    print("   - Avoid background noise or music")
    print("   - Use audio files under 10 minutes for testing")
    
    print("\n2. 📁 File Format Issues:")
    print("   - Supported: WAV, MP3, M4A, OGG, FLAC")
    print("   - Convert to WAV if having issues: ffmpeg -i input.mp3 output.wav")
    
    print("\n3. 🧠 Model Issues:")
    print("   - Whisper models: tiny, base, small, medium, large")
    print("   - Try smaller models first (tiny -> base -> small)")
    print("   - Reinstall Whisper: pip install --upgrade openai-whisper")
    
    print("\n4. 💾 Memory Issues:")
    print("   - Large files may need more RAM")
    print("   - Try shorter audio clips first")
    print("   - Close other applications")
    
    print("\n5. 🌐 Network Issues:")
    print("   - Whisper downloads models on first use")
    print("   - Ensure stable internet connection")
    print("   - Models are cached after first download")

def main():
    """Main diagnostic function"""
    
    print("Please provide the path to your audio file:")
    
    # Try to find audio file from recent runs
    possible_paths = [
        "C:/Users/IMAM/Downloads/chapter-1-explosions-and-con-british-female-2025-08-23.wav",
        "sample.wav",
        "test.wav",
        "audio.wav"
    ]
    
    audio_path = None
    for path in possible_paths:
        if os.path.exists(path):
            audio_path = path
            break
    
    if audio_path:
        print(f"Found audio file: {audio_path}")
        test_success = test_audio_file(audio_path)
    else:
        print("No audio file found automatically.")
        audio_path = input("Enter audio file path: ").strip('"')
        
        if audio_path and os.path.exists(audio_path):
            test_success = test_audio_file(audio_path)
        else:
            print("❌ Invalid audio file path")
            test_success = False
    
    suggest_solutions()
    
    if test_success:
        print("\n🎉 Audio processing working! You can now use the main application.")
    else:
        print("\n⚠️  Audio processing needs attention. Please try the suggestions above.")
    
    print("\nPress Enter to exit...")
    input()

if __name__ == "__main__":
    main()