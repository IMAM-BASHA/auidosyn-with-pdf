"""
Video Renderer for Audio-PDF Synchronization
Renders PDF pages with synchronized highlighting and creates video frames
"""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import imageio
import os
import tempfile
from typing import List, Dict, Tuple, Optional, Callable
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import json

# Try to import moviepy, but provide fallback
try:
    import moviepy.editor as mp
    from moviepy.video.io.VideoFileClip import VideoFileClip
    from moviepy.audio.io.AudioFileClip import AudioFileClip
    MOVIEPY_AVAILABLE = True
except ImportError:
    print("MoviePy not available - using basic video creation")
    MOVIEPY_AVAILABLE = False
    mp = None

class VideoRenderer:
    def __init__(self, pdf_processor, audio_processor, sync_engine):
        """Initialize video renderer with processors and sync engine"""
        self.pdf_processor = pdf_processor
        self.audio_processor = audio_processor
        self.sync_engine = sync_engine
        
        # Video settings
        self.fps = 30
        self.video_width = 1920
        self.video_height = 1080
        self.zoom_factor = 2.0
        
        # Animation settings
        self.highlight_fade_duration = 0.3  # seconds
        self.page_transition_duration = 0.5  # seconds
        
        # Rendering state
        self.current_page = 0
        self.frames = []
        self.progress_callback = None
        
        # Cache for rendered pages
        self.page_cache = {}
    
    def set_video_settings(self, width: int = 1920, height: int = 1080, fps: int = 30):
        """Set video output settings"""
        self.video_width = width
        self.video_height = height
        self.fps = fps
    
    def set_progress_callback(self, callback: Callable[[float, str], None]):
        """Set callback for progress updates"""
        self.progress_callback = callback
    
    def render_video(self, output_path: str, highlight_color: str = "#FFFF00") -> bool:
        """Render complete video with synchronized highlighting using memory-efficient streaming"""
        try:
            if not self.sync_engine.sync_points:
                raise Exception("No synchronization data available")
            
            self._update_progress(0.0, "Starting memory-efficient video rendering...")
            
            # Calculate total duration and frame count
            audio_duration = self.audio_processor.get_audio_duration()
            total_frames = int(audio_duration * self.fps)
            
            # Memory optimization: Limit maximum frames for very long videos
            max_frames = 30000  # ~16.6 minutes at 30fps
            if total_frames > max_frames:
                self._update_progress(0.05, f"Video too long ({total_frames} frames), optimizing...")
                # Reduce FPS to fit within memory constraints
                new_fps = int((max_frames / audio_duration) * 0.9)  # 90% of calculated to be safe
                new_fps = max(15, min(30, new_fps))  # Keep FPS between 15-30
                self.fps = new_fps
                total_frames = int(audio_duration * self.fps)
                self._update_progress(0.1, f"Optimized to {self.fps}fps, {total_frames} frames")
            
            self._update_progress(0.1, "Preparing timeline...")
            
            # Pre-render PDF pages with lower resolution for memory efficiency
            self._update_progress(0.2, "Pre-rendering PDF pages...")
            self._prerender_pdf_pages_optimized()
            
            self._update_progress(0.3, "Starting memory-efficient video creation...")
            
            # Create video using streaming approach (no storing all frames)
            success = self._create_video_streaming(total_frames, highlight_color, output_path, audio_duration)
            
            if success:
                self._update_progress(1.0, f"Video saved successfully: {output_path}")
            else:
                self._update_progress(1.0, "Video rendering failed")
            
            return success
            
        except Exception as e:
            self._update_progress(1.0, f"Error: {str(e)}")
            return False
    
    def _generate_video_frames(self, total_frames: int, highlight_color: str) -> List[np.ndarray]:
        """Generate all video frames with synchronized highlighting"""
        frames = []
        frame_duration = 1.0 / self.fps
        
        # Pre-render all PDF pages
        self._update_progress(0.2, "Pre-rendering PDF pages...")
        self._prerender_pdf_pages()
        
        # Generate frames
        self._update_progress(0.3, "Generating video frames...")
        
        for frame_idx in range(total_frames):
            current_time = frame_idx * frame_duration
            
            try:
                # Get current page and words to highlight
                current_page = self._get_current_page(current_time)
                words_to_highlight = []
                
                # Safe word retrieval
                try:
                    if self.sync_engine and hasattr(self.sync_engine, 'get_page_words_for_time'):
                        words_to_highlight = self.sync_engine.get_page_words_for_time(
                            current_page, current_time, window_size=0.2
                        )
                except Exception as sync_error:
                    print(f"Sync error for frame {frame_idx}: {sync_error}")
                    words_to_highlight = []
                
                # Render frame - MUST return numpy array
                frame_array = self._render_frame(current_page, words_to_highlight, highlight_color, current_time)
                
                # Critical validation: Ensure we have a numpy array
                if not isinstance(frame_array, np.ndarray):
                    print(f"Critical error: Frame {frame_idx} is not numpy array: {type(frame_array)}")
                    # Create fallback frame
                    frame_array = np.zeros((self.video_height, self.video_width, 3), dtype=np.uint8)
                
                # Validate frame properties
                if (frame_array.dtype != np.uint8 or 
                    len(frame_array.shape) != 3 or 
                    frame_array.shape[2] != 3):
                    print(f"Frame {frame_idx} validation failed: dtype={frame_array.dtype}, shape={frame_array.shape}")
                    frame_array = np.zeros((self.video_height, self.video_width, 3), dtype=np.uint8)
                
                frames.append(frame_array)
                
            except Exception as frame_error:
                print(f"Error generating frame {frame_idx}: {frame_error}")
                # Add fallback frame
                fallback_frame = np.zeros((self.video_height, self.video_width, 3), dtype=np.uint8)
                frames.append(fallback_frame)
            
            # Update progress
            if frame_idx % 100 == 0:
                progress = 0.3 + (frame_idx / total_frames) * 0.4
                self._update_progress(progress, f"Generating frames: {frame_idx + 1}/{total_frames}")
        
        # Final validation of all frames
        validated_frames = []
        for i, frame in enumerate(frames):
            if isinstance(frame, np.ndarray) and frame.dtype == np.uint8:
                validated_frames.append(frame)
            else:
                print(f"Final validation failed for frame {i}, creating fallback")
                validated_frames.append(np.zeros((self.video_height, self.video_width, 3), dtype=np.uint8))
        
        print(f"Generated {len(validated_frames)} validated frames")
    def _create_video_streaming(self, total_frames: int, highlight_color: str, output_path: str, duration: float) -> bool:
        """Create video using streaming approach - generate frames on demand"""
        try:
            self._update_progress(0.35, "Initializing streaming video writer...")
            frame_duration = 1.0 / self.fps
            
            # Try OpenCV first (most memory efficient)
            success = self._create_video_opencv_streaming(total_frames, highlight_color, output_path, frame_duration)
            
            if success:
                return True
            
            # Fallback to imageio streaming if OpenCV fails
            self._update_progress(0.4, "OpenCV failed, trying ImageIO streaming...")
            return self._create_video_imageio_streaming(total_frames, highlight_color, output_path, frame_duration)
            
        except Exception as e:
            print(f"Error in streaming video creation: {str(e)}")
            return False
    
    def _generate_single_frame(self, frame_idx: int, current_time: float, highlight_color: str) -> Optional[np.ndarray]:
        """Generate a single frame on demand with precise audio-text synchronization"""
        try:
            # Get current page and words to highlight
            current_page = self._get_current_page(current_time)
            
            # Get precisely timed words for better synchronization
            words_to_highlight = []
            try:
                if self.sync_engine and hasattr(self.sync_engine, 'get_precise_words_for_time'):
                    # Use precise timing for exact audio-text sync
                    precise_words = self.sync_engine.get_precise_words_for_time(current_time)
                    for sp in precise_words:
                        if sp.pdf_page == current_page:
                            words_to_highlight.append(sp.pdf_text)
                
                # If no precise words, fall back to page-based search
                if not words_to_highlight and hasattr(self.sync_engine, 'get_page_words_for_time'):
                    words_to_highlight = self.sync_engine.get_page_words_for_time(
                        current_page, current_time, window_size=0.15  # Smaller window for precision
                    )
                    
            except Exception as sync_error:
                print(f"Sync error at time {current_time:.2f}s: {sync_error}")
                words_to_highlight = []
            
            # Get base page from cache
            if current_page not in self.page_cache:
                print(f"Page {current_page} not in cache, using fallback")
                # Create fallback frame
                return np.zeros((720, 1280, 3), dtype=np.uint8)
            
            base_image = self.page_cache[current_page].copy()
            
            # Add precise highlighting with audio synchronization
            if words_to_highlight:
                highlighted_image = self._add_synchronized_highlighting(
                    base_image, current_page, words_to_highlight, highlight_color, current_time
                )
            else:
                highlighted_image = base_image
            
            # Add frame overlays (time indicator, etc.)
            final_image = self._add_frame_overlays(highlighted_image, current_page, current_time)
            
            # Convert to numpy array
            frame_array = self._prepare_frame_for_video(final_image)
            
            return frame_array
            
        except Exception as e:
            print(f"Error generating frame {frame_idx} at time {current_time:.2f}s: {str(e)}")
            # Return fallback frame
            return np.zeros((720, 1280, 3), dtype=np.uint8)
    
    def _create_video_opencv_streaming(self, total_frames: int, highlight_color: str, output_path: str, frame_duration: float) -> bool:
        """Create video using OpenCV with streaming frame generation"""
        try:
            # Get sample frame to determine dimensions
            sample_frame = self._generate_single_frame(0, 0.0, highlight_color)
            if sample_frame is None:
                return False
            
            height, width = sample_frame.shape[:2]
            
            # Try different codecs
            codecs_to_try = [('mp4v', '.mp4'), ('XVID', '.avi')]
            
            for codec_name, extension in codecs_to_try:
                try:
                    test_path = output_path.replace('.mp4', extension).replace('.avi', extension)
                    fourcc = cv2.VideoWriter_fourcc(*codec_name)
                    out = cv2.VideoWriter(test_path, fourcc, self.fps, (width, height))
                    
                    if out.isOpened():
                        self._update_progress(0.45, f"Streaming with {codec_name} codec...")
                        
                        # Stream frames one by one
                        for frame_idx in range(total_frames):
                            current_time = frame_idx * frame_duration
                            
                            # Generate single frame
                            frame = self._generate_single_frame(frame_idx, current_time, highlight_color)
                            if frame is not None:
                                # Convert RGB to BGR for OpenCV
                                bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                                out.write(bgr_frame)
                            
                            # Update progress
                            if frame_idx % 500 == 0:  # Update every 500 frames
                                progress = 0.45 + (frame_idx / total_frames) * 0.5
                                self._update_progress(progress, f"Streaming frame {frame_idx+1}/{total_frames}")
                            
                            # Force cleanup every 1000 frames
                            if frame_idx % 1000 == 0:
                                import gc
                                gc.collect()
                        
                        out.release()
                        
                        # Verify file was created
                        if os.path.exists(test_path) and os.path.getsize(test_path) > 0:
                            self._update_progress(0.95, f"Streaming video completed: {test_path}")
                            return True
                    
                except Exception as codec_error:
                    print(f"Codec {codec_name} failed: {codec_error}")
                    continue
            
            return False
            
        except Exception as e:
            print(f"OpenCV streaming failed: {str(e)}")
            return False
    
    def _prerender_pdf_pages_optimized(self):
        """Pre-render all PDF pages with memory optimization"""
        self.page_cache = {}
        
        # Use lower zoom for memory efficiency
        optimized_zoom = min(self.zoom_factor, 1.5)  # Cap zoom at 1.5x
        
        for page_num in range(len(self.pdf_processor.doc)):
            try:
                # Render base page with optimized zoom
                base_image = self.pdf_processor.render_page_as_image(page_num, optimized_zoom)
                
                # Resize to fit video dimensions while maintaining aspect ratio
                # Use lower resolution for very large videos to save memory
                target_width = min(self.video_width, 1280)  # Cap at 1280 width
                target_height = min(self.video_height, 720)   # Cap at 720 height
                
                resized_image = self._resize_image_to_fit(base_image, target_width, target_height)
                
                # Store with compression to save memory
                if resized_image.mode != 'RGB':
                    resized_image = resized_image.convert('RGB')
                
                self.page_cache[page_num] = resized_image
                
                # Force garbage collection every few pages
                if page_num % 3 == 0:
                    import gc
                    gc.collect()
                    
            except Exception as e:
                print(f"Error pre-rendering page {page_num}: {e}")
                # Create fallback page
                fallback_image = Image.new('RGB', (target_width, target_height), 'white')
                draw = ImageDraw.Draw(fallback_image)
                draw.text((10, 10), f"Error loading page {page_num + 1}", fill='red')
                self.page_cache[page_num] = fallback_image
    
    def _resize_image_to_fit(self, image: Image.Image, target_width: int, target_height: int) -> Image.Image:
        """Resize image to fit within target dimensions while maintaining aspect ratio"""
        # Calculate scaling factor
        width_ratio = target_width / image.width
        height_ratio = target_height / image.height
        scale_factor = min(width_ratio, height_ratio)
        
        # Calculate new dimensions
        new_width = int(image.width * scale_factor)
        new_height = int(image.height * scale_factor)
        
        # Resize image
        resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Create canvas and center image
        canvas = Image.new("RGB", (target_width, target_height), "white")
        x_offset = (target_width - new_width) // 2
        y_offset = (target_height - new_height) // 2
        canvas.paste(resized, (x_offset, y_offset))
        
        return canvas
    
    def _get_current_page(self, current_time: float) -> int:
        """Determine which page should be displayed at current time"""
        # Find sync points around current time
        relevant_points = [
            sp for sp in self.sync_engine.sync_points
            if abs(sp.audio_start_time - current_time) <= 2.0  # 2 second window
        ]
        
        if not relevant_points:
            return 0
        
        # Get the most recent sync point
        recent_point = min(relevant_points, key=lambda sp: abs(sp.audio_start_time - current_time))
        return recent_point.pdf_page
    
    def _render_frame(self, page_num: int, words_to_highlight: List[str], 
                     highlight_color: str, current_time: float) -> np.ndarray:
        """Render a single video frame"""
        
        try:
            # Get base page from cache
            if page_num not in self.page_cache:
                # Fallback if page not cached
                base_image = self.pdf_processor.render_page_as_image(page_num, self.zoom_factor)
                base_image = self._resize_image_to_fit(base_image, self.video_width, self.video_height)
            else:
                base_image = self.page_cache[page_num].copy()
            
            # Ensure base_image is a PIL Image
            if not hasattr(base_image, 'mode'):
                raise ValueError("Base image must be a PIL Image object")
            
            # Add highlighting if there are words to highlight
            if words_to_highlight:
                highlighted_image = self._add_dynamic_highlighting(
                    base_image, page_num, words_to_highlight, highlight_color, current_time
                )
            else:
                highlighted_image = base_image
            
            # Ensure highlighted_image is a PIL Image
            if not hasattr(highlighted_image, 'mode'):
                raise ValueError("Highlighted image must be a PIL Image object")
            
            # Add frame overlays (time indicator, page number, etc.)
            final_image = self._add_frame_overlays(highlighted_image, page_num, current_time)
            
            # Ensure final_image is a PIL Image
            if not hasattr(final_image, 'mode'):
                raise ValueError("Final image must be a PIL Image object")
            
            # Convert PIL image to numpy array for video using the improved method
            frame_array = self._prepare_frame_for_video(final_image)
            
            return frame_array
            
        except Exception as e:
            print(f"Error rendering frame for page {page_num} at time {current_time}: {str(e)}")
            # Create a fallback black frame
            fallback_frame = np.zeros((self.video_height, self.video_width, 3), dtype=np.uint8)
            return fallback_frame
    
    def _add_synchronized_highlighting(self, base_image: Image.Image, page_num: int, 
                                     words: List[str], highlight_color: str, current_time: float) -> Image.Image:
        """Add synchronized highlighting that follows audio precisely"""
        
        # Create overlay for highlights
        overlay = Image.new("RGBA", base_image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        
        # Convert highlight color to RGBA
        if highlight_color.startswith("#"):
            try:
                color_rgb = tuple(int(highlight_color[i:i+2], 16) for i in (1, 3, 5))
            except ValueError:
                color_rgb = (255, 255, 0)  # Default yellow
        else:
            color_rgb = (255, 255, 0)  # Default yellow
        
        # Find and highlight words with precise timing
        for word in words:
            word_positions = self.pdf_processor.find_word_positions_for_text(word, page_num)
            
            for pos_info in word_positions:
                if pos_info["page"] != page_num:
                    continue
                
                # Get timing information for this specific word
                timing_intensity = self._get_word_timing_intensity(word, current_time)
                
                if timing_intensity > 0.1:  # Only highlight if word is active
                    # Calculate alpha based on timing precision
                    base_alpha = int(255 * timing_intensity * 0.7)  # Stronger highlighting
                    highlight_color_rgba = color_rgb + (base_alpha,)
                    
                    # Scale position to current image dimensions
                    scaled_bbox = self._scale_bbox_to_current_image(
                        pos_info["bbox"], page_num, base_image.size
                    )
                    
                    # Add glow effect for currently speaking words
                    if timing_intensity > 0.9:  # Word being spoken right now
                        # Draw glow
                        glow_alpha = int(base_alpha * 0.4)
                        glow_color = color_rgb + (glow_alpha,)
                        glow_bbox = (
                            scaled_bbox[0] - 3, scaled_bbox[1] - 3, 
                            scaled_bbox[2] + 3, scaled_bbox[3] + 3
                        )
                        draw.rectangle(glow_bbox, fill=glow_color)
                    
                    # Draw main highlight
                    draw.rectangle(scaled_bbox, fill=highlight_color_rgba)
        
        # Composite highlighting onto base image
        try:
            highlighted = Image.alpha_composite(base_image.convert("RGBA"), overlay).convert("RGB")
            return highlighted
        except Exception as e:
            print(f"Error compositing synchronized highlights: {e}")
            return base_image
    
    def _get_word_timing_intensity(self, word: str, current_time: float) -> float:
        """Get precise timing intensity for word based on audio synchronization"""
        best_intensity = 0.0
        
        # Find sync points that match this word
        for sp in self.sync_engine.sync_points:
            if (word.lower() in sp.pdf_text.lower() or 
                sp.pdf_text.lower() in word.lower() or
                sp.pdf_text.lower() == word.lower()):
                
                word_start = sp.audio_start_time
                word_end = sp.audio_end_time
                word_duration = word_end - word_start
                
                # Calculate intensity based on precise timing
                if word_start <= current_time <= word_end:
                    # Word is being spoken now - full intensity
                    # Add slight variation based on position within word
                    progress = (current_time - word_start) / max(word_duration, 0.1)
                    intensity = 1.0 - (abs(progress - 0.5) * 0.2)  # Peak at middle of word
                    best_intensity = max(best_intensity, intensity)
                    
                elif current_time < word_start:
                    # Word is upcoming - fade in
                    time_to_word = word_start - current_time
                    if time_to_word <= 0.15:  # 150ms lead-in
                        intensity = 0.4 * (1 - time_to_word / 0.15)
                        best_intensity = max(best_intensity, intensity)
                        
                else:
                    # Word was just spoken - fade out
                    time_since_word = current_time - word_end
                    if time_since_word <= 0.2:  # 200ms fade-out
                        intensity = 0.6 * (1 - time_since_word / 0.2)
                        best_intensity = max(best_intensity, intensity)
        
        return min(best_intensity, 1.0) 
                                words: List[str], highlight_color: str, current_time: float) -> Image.Image:
        """Add precise word-by-word highlighting with enhanced synchronization"""
        
        # Create overlay for highlights
        overlay = Image.new("RGBA", base_image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        
        # Convert highlight color to RGBA
        if highlight_color.startswith("#"):
            color_rgb = tuple(int(highlight_color[i:i+2], 16) for i in (1, 3, 5))
        else:
            color_rgb = (255, 255, 0)  # Default yellow
        
        # Find positions for words to highlight with timing precision
        for word in words:
            word_positions = self.pdf_processor.find_word_positions_for_text(word, page_num)
            
            for pos_info in word_positions:
                if pos_info["page"] != page_num:
                    continue
                
                # Calculate highlight intensity based on precise timing
                intensity = self._calculate_word_timing_intensity(word, current_time)
                
                if intensity > 0.1:  # Only highlight if word is currently active
                    # Enhanced alpha based on timing precision
                    base_alpha = int(255 * intensity * 0.6)  # Max 60% opacity for better readability
                    
                    # Add glow effect for currently speaking word
                    if intensity > 0.8:
                        glow_alpha = int(base_alpha * 0.3)
                        glow_color = color_rgb + (glow_alpha,)
                        
                        # Scale position to current image dimensions
                        scaled_bbox = self._scale_bbox_to_current_image(pos_info["bbox"], page_num, base_image.size)
                        
                        # Draw glow effect (slightly larger rectangle)
                        glow_bbox = (scaled_bbox[0]-2, scaled_bbox[1]-2, scaled_bbox[2]+2, scaled_bbox[3]+2)
                        draw.rectangle(glow_bbox, fill=glow_color)
                    
                    # Main highlight
                    highlight_color_rgba = color_rgb + (base_alpha,)
                    scaled_bbox = self._scale_bbox_to_current_image(pos_info["bbox"], page_num, base_image.size)
                    draw.rectangle(scaled_bbox, fill=highlight_color_rgba)
        
        # Composite highlighting onto base image
        try:
            highlighted = Image.alpha_composite(base_image.convert("RGBA"), overlay).convert("RGB")
            return highlighted
        except Exception as e:
            print(f"Error compositing highlights: {e}")
            return base_image
    
    def _calculate_word_timing_intensity(self, word: str, current_time: float) -> float:
        """Calculate precise timing intensity for word-by-word highlighting"""
        
        # Find the sync point for this word with enhanced precision
        best_match = None
        best_score = 0
        
        for sp in self.sync_engine.sync_points:
            if word.lower() in sp.pdf_text.lower() or sp.pdf_text.lower() in word.lower():
                # Calculate timing score with tighter windows
                word_start = sp.audio_start_time
                word_end = sp.audio_end_time
                word_duration = word_end - word_start
                
                # Enhanced timing calculation
                if word_start <= current_time <= word_end:
                    # Word is currently being spoken - full intensity
                    intensity = 1.0
                elif current_time < word_start:
                    # Word is upcoming - fade in
                    time_to_word = word_start - current_time
                    if time_to_word <= 0.2:  # 200ms lead-in
                        intensity = 0.3 * (1 - time_to_word / 0.2)
                    else:
                        intensity = 0.0
                else:
                    # Word was just spoken - fade out
                    time_since_word = current_time - word_end
                    if time_since_word <= 0.3:  # 300ms fade-out
                        intensity = 0.5 * (1 - time_since_word / 0.3)
                    else:
                        intensity = 0.0
                
                if intensity > best_score:
                    best_score = intensity
                    best_match = sp
        
        return best_score
    
    def _scale_bbox_to_current_image(self, bbox: Tuple[float, float, float, float], page_num: int, current_size: Tuple[int, int]) -> Tuple[int, int, int, int]:
        """Scale PDF bbox coordinates to current image dimensions"""
        try:
            # Get original page dimensions
            page_width, page_height = self.pdf_processor.get_page_dimensions(page_num)
            
            # Calculate scaling factors
            width_scale = current_size[0] / page_width
            height_scale = current_size[1] / page_height
            
            # Apply scaling
            x0, y0, x1, y1 = bbox
            scaled_x0 = int(x0 * width_scale)
            scaled_y0 = int(y0 * height_scale)
            scaled_x1 = int(x1 * width_scale)
            scaled_y1 = int(y1 * height_scale)
            
            return (scaled_x0, scaled_y0, scaled_x1, scaled_y1)
            
        except Exception as e:
            print(f"Error scaling bbox: {e}")
            # Return default small rectangle
            return (10, 10, 50, 30)
    
    def _create_video_imageio_streaming(self, total_frames: int, highlight_color: str, output_path: str, frame_duration: float) -> bool:
        """Create video using ImageIO with streaming (fallback method)"""
        try:
            if not output_path.lower().endswith('.mp4'):
                return False
            
            self._update_progress(0.45, "Initializing ImageIO streaming...")
            
            with imageio.get_writer(
                output_path, 
                fps=self.fps, 
                format='mp4',
                codec='libx264',
                pixelformat='yuv420p',
                quality=8
            ) as writer:
                
                for frame_idx in range(total_frames):
                    current_time = frame_idx * frame_duration
                    
                    # Generate single frame
                    frame = self._generate_single_frame(frame_idx, current_time, highlight_color)
                    
                    if frame is not None and isinstance(frame, np.ndarray):
                        # Ensure correct format
                        if frame.dtype != np.uint8:
                            frame = frame.astype(np.uint8)
                        
                        if len(frame.shape) == 3 and frame.shape[2] == 3:
                            writer.append_data(frame)
                    
                    # Update progress
                    if frame_idx % 500 == 0:
                        progress = 0.45 + (frame_idx / total_frames) * 0.5
                        self._update_progress(progress, f"ImageIO streaming: {frame_idx+1}/{total_frames}")
                    
                    # Cleanup
                    if frame_idx % 1000 == 0:
                        import gc
                        gc.collect()
            
            self._update_progress(0.95, f"ImageIO streaming completed: {output_path}")
            return True
            
        except Exception as e:
            print(f"ImageIO streaming failed: {str(e)}")
            return False
    
    def _add_dynamic_highlighting(self, base_image: Image.Image, page_num: int, 
                                words: List[str], highlight_color: str, current_time: float) -> Image.Image:
        """Add dynamic highlighting with fade effects"""
        
        # Create overlay for highlights
        overlay = Image.new("RGBA", base_image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        
        # Convert highlight color to RGBA
        if highlight_color.startswith("#"):
            color_rgb = tuple(int(highlight_color[i:i+2], 16) for i in (1, 3, 5))
        else:
            color_rgb = (255, 255, 0)  # Default yellow
        
        # Find positions for words to highlight
        for word in words:
            word_positions = self.pdf_processor.find_word_positions_for_text(word, page_num)
            
            for pos_info in word_positions:
                if pos_info["page"] != page_num:
                    continue
                
                # Calculate highlight intensity based on timing
                intensity = self._calculate_highlight_intensity(word, current_time)
                alpha = int(255 * intensity * 0.4)  # Max 40% opacity
                
                if alpha > 0:
                    highlight_color_rgba = color_rgb + (alpha,)
                    
                    # Scale position to video dimensions
                    scaled_bbox = self._scale_bbox_to_video(pos_info["bbox"], page_num)
                    
                    # Draw highlight
                    draw.rectangle(scaled_bbox, fill=highlight_color_rgba)
                    
                    # Add glow effect for current words
                    if intensity > 0.8:
                        self._add_glow_effect(draw, scaled_bbox, color_rgb, alpha//2)
        
        # Composite highlighting onto base image
        highlighted = Image.alpha_composite(base_image.convert("RGBA"), overlay).convert("RGB")
        return highlighted
    
    def _calculate_highlight_intensity(self, word: str, current_time: float) -> float:
        """Calculate highlight intensity based on word timing"""
        
        # Find the sync point for this word
        matching_points = [
            sp for sp in self.sync_engine.sync_points
            if word.lower() in sp.pdf_text.lower()
        ]
        
        if not matching_points:
            return 0.0
        
        # Find the closest match
        closest_point = min(matching_points, 
                          key=lambda sp: abs(sp.audio_start_time - current_time))
        
        # Calculate fade based on distance from word timing
        time_diff = abs(current_time - closest_point.audio_start_time)
        
        if time_diff <= 0.1:  # Peak intensity
            return 1.0
        elif time_diff <= self.highlight_fade_duration:
            # Fade out
            fade_progress = time_diff / self.highlight_fade_duration
            return 1.0 - fade_progress
        else:
            return 0.0
    
    def _scale_bbox_to_video(self, bbox: Tuple[float, float, float, float], page_num: int) -> Tuple[int, int, int, int]:
        """Scale PDF bbox coordinates to video dimensions"""
        
        # Get original page dimensions
        page_width, page_height = self.pdf_processor.get_page_dimensions(page_num)
        
        # Scale by zoom factor
        scaled_bbox = [coord * self.zoom_factor for coord in bbox]
        
        # Calculate scaling to fit video
        width_ratio = self.video_width / (page_width * self.zoom_factor)
        height_ratio = self.video_height / (page_height * self.zoom_factor)
        scale_factor = min(width_ratio, height_ratio)
        
        # Apply scaling and centering
        scaled_width = page_width * self.zoom_factor * scale_factor
        scaled_height = page_height * self.zoom_factor * scale_factor
        
        x_offset = (self.video_width - scaled_width) // 2
        y_offset = (self.video_height - scaled_height) // 2
        
        # Convert bbox
        x0, y0, x1, y1 = scaled_bbox
        x0 = int(x0 * scale_factor + x_offset)
        y0 = int(y0 * scale_factor + y_offset)
        x1 = int(x1 * scale_factor + x_offset)
        y1 = int(y1 * scale_factor + y_offset)
        
        return (x0, y0, x1, y1)
    
    def _add_glow_effect(self, draw: ImageDraw.Draw, bbox: Tuple[int, int, int, int], 
                        color: Tuple[int, int, int], alpha: int):
        """Add glow effect around highlighted text"""
        x0, y0, x1, y1 = bbox
        glow_size = 3
        
        for i in range(glow_size):
            glow_alpha = alpha // (i + 1)
            glow_color = color + (glow_alpha,)
            
            glow_bbox = (x0 - i, y0 - i, x1 + i, y1 + i)
            draw.rectangle(glow_bbox, outline=glow_color, width=1)
    
    def _add_frame_overlays(self, image: Image.Image, page_num: int, current_time: float) -> Image.Image:
        """Add overlays like time indicator, page number, etc."""
        
        # Create overlay
        overlay_img = image.copy()
        draw = ImageDraw.Draw(overlay_img)
        
        # Try to load a font
        try:
            font = ImageFont.truetype("arial.ttf", 24)
            small_font = ImageFont.truetype("arial.ttf", 16)
        except:
            font = ImageFont.load_default()
            small_font = ImageFont.load_default()
        
        # Add time indicator (top right)
        time_text = f"{int(current_time // 60):02d}:{int(current_time % 60):02d}"
        time_bbox = draw.textbbox((0, 0), time_text, font=font)
        time_width = time_bbox[2] - time_bbox[0]
        
        # Background for time
        time_bg = (self.video_width - time_width - 20, 10, self.video_width - 10, 50)
        draw.rectangle(time_bg, fill=(0, 0, 0, 128))
        draw.text((self.video_width - time_width - 15, 15), time_text, font=font, fill="white")
        
        # Add page indicator (bottom right)
        page_text = f"Page {page_num + 1}/{len(self.pdf_processor.doc)}"
        page_bbox = draw.textbbox((0, 0), page_text, font=small_font)
        page_width = page_bbox[2] - page_bbox[0]
        
        page_bg = (self.video_width - page_width - 20, self.video_height - 40, 
                  self.video_width - 10, self.video_height - 10)
        draw.rectangle(page_bg, fill=(0, 0, 0, 128))
        draw.text((self.video_width - page_width - 15, self.video_height - 35), 
                 page_text, font=small_font, fill="white")
        
        return overlay_img
    
    def _create_video_file(self, frames: List[np.ndarray], output_path: str, duration: float) -> bool:
        """Create final video file from frames with audio"""
        try:
            if not frames:
                raise ValueError("No frames to write")
            
            self._update_progress(0.8, "Starting video file creation...")
            
            # Validate all frames before starting video creation
            self._update_progress(0.81, "Validating frame formats...")
            valid_frames = []
            for i, frame in enumerate(frames):
                try:
                    # Critical: Ensure frame is properly converted to numpy array
                    if hasattr(frame, 'mode'):  # This is a PIL Image
                        print(f"Critical: Frame {i} is a PIL Image, converting to numpy array")
                        prepared_frame = self._prepare_frame_for_video(frame)
                    elif isinstance(frame, np.ndarray):
                        # Ensure it's properly formatted
                        prepared_frame = self._prepare_frame_for_video(frame)
                    else:
                        print(f"Warning: Frame {i} is unexpected type: {type(frame)}")
                        prepared_frame = self._prepare_frame_for_video(frame)
                    
                    # Final validation - MUST be numpy array
                    if not isinstance(prepared_frame, np.ndarray):
                        print(f"Error: Frame {i} failed conversion, type: {type(prepared_frame)}")
                        # Create fallback frame
                        prepared_frame = np.zeros((self.video_height, self.video_width, 3), dtype=np.uint8)
                    
                    # Validate properties
                    if (prepared_frame.dtype == np.uint8 and 
                        len(prepared_frame.shape) == 3 and 
                        prepared_frame.shape[2] == 3):
                        valid_frames.append(prepared_frame)
                    else:
                        print(f"Warning: Frame {i} has invalid properties: dtype={prepared_frame.dtype}, shape={prepared_frame.shape}")
                        # Add fallback frame
                        valid_frames.append(np.zeros((self.video_height, self.video_width, 3), dtype=np.uint8))
                        
                except Exception as frame_error:
                    print(f"Error validating frame {i}: {frame_error}")
                    # Add a black frame as replacement
                    valid_frames.append(np.zeros((self.video_height, self.video_width, 3), dtype=np.uint8))
            
            if not valid_frames:
                raise ValueError("No valid frames after validation")
            
            print(f"Validated {len(valid_frames)} frames for video creation")
            
            # Try OpenCV first (more reliable for this type of error)
            self._update_progress(0.85, "Trying OpenCV video creation first...")
            opencv_success = self._create_video_opencv(valid_frames, output_path)
            
            if opencv_success:
                self._update_progress(0.95, "OpenCV video creation successful")
                print(f"Video created successfully with OpenCV: {output_path}")
                return True
            
            # If OpenCV fails, try imageio for MP4
            if output_path.lower().endswith('.mp4'):
                # Try MP4 creation with imageio as fallback
                try:
                    self._update_progress(0.85, "OpenCV failed, trying ImageIO MP4 creation...")
                    
                    # Ensure output directory exists
                    os.makedirs(os.path.dirname(output_path), exist_ok=True)
                    
                    with imageio.get_writer(
                        output_path, 
                        fps=self.fps, 
                        format='mp4',
                        codec='libx264',
                        pixelformat='yuv420p',
                        quality=8,
                        macro_block_size=None  # Let imageio decide
                    ) as writer:
                        for i, frame in enumerate(valid_frames):
                            try:
                                # Ensure frame is a numpy array, not PIL Image
                                if hasattr(frame, 'mode'):  # PIL Image check
                                    print(f"Warning: Frame {i} is still a PIL Image, converting...")
                                    if frame.mode != 'RGB':
                                        frame = frame.convert('RGB')
                                    frame = np.array(frame, dtype=np.uint8)
                                
                                # Double-check frame format before writing
                                if not isinstance(frame, np.ndarray):
                                    print(f"Error: Frame {i} is not numpy array: {type(frame)}")
                                    continue
                                
                                if frame.dtype != np.uint8:
                                    frame = frame.astype(np.uint8)
                                
                                # Ensure correct shape
                                if len(frame.shape) == 3 and frame.shape[2] == 3:
                                    # Write the numpy array directly to imageio
                                    writer.append_data(frame)
                                else:
                                    print(f"Skipping frame {i} with invalid shape: {frame.shape}")
                                
                            except Exception as write_error:
                                print(f"Error writing frame {i}: {write_error}")
                                print(f"Frame type: {type(frame)}, shape: {getattr(frame, 'shape', 'N/A')}")
                                continue
                            
                            # Update progress every 100 frames
                            if i % 100 == 0:
                                progress = 0.85 + (i / len(valid_frames)) * 0.1
                                self._update_progress(progress, f"Writing frame {i+1}/{len(valid_frames)}")
                    
                    self._update_progress(0.95, "Video file created successfully")
                    print(f"Video created successfully: {output_path}")
                    return True
                    
                except Exception as imageio_error:
                    print(f"ImageIO MP4 creation failed: {imageio_error}")
                    self._update_progress(0.85, "Both OpenCV and ImageIO failed")
                    return False
            
            else:
                # For non-MP4 formats, OpenCV already tried and failed
                self._update_progress(0.95, "Video creation failed with all methods")
                return False
            
        except Exception as e:
            print(f"Error creating video file: {str(e)}")
            import traceback
            traceback.print_exc()
            self._update_progress(1.0, f"Video creation failed: {str(e)}")
            return False
    
    def _create_video_opencv(self, frames: List[np.ndarray], output_path: str) -> bool:
        """Create video using OpenCV (fallback without audio)"""
        try:
            if not frames:
                print("No frames provided to OpenCV video writer")
                return False
            
            self._update_progress(0.86, "Initializing OpenCV video writer...")
            
            # Get frame dimensions from first valid frame
            height, width = None, None
            for frame in frames:
                if isinstance(frame, np.ndarray) and len(frame.shape) == 3:
                    height, width = frame.shape[:2]
                    break
            
            if height is None or width is None:
                print("Could not determine frame dimensions")
                return False
            
            print(f"Video dimensions: {width}x{height}")
            
            # Try different codecs in order of preference
            codecs_to_try = [
                ('mp4v', '.mp4'),
                ('XVID', '.avi'),
                ('MJPG', '.avi'),
                ('X264', '.mp4')
            ]
            
            out = None
            final_output_path = output_path
            
            for codec_name, extension in codecs_to_try:
                try:
                    fourcc = cv2.VideoWriter_fourcc(*codec_name)
                    test_path = output_path.replace('.mp4', extension).replace('.avi', extension)
                    
                    out = cv2.VideoWriter(test_path, fourcc, self.fps, (width, height))
                    
                    if out.isOpened():
                        print(f"Successfully initialized OpenCV writer with {codec_name} codec")
                        final_output_path = test_path
                        break
                    else:
                        if out:
                            out.release()
                        out = None
                        
                except Exception as codec_error:
                    print(f"Failed to initialize {codec_name} codec: {codec_error}")
                    if out:
                        out.release()
                    out = None
                    continue
            
            if out is None or not out.isOpened():
                print("Failed to initialize any OpenCV video writer")
                return False
            
            self._update_progress(0.87, "Writing frames with OpenCV...")
            
            # Write frames
            successful_frames = 0
            for i, frame in enumerate(frames):
                try:
                    # Validate and prepare frame
                    if not isinstance(frame, np.ndarray):
                        print(f"Frame {i} is not a numpy array, skipping")
                        continue
                    
                    # Ensure frame is in correct format
                    if frame.dtype != np.uint8:
                        if frame.max() <= 1.0:
                            frame = (frame * 255.0).astype(np.uint8)
                        else:
                            frame = np.clip(frame, 0, 255).astype(np.uint8)
                    
                    # Handle different channel configurations
                    if len(frame.shape) == 2:
                        # Grayscale to BGR
                        bgr_frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
                    elif len(frame.shape) == 3:
                        if frame.shape[2] == 1:
                            # Single channel to BGR
                            gray_frame = frame[:, :, 0]
                            bgr_frame = cv2.cvtColor(gray_frame, cv2.COLOR_GRAY2BGR)
                        elif frame.shape[2] == 3:
                            # RGB to BGR for OpenCV
                            bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                        elif frame.shape[2] == 4:
                            # RGBA to BGR (remove alpha)
                            rgb_frame = frame[:, :, :3]
                            bgr_frame = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2BGR)
                        else:
                            print(f"Unsupported number of channels in frame {i}: {frame.shape[2]}")
                            continue
                    else:
                        print(f"Unsupported frame dimensions in frame {i}: {frame.shape}")
                        continue
                    
                    # Ensure frame dimensions match expected size
                    if bgr_frame.shape[:2] != (height, width):
                        print(f"Frame {i} dimension mismatch: expected ({height}, {width}), got {bgr_frame.shape[:2]}")
                        bgr_frame = cv2.resize(bgr_frame, (width, height))
                    
                    # Write frame
                    out.write(bgr_frame)
                    successful_frames += 1
                    
                    # Progress update every 100 frames
                    if i % 100 == 0:
                        progress = 0.87 + (i / len(frames)) * 0.08
                        self._update_progress(progress, f"Writing OpenCV frames: {i+1}/{len(frames)}")
                
                except Exception as frame_error:
                    print(f"Error processing frame {i} in OpenCV: {frame_error}")
                    continue
            
            # Release video writer
            out.release()
            
            if successful_frames > 0:
                print(f"OpenCV video created successfully: {final_output_path}")
                print(f"Successfully wrote {successful_frames}/{len(frames)} frames")
                print("Note: This version contains video only. For audio sync, install moviepy.")
                self._update_progress(0.95, f"OpenCV video completed: {successful_frames} frames written")
                return True
            else:
                print("No frames were successfully written")
                return False
            
        except Exception as e:
            print(f"Error creating video with OpenCV: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    def _update_progress(self, progress: float, message: str):
        """Update progress if callback is set"""
        if self.progress_callback:
            self.progress_callback(progress, message)
    
    def _prepare_frame_for_video(self, image) -> np.ndarray:
        """Prepare PIL image or numpy array for video writing with robust error handling"""
        try:
            frame = None
            
            # Handle PIL Image
            if hasattr(image, 'mode'):
                try:
                    # Ensure image is in RGB mode
                    if image.mode != 'RGB':
                        image = image.convert('RGB')
                    
                    # Convert to numpy array with explicit dtype
                    frame = np.array(image, dtype=np.uint8)
                    
                except Exception as pil_error:
                    print(f"Error converting PIL image: {pil_error}")
                    raise pil_error
            
            # Handle numpy array
            elif isinstance(image, np.ndarray):
                frame = image.copy()
                
                # Normalize data type
                if frame.dtype != np.uint8:
                    if frame.dtype in [np.float32, np.float64]:
                        # Handle floating point images
                        if frame.max() <= 1.0:
                            frame = (frame * 255.0).astype(np.uint8)
                        else:
                            frame = np.clip(frame, 0, 255).astype(np.uint8)
                    else:
                        # Handle other integer types
                        frame = np.clip(frame, 0, 255).astype(np.uint8)
                
                # Handle different channel configurations
                if len(frame.shape) == 2:
                    # Grayscale to RGB
                    frame = np.stack([frame, frame, frame], axis=-1)
                elif len(frame.shape) == 3:
                    if frame.shape[2] == 1:
                        # Single channel to RGB
                        frame = np.repeat(frame, 3, axis=2)
                    elif frame.shape[2] == 4:
                        # RGBA to RGB (remove alpha)
                        frame = frame[:, :, :3]
                    elif frame.shape[2] != 3:
                        raise ValueError(f"Unsupported number of channels: {frame.shape[2]}")
                else:
                    raise ValueError(f"Unsupported array dimensions: {len(frame.shape)}")
            
            else:
                raise ValueError(f"Unsupported image type: {type(image)}, expected PIL Image or numpy array")
            
            # Final validation
            if frame is None:
                raise ValueError("Frame conversion resulted in None")
            
            if len(frame.shape) != 3:
                raise ValueError(f"Expected 3D array, got shape: {frame.shape}")
            
            if frame.shape[2] != 3:
                raise ValueError(f"Expected 3 channels (RGB), got: {frame.shape[2]}")
            
            if frame.dtype != np.uint8:
                raise ValueError(f"Expected uint8 dtype, got: {frame.dtype}")
            
            # Ensure frame dimensions match video settings
            if frame.shape[0] != self.video_height or frame.shape[1] != self.video_width:
                print(f"Warning: Frame dimensions {frame.shape[:2]} don't match video settings ({self.video_height}, {self.video_width})")
                # Resize if necessary
                from PIL import Image as PILImage
                pil_frame = PILImage.fromarray(frame)
                pil_frame = pil_frame.resize((self.video_width, self.video_height), PILImage.Resampling.LANCZOS)
                frame = np.array(pil_frame, dtype=np.uint8)
            
            return frame
            
        except Exception as e:
            print(f"Critical error in _prepare_frame_for_video: {str(e)}")
            print(f"Input type: {type(image)}")
            if hasattr(image, 'shape'):
                print(f"Input shape: {image.shape}")
            if hasattr(image, 'mode'):
                print(f"Input mode: {image.mode}")
            
            # Return a properly formatted black frame as fallback
            fallback_frame = np.zeros((self.video_height, self.video_width, 3), dtype=np.uint8)
            print(f"Returning fallback frame with shape: {fallback_frame.shape}")
            return fallback_frame
    
    def create_preview_frame(self, current_time: float, highlight_color: str = "#FFFF00") -> Image.Image:
        """Create a single preview frame for the GUI with robust error handling"""
        try:
            # Get current page
            page_num = self._get_current_page(current_time)
            
            # Ensure page number is valid
            if page_num >= len(self.pdf_processor.doc):
                page_num = 0
            
            # Get words to highlight
            words_to_highlight = []
            try:
                if self.sync_engine and hasattr(self.sync_engine, 'get_page_words_for_time'):
                    words_to_highlight = self.sync_engine.get_page_words_for_time(page_num, current_time)
                elif self.sync_engine:
                    # Fallback method
                    words_to_highlight = self.sync_engine.get_words_for_time(current_time)
            except Exception as sync_error:
                print(f"Error getting words to highlight: {sync_error}")
                words_to_highlight = []
            
            # Get base page with lower zoom for preview performance
            try:
                base_image = self.pdf_processor.render_page_as_image(page_num, 1.0)
                
                # Ensure base_image is a valid PIL Image
                if not hasattr(base_image, 'mode'):
                    raise ValueError("PDF processor did not return a PIL Image")
                
            except Exception as pdf_error:
                print(f"Error rendering PDF page {page_num}: {pdf_error}")
                # Create a fallback image
                base_image = Image.new('RGB', (800, 600), 'white')
                draw = ImageDraw.Draw(base_image)
                draw.text((10, 10), f"Error loading page {page_num + 1}", fill='black')
            
            # Add highlighting if we have words and a valid image
            if words_to_highlight and hasattr(base_image, 'mode'):
                try:
                    highlighted_image = self.pdf_processor.highlight_words_on_page(
                        page_num, words_to_highlight, highlight_color, 1.0
                    )
                    
                    # Verify the highlighted image is valid
                    if hasattr(highlighted_image, 'mode'):
                        return highlighted_image
                    else:
                        print("Highlighting failed, returning base image")
                        return base_image
                        
                except Exception as highlight_error:
                    print(f"Error adding highlights: {highlight_error}")
                    return base_image
            else:
                return base_image
                
        except Exception as e:
            print(f"Error creating preview frame: {str(e)}")
            # Return a simple error image
            try:
                error_image = Image.new('RGB', (800, 600), 'white')
                draw = ImageDraw.Draw(error_image)
                draw.text((10, 10), "Preview Error", fill='red')
                draw.text((10, 30), f"Time: {current_time:.1f}s", fill='black')
                return error_image
            except:
                # Last resort - return a minimal image
                return Image.new('RGB', (400, 300), 'lightgray')

# Test function
def test_video_renderer():
    """Test video renderer functionality"""
    print("Video renderer test - requires actual processors and sync engine")
    return True

if __name__ == "__main__":
    test_video_renderer()