"""
Synchronization Engine for Audio-PDF Alignment
Aligns transcribed audio with PDF text content and provides synchronized highlighting
"""

import difflib
from typing import List, Dict, Tuple, Optional
import re
from fuzzywuzzy import fuzz
import numpy as np
from dataclasses import dataclass
import json

@dataclass
class SyncPoint:
    """Represents a synchronization point between audio and text"""
    pdf_text: str
    audio_word: str
    pdf_page: int
    pdf_position: Dict  # bbox and other position info
    audio_start_time: float
    audio_end_time: float
    confidence: float
    word_index: int  # Index in the transcribed words

class SynchronizationEngine:
    def __init__(self, pdf_processor, audio_processor):
        """Initialize synchronization engine with PDF and audio processors"""
        self.pdf_processor = pdf_processor
        self.audio_processor = audio_processor
        self.sync_points = []
        self.alignment_results = {}
        self.text_mapping = {}
    
    def create_synchronization(self) -> List[SyncPoint]:
        """Create synchronization between PDF text and audio transcription"""
        print("Starting synchronization process...")
        
        # Get PDF text and audio transcription
        pdf_text = self.pdf_processor.get_full_text()
        audio_words = self.audio_processor.word_timestamps
        
        if not pdf_text or not audio_words:
            raise Exception("PDF text or audio transcription is empty")
        
        # Clean and prepare texts for alignment
        pdf_words = self._clean_and_tokenize(pdf_text)
        audio_text_words = [w["word"] for w in audio_words]
        
        print(f"PDF words: {len(pdf_words)}, Audio words: {len(audio_text_words)}")
        
        # Perform sequence alignment
        alignment_mapping = self._align_sequences(pdf_words, audio_text_words)
        
        # Create sync points with position information
        sync_points = self._create_sync_points(alignment_mapping, audio_words)
        
        self.sync_points = sync_points
        print(f"Created {len(sync_points)} synchronization points")
        
        return sync_points
    
    def _clean_and_tokenize(self, text: str) -> List[str]:
        """Clean text and split into words"""
        # Remove extra whitespace and normalize
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Split into words and clean
        words = []
        for word in text.split():
            # Remove punctuation but keep apostrophes
            clean_word = re.sub(r'[^\w\'-]', '', word)
            if clean_word:
                words.append(clean_word.lower())
        
        return words
    
    def _align_sequences(self, pdf_words: List[str], audio_words: List[str]) -> Dict[int, int]:
        """Align PDF words with audio words using sequence matching"""
        alignment = {}
        
        # Use difflib for sequence matching
        matcher = difflib.SequenceMatcher(None, pdf_words, audio_words)
        matching_blocks = matcher.get_matching_blocks()
        
        for match in matching_blocks:
            pdf_start, audio_start, length = match.a, match.b, match.size
            
            for i in range(length):
                pdf_idx = pdf_start + i
                audio_idx = audio_start + i
                
                if pdf_idx < len(pdf_words) and audio_idx < len(audio_words):
                    alignment[pdf_idx] = audio_idx
        
        # Fill gaps with fuzzy matching
        self._fill_alignment_gaps(pdf_words, audio_words, alignment)
        
        return alignment
    
    def _fill_alignment_gaps(self, pdf_words: List[str], audio_words: List[str], alignment: Dict[int, int]):
        """Fill gaps in alignment using fuzzy string matching"""
        unaligned_pdf = [i for i in range(len(pdf_words)) if i not in alignment]
        unaligned_audio = [i for i in range(len(audio_words)) if i not in alignment.values()]
        
        # Try to match unaligned words
        for pdf_idx in unaligned_pdf:
            pdf_word = pdf_words[pdf_idx]
            best_match = None
            best_score = 0
            
            for audio_idx in unaligned_audio:
                audio_word = audio_words[audio_idx]
                score = fuzz.ratio(pdf_word, audio_word)
                
                if score > best_score and score > 70:  # Minimum similarity threshold
                    best_score = score
                    best_match = audio_idx
            
            if best_match is not None:
                alignment[pdf_idx] = best_match
                unaligned_audio.remove(best_match)
    
    def _create_sync_points(self, alignment: Dict[int, int], audio_words: List[Dict]) -> List[SyncPoint]:
        """Create sync points from alignment mapping"""
        sync_points = []
        pdf_text = self.pdf_processor.get_full_text()
        pdf_words = self._clean_and_tokenize(pdf_text)
        
        for pdf_idx, audio_idx in alignment.items():
            if audio_idx < len(audio_words) and pdf_idx < len(pdf_words):
                audio_word_info = audio_words[audio_idx]
                pdf_word = pdf_words[pdf_idx]
                
                # Find position information for this word in PDF
                position_info = self._find_word_position_in_pdf(pdf_word, pdf_idx)
                
                if position_info:
                    sync_point = SyncPoint(
                        pdf_text=pdf_word,
                        audio_word=audio_word_info["word"],
                        pdf_page=position_info["page"],
                        pdf_position=position_info,
                        audio_start_time=audio_word_info["start"],
                        audio_end_time=audio_word_info["end"],
                        confidence=self._calculate_sync_confidence(pdf_word, audio_word_info["word"]),
                        word_index=audio_idx
                    )
                    sync_points.append(sync_point)
        
        return sorted(sync_points, key=lambda x: x.audio_start_time)
    
    def _find_word_position_in_pdf(self, word: str, word_index: int) -> Optional[Dict]:
        """Find the position of a word in the PDF pages"""
        # Get word positions from PDF processor
        all_positions = []
        
        for page_num in range(len(self.pdf_processor.word_positions)):
            page_positions = self.pdf_processor.find_word_positions_for_text(word, page_num)
            for pos in page_positions:
                pos["global_index"] = len(all_positions)
                all_positions.append(pos)
        
        # Try to match based on word index
        if word_index < len(all_positions):
            return all_positions[word_index]
        
        # Fallback: find best match
        for position in all_positions:
            if fuzz.ratio(word.lower(), position["text"].lower()) > 80:
                return position
        
        return None
    
    def _calculate_sync_confidence(self, pdf_word: str, audio_word: str) -> float:
        """Calculate confidence score for synchronization point"""
        similarity = fuzz.ratio(pdf_word.lower(), audio_word.lower()) / 100.0
        return similarity
    
    def get_words_for_time_range(self, start_time: float, end_time: float) -> List[SyncPoint]:
        """Get synchronized words within a time range"""
        words_in_range = []
        
        for sync_point in self.sync_points:
            if (sync_point.audio_start_time <= end_time and 
                sync_point.audio_end_time >= start_time):
                words_in_range.append(sync_point)
        
        return words_in_range
    
    def get_current_words(self, current_time: float, window_size: float = 0.2) -> List[SyncPoint]:
        """Get words that should be highlighted at current time with precise timing"""
        current_words = []
        
        for sync_point in self.sync_points:
            word_start = sync_point.audio_start_time
            word_end = sync_point.audio_end_time
            
            # Enhanced timing logic for better synchronization
            if word_start <= current_time <= word_end:
                # Word is currently being spoken - highest priority
                current_words.append(sync_point)
            elif abs(current_time - word_start) <= window_size:
                # Word is about to be spoken or just finished
                current_words.append(sync_point)
        
        # Sort by proximity to current time for better highlighting
        current_words.sort(key=lambda sp: abs(current_time - sp.audio_start_time))
        
        return current_words
    
    def get_precise_words_for_time(self, current_time: float) -> List[SyncPoint]:
        """Get precisely timed words for current moment"""
        precise_words = []
        
        for sync_point in self.sync_points:
            word_start = sync_point.audio_start_time
            word_end = sync_point.audio_end_time
            
            # Very precise timing - only words being spoken right now
            if word_start <= current_time <= word_end:
                precise_words.append(sync_point)
            # Add slight lead-in for smoother highlighting
            elif word_start - 0.1 <= current_time <= word_start:
                precise_words.append(sync_point)
        
        return precise_words
    
    def get_words_for_time(self, current_time: float, window_size: float = 0.5) -> List[str]:
        """Get words that should be highlighted at current time (simplified version)"""
        current_words = self.get_current_words(current_time, window_size)
        return [sp.pdf_text for sp in current_words]
    
    def get_page_words_for_time(self, page_num: int, current_time: float, window_size: float = 0.2) -> List[str]:
        """Get words on a specific page that should be highlighted with precise timing"""
        # Use precise timing for better synchronization
        current_words = self.get_precise_words_for_time(current_time)
        page_words = []
        
        for sync_point in current_words:
            if sync_point.pdf_page == page_num:
                page_words.append(sync_point.pdf_text)
        
        # If no precise words found, fall back to window-based search
        if not page_words:
            window_words = self.get_current_words(current_time, window_size)
            for sync_point in window_words:
                if sync_point.pdf_page == page_num:
                    page_words.append(sync_point.pdf_text)
        
        return page_words
    
    def get_timeline_info(self) -> Dict:
        """Get timeline information for the entire synchronization"""
        if not self.sync_points:
            return {}
        
        timeline = {
            "total_duration": max(sp.audio_end_time for sp in self.sync_points),
            "word_count": len(self.sync_points),
            "pages_involved": list(set(sp.pdf_page for sp in self.sync_points)),
            "confidence_stats": {
                "average": np.mean([sp.confidence for sp in self.sync_points]),
                "min": min(sp.confidence for sp in self.sync_points),
                "max": max(sp.confidence for sp in self.sync_points)
            }
        }
        
        return timeline
    
    def export_synchronization(self, output_path: str):
        """Export synchronization results to JSON file"""
        export_data = {
            "timeline_info": self.get_timeline_info(),
            "sync_points": []
        }
        
        for sp in self.sync_points:
            sync_data = {
                "pdf_text": sp.pdf_text,
                "audio_word": sp.audio_word,
                "pdf_page": sp.pdf_page,
                "pdf_position": sp.pdf_position,
                "audio_start_time": sp.audio_start_time,
                "audio_end_time": sp.audio_end_time,
                "confidence": sp.confidence,
                "word_index": sp.word_index
            }
            export_data["sync_points"].append(sync_data)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        print(f"Synchronization data exported to: {output_path}")
    
    def load_synchronization(self, input_path: str):
        """Load synchronization results from JSON file"""
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.sync_points = []
        for sp_data in data["sync_points"]:
            sync_point = SyncPoint(
                pdf_text=sp_data["pdf_text"],
                audio_word=sp_data["audio_word"],
                pdf_page=sp_data["pdf_page"],
                pdf_position=sp_data["pdf_position"],
                audio_start_time=sp_data["audio_start_time"],
                audio_end_time=sp_data["audio_end_time"],
                confidence=sp_data["confidence"],
                word_index=sp_data["word_index"]
            )
            self.sync_points.append(sync_point)
        
        print(f"Loaded {len(self.sync_points)} synchronization points")
    
    def optimize_synchronization(self, adjustment_factor: float = 0.1):
        """Optimize synchronization timing based on confidence scores"""
        # Adjust timestamps for low-confidence matches
        for sync_point in self.sync_points:
            if sync_point.confidence < 0.7:
                # Slightly adjust timing based on neighboring high-confidence points
                self._adjust_sync_point_timing(sync_point, adjustment_factor)
    
    def _adjust_sync_point_timing(self, sync_point: SyncPoint, factor: float):
        """Adjust timing of a sync point based on neighbors"""
        # Find neighboring high-confidence points
        neighbors = []
        for sp in self.sync_points:
            if (sp != sync_point and sp.confidence > 0.8 and
                abs(sp.audio_start_time - sync_point.audio_start_time) < 5.0):
                neighbors.append(sp)
        
        if neighbors:
            # Adjust based on average of neighbors
            avg_adjustment = np.mean([sp.audio_start_time - sync_point.audio_start_time for sp in neighbors])
            sync_point.audio_start_time += avg_adjustment * factor
            sync_point.audio_end_time += avg_adjustment * factor

# Test function
def test_synchronization():
    """Test synchronization with mock data"""
    print("Synchronization engine test - requires actual PDF and audio processors")
    return True

if __name__ == "__main__":
    test_synchronization()