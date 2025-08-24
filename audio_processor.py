"""
Audio Processing Module for Audio-PDF Synchronization
Handles audio loading, speech recognition with timestamps, and audio-text alignment
"""

# Handle Python 3.13 compatibility issues
try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError as e:
    print(f"SpeechRecognition not available: {e}")
    print("This is expected on Python 3.13. Using Whisper for transcription.")
    SR_AVAILABLE = False
    sr = None

import pydub
from pydub import AudioSegment
import numpy as np
import librosa
import soundfile as sf
from typing import List, Dict, Tuple, Optional
import os
import json
import threading
from concurrent.futures import ThreadPoolExecutor
import tempfile
import wave

# Try to import whisper for better accuracy (required on Python 3.13)
try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    if not SR_AVAILABLE:
        print("WARNING: Neither Whisper nor SpeechRecognition available!")
        print("Please install OpenAI Whisper: pip install openai-whisper")

class AudioProcessor:
    def __init__(self, audio_path: str):
        """Initialize audio processor with path to audio file"""
        self.audio_path = audio_path
        self.audio_segment = None
        self.sample_rate = 16000  # Standard sample rate for speech recognition
        self.audio_data = None
        self.transcription_results = []
        self.word_timestamps = []
        self.load_audio()
    
    def load_audio(self):
        """Load audio file and convert to appropriate format"""
        try:
            # Load audio using pydub (supports many formats)
            self.audio_segment = AudioSegment.from_file(self.audio_path)
            
            # Convert to mono and standard sample rate
            self.audio_segment = self.audio_segment.set_channels(1)
            self.audio_segment = self.audio_segment.set_frame_rate(self.sample_rate)
            
            # Get numpy array for processing
            self.audio_data = np.array(self.audio_segment.get_array_of_samples(), dtype=np.float32)
            self.audio_data = self.audio_data / np.max(np.abs(self.audio_data))  # Normalize
            
            print(f"Successfully loaded audio: {self.audio_path}")
            print(f"Duration: {len(self.audio_segment) / 1000:.2f} seconds")
            print(f"Sample rate: {self.sample_rate} Hz")
            
        except Exception as e:
            raise Exception(f"Failed to load audio: {str(e)}")
    
    def transcribe_with_whisper(self, model_name: str = "base") -> List[Dict]:
        """Transcribe audio using OpenAI Whisper (if available)"""
        if not WHISPER_AVAILABLE:
            raise Exception("Whisper is not available. Please install it with: pip install openai-whisper")
        
        try:
            print(f"Loading Whisper model: {model_name}")
            # Load Whisper model
            model = whisper.load_model(model_name)
            
            # Instead of using temporary file, try direct audio array approach
            print("Converting audio for Whisper...")
            
            # Get audio as numpy array
            if hasattr(self, 'audio_data') and self.audio_data is not None:
                # Use the numpy array directly
                audio_array = self.audio_data
                print(f"Using direct audio array: {audio_array.shape} samples")
                
                print("Starting Whisper transcription...")
                # Transcribe using numpy array directly
                result = model.transcribe(audio_array, word_timestamps=True, verbose=True)
                
            else:
                # Fallback: try with temporary file but handle FFmpeg issue
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                    print(f"Converting audio to temporary file: {temp_file.name}")
                    
                    # Export as WAV with specific settings
                    self.audio_segment.export(
                        temp_file.name, 
                        format="wav",
                        parameters=["-ac", "1", "-ar", "16000"]  # Mono, 16kHz
                    )
                    
                    print("Starting Whisper transcription...")
                    # Try transcription
                    try:
                        result = model.transcribe(temp_file.name, word_timestamps=True, verbose=True)
                    except Exception as ffmpeg_error:
                        print(f"FFmpeg error detected: {ffmpeg_error}")
                        # Try loading the file as numpy array manually
                        import wave
                        with wave.open(temp_file.name, 'rb') as wav_file:
                            frames = wav_file.readframes(-1)
                            audio_array = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
                            result = model.transcribe(audio_array, word_timestamps=True, verbose=True)
                    
                    # Clean up temp file
                    try:
                        os.unlink(temp_file.name)
                    except:
                        pass
            
            print(f"Transcription completed. Result keys: {result.keys()}")
            
            # Extract word-level timestamps
            words_with_timestamps = []
            
            if "segments" in result:
                print(f"Found {len(result['segments'])} segments")
                for segment in result["segments"]:
                    if "words" in segment:
                        for word_info in segment["words"]:
                            words_with_timestamps.append({
                                "word": word_info["word"].strip(),
                                "start": word_info["start"],
                                "end": word_info["end"],
                                "confidence": word_info.get("probability", 1.0)
                            })
                    else:
                        # Fallback: estimate word timing within segment
                        segment_text = segment["text"].strip()
                        if segment_text:
                            words = segment_text.split()
                            segment_duration = segment["end"] - segment["start"]
                            time_per_word = segment_duration / len(words) if words else 0
                            
                            for i, word in enumerate(words):
                                word_start = segment["start"] + (i * time_per_word)
                                word_end = segment["start"] + ((i + 1) * time_per_word)
                                words_with_timestamps.append({
                                    "word": word.strip(),
                                    "start": word_start,
                                    "end": word_end,
                                    "confidence": 0.8
                                })
            else:
                # Fallback: use full text and estimate timing
                if "text" in result and result["text"].strip():
                    full_text = result["text"].strip()
                    words = full_text.split()
                    audio_duration = self.get_audio_duration()
                    time_per_word = audio_duration / len(words) if words else 0
                    
                    for i, word in enumerate(words):
                        word_start = i * time_per_word
                        word_end = (i + 1) * time_per_word
                        words_with_timestamps.append({
                            "word": word.strip(),
                            "start": word_start,
                            "end": word_end,
                            "confidence": 0.7
                        })
            
            self.word_timestamps = words_with_timestamps
            self.transcription_results = result
            
            print(f"Whisper transcription completed. Found {len(words_with_timestamps)} words.")
            if words_with_timestamps:
                print(f"Sample words: {[w['word'] for w in words_with_timestamps[:10]]}")
            
            return words_with_timestamps
            
        except Exception as e:
            print(f"Whisper transcription failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    def transcribe_with_speech_recognition(self, chunk_duration: float = 30.0) -> List[Dict]:
        """Transcribe audio using SpeechRecognition library with chunking"""
        if not SR_AVAILABLE:
            raise Exception("SpeechRecognition is not available on Python 3.13. Please use Whisper instead.")
        
        recognizer = sr.Recognizer()
        words_with_timestamps = []
        
        try:
            # Split audio into chunks for processing
            chunk_length_ms = int(chunk_duration * 1000)
            chunks = []
            
            for i in range(0, len(self.audio_segment), chunk_length_ms):
                chunk = self.audio_segment[i:i + chunk_length_ms]
                chunks.append({
                    "audio": chunk,
                    "start_time": i / 1000.0,
                    "end_time": (i + len(chunk)) / 1000.0
                })
            
            print(f"Processing {len(chunks)} audio chunks...")
            
            # Process chunks
            for chunk_info in chunks:
                chunk_audio = chunk_info["audio"]
                start_time = chunk_info["start_time"]
                
                # Convert chunk to wav format in memory
                with tempfile.NamedTemporaryFile(suffix=".wav") as temp_file:
                    chunk_audio.export(temp_file.name, format="wav")
                    
                    # Recognize speech
                    with sr.AudioFile(temp_file.name) as source:
                        audio_data = recognizer.record(source)
                        
                        try:
                            # Use Google Speech Recognition (free tier)
                            text = recognizer.recognize_google(audio_data)
                            
                            # Estimate word timestamps within chunk
                            words = text.split()
                            if words:
                                chunk_duration = chunk_info["end_time"] - start_time
                                time_per_word = chunk_duration / len(words)
                                
                                for i, word in enumerate(words):
                                    word_start = start_time + (i * time_per_word)
                                    word_end = start_time + ((i + 1) * time_per_word)
                                    
                                    words_with_timestamps.append({
                                        "word": word,
                                        "start": word_start,
                                        "end": word_end,
                                        "confidence": 0.8  # Estimated confidence
                                    })
                            
                        except sr.UnknownValueError:
                            print(f"Could not understand audio in chunk {start_time:.2f}-{chunk_info['end_time']:.2f}")
                        except sr.RequestError as e:
                            print(f"Error with speech recognition service: {e}")
            
            self.word_timestamps = words_with_timestamps
            print(f"Speech recognition completed. Found {len(words_with_timestamps)} words.")
            return words_with_timestamps
            
        except Exception as e:
            print(f"Speech recognition failed: {str(e)}")
            return []
    
    def transcribe_audio(self, method: str = "auto") -> List[Dict]:
        """Transcribe audio using the best available method"""
        if method == "auto":
            if WHISPER_AVAILABLE:
                print("Using Whisper for transcription...")
                return self.transcribe_with_whisper()
            elif SR_AVAILABLE:
                print("Using SpeechRecognition for transcription...")
                return self.transcribe_with_speech_recognition()
            else:
                raise Exception("No transcription method available. Please install 'openai-whisper' package.")
        elif method == "whisper":
            if not WHISPER_AVAILABLE:
                raise Exception("Whisper not available. Install with: pip install openai-whisper")
            return self.transcribe_with_whisper()
        elif method == "speech_recognition":
            if not SR_AVAILABLE:
                raise Exception("SpeechRecognition not available on Python 3.13. Use Whisper instead.")
            return self.transcribe_with_speech_recognition()
        else:
            raise ValueError("Invalid transcription method. Use 'auto', 'whisper', or 'speech_recognition'")
    
    def get_audio_segment(self, start_time: float, end_time: float) -> AudioSegment:
        """Extract audio segment between start and end times (in seconds)"""
        start_ms = int(start_time * 1000)
        end_ms = int(end_time * 1000)
        return self.audio_segment[start_ms:end_ms]
    
    def get_words_in_time_range(self, start_time: float, end_time: float) -> List[Dict]:
        """Get all words that fall within a time range"""
        words_in_range = []
        
        for word_info in self.word_timestamps:
            word_start = word_info["start"]
            word_end = word_info["end"]
            
            # Check if word overlaps with time range
            if (word_start <= end_time and word_end >= start_time):
                words_in_range.append(word_info)
        
        return words_in_range
    
    def find_word_timestamp(self, target_word: str, fuzzy_match: bool = True) -> List[Dict]:
        """Find timestamp information for a specific word"""
        matches = []
        target_word_lower = target_word.lower()
        
        for word_info in self.word_timestamps:
            word_lower = word_info["word"].lower()
            
            if fuzzy_match:
                # Fuzzy matching - check if words contain each other or are similar
                if (target_word_lower in word_lower or 
                    word_lower in target_word_lower or
                    self._calculate_similarity(target_word_lower, word_lower) > 0.7):
                    matches.append(word_info)
            else:
                # Exact match
                if word_lower == target_word_lower:
                    matches.append(word_info)
        
        return matches
    
    def _calculate_similarity(self, word1: str, word2: str) -> float:
        """Calculate similarity between two words"""
        # Simple similarity based on common characters
        common_chars = set(word1) & set(word2)
        max_len = max(len(word1), len(word2))
        return len(common_chars) / max_len if max_len > 0 else 0.0
    
    def export_transcription(self, output_path: str):
        """Export transcription results to JSON file"""
        export_data = {
            "audio_file": self.audio_path,
            "duration": len(self.audio_segment) / 1000.0,
            "word_timestamps": self.word_timestamps,
            "full_text": " ".join([w["word"] for w in self.word_timestamps])
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        print(f"Transcription exported to: {output_path}")
    
    def get_audio_duration(self) -> float:
        """Get total audio duration in seconds"""
        return len(self.audio_segment) / 1000.0

# Test function
def test_audio_processor():
    """Test the audio processor with a sample audio file"""
    try:
        # This would work with an actual audio file
        processor = AudioProcessor("sample.wav")
        
        # Test transcription
        words = processor.transcribe_audio()
        print(f"Transcribed {len(words)} words")
        
        if words:
            # Test word lookup
            first_word = words[0]["word"]
            matches = processor.find_word_timestamp(first_word)
            print(f"Found {len(matches)} matches for '{first_word}'")
            
            # Test time range lookup
            range_words = processor.get_words_in_time_range(0, 10)
            print(f"Found {len(range_words)} words in first 10 seconds")
        
        return True
        
    except Exception as e:
        print(f"Test failed: {str(e)}")
        return False

if __name__ == "__main__":
    test_audio_processor()