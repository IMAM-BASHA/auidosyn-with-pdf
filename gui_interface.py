"""
GUI Interface for Audio-PDF Synchronization Application
Provides user interface with color selection, playback controls, and settings
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from tkinter.scrolledtext import ScrolledText
import customtkinter as ctk
from PIL import Image, ImageTk
import threading
import time
import os
from typing import Optional, Callable, Dict, List

# Set appearance mode and color theme
ctk.set_appearance_mode("System")  # Modes: "System", "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue", "green", "dark-blue"

class ColorSelector(ctk.CTkFrame):
    """Custom color selector widget"""
    
    def __init__(self, parent, initial_color="#FFFF00", callback=None):
        super().__init__(parent)
        
        self.callback = callback
        self.current_color = initial_color
        
        # Color display button
        self.color_button = ctk.CTkButton(
            self,
            text="",
            width=40,
            height=30,
            fg_color=initial_color,
            hover_color=initial_color,
            command=self.choose_color
        )
        self.color_button.pack(side="left", padx=5)
        
        # Color name label
        self.color_label = ctk.CTkLabel(self, text=initial_color)
        self.color_label.pack(side="left", padx=5)
    
    def choose_color(self):
        """Open color chooser dialog"""
        color = colorchooser.askcolor(initialcolor=self.current_color)
        if color[1]:  # If user didn't cancel
            self.current_color = color[1]
            self.color_button.configure(fg_color=color[1], hover_color=color[1])
            self.color_label.configure(text=color[1])
            if self.callback:
                self.callback(color[1])
    
    def get_color(self):
        """Get current selected color"""
        return self.current_color

class PlaybackControls(ctk.CTkFrame):
    """Playback control widget"""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self.is_playing = False
        self.current_time = 0.0
        self.total_duration = 0.0
        self.callbacks = {}
        
        self.setup_controls()
    
    def setup_controls(self):
        """Setup playback control buttons and timeline"""
        
        # Control buttons frame
        controls_frame = ctk.CTkFrame(self)
        controls_frame.pack(fill="x", padx=10, pady=5)
        
        # Play/Pause button
        self.play_button = ctk.CTkButton(
            controls_frame,
            text="Play",
            width=50,
            command=self.toggle_playback
        )
        self.play_button.pack(side="left", padx=5)
        
        # Stop button
        self.stop_button = ctk.CTkButton(
            controls_frame,
            text="Stop",
            width=50,
            command=self.stop_playback
        )
        self.stop_button.pack(side="left", padx=5)
        
        # Speed control
        speed_frame = ctk.CTkFrame(controls_frame)
        speed_frame.pack(side="right", padx=5)
        
        ctk.CTkLabel(speed_frame, text="Speed:").pack(side="left", padx=2)
        self.speed_var = tk.DoubleVar(value=1.0)
        self.speed_slider = ctk.CTkSlider(
            speed_frame,
            from_=0.5,
            to=2.0,
            variable=self.speed_var,
            command=self.on_speed_change
        )
        self.speed_slider.pack(side="left", padx=5)
        
        self.speed_label = ctk.CTkLabel(speed_frame, text="1.0x")
        self.speed_label.pack(side="left", padx=2)
        
        # Timeline frame
        timeline_frame = ctk.CTkFrame(self)
        timeline_frame.pack(fill="x", padx=10, pady=5)
        
        # Time labels
        self.time_label = ctk.CTkLabel(timeline_frame, text="00:00")
        self.time_label.pack(side="left", padx=5)
        
        # Progress slider
        self.progress_var = tk.DoubleVar()
        self.progress_slider = ctk.CTkSlider(
            timeline_frame,
            from_=0,
            to=100,
            variable=self.progress_var,
            command=self.on_seek
        )
        self.progress_slider.pack(side="left", fill="x", expand=True, padx=10)
        
        self.duration_label = ctk.CTkLabel(timeline_frame, text="00:00")
        self.duration_label.pack(side="right", padx=5)
    
    def toggle_playback(self):
        """Toggle play/pause"""
        self.is_playing = not self.is_playing
        self.play_button.configure(text="Pause" if self.is_playing else "Play")
        
        if "play_pause" in self.callbacks:
            self.callbacks["play_pause"](self.is_playing)
    
    def stop_playback(self):
        """Stop playback"""
        self.is_playing = False
        self.current_time = 0.0
        self.play_button.configure(text="Play")
        self.update_time_display()
        
        if "stop" in self.callbacks:
            self.callbacks["stop"]()
    
    def on_speed_change(self, value):
        """Handle speed change"""
        speed = round(float(value), 1)
        self.speed_label.configure(text=f"{speed}x")
        
        if "speed_change" in self.callbacks:
            self.callbacks["speed_change"](speed)
    
    def on_seek(self, value):
        """Handle timeline seeking"""
        if self.total_duration > 0:
            self.current_time = (float(value) / 100.0) * self.total_duration
            self.update_time_display()
            
            if "seek" in self.callbacks:
                self.callbacks["seek"](self.current_time)
    
    def set_duration(self, duration):
        """Set total duration"""
        self.total_duration = duration
        self.duration_label.configure(text=self.format_time(duration))
    
    def update_time(self, current_time):
        """Update current time"""
        self.current_time = current_time
        self.update_time_display()
        
        # Update progress slider
        if self.total_duration > 0:
            progress = (current_time / self.total_duration) * 100
            self.progress_var.set(progress)
    
    def update_time_display(self):
        """Update time display labels"""
        self.time_label.configure(text=self.format_time(self.current_time))
    
    def format_time(self, seconds):
        """Format time as MM:SS"""
        minutes = int(seconds // 60)
        seconds = int(seconds % 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def set_callback(self, event_name, callback):
        """Set callback for events"""
        self.callbacks[event_name] = callback

class MainGUI(ctk.CTk):
    """Main application GUI"""
    
    def __init__(self):
        super().__init__()
        
        # Configure window
        self.title("Audio-PDF Synchronization Tool")
        self.geometry("1200x800")
        self.minsize(800, 600)
        
        # Variables
        self.pdf_path = None
        self.audio_path = None
        self.output_path = None
        self.highlight_colors = ["#FFFF00", "#00FF00", "#FF6B6B", "#4ECDC4", "#45B7D1"]
        self.selected_color = "#FFFF00"
        self.sync_engine = None
        self.is_processing = False
        
        # Callbacks for main application
        self.callbacks = {}
        
        self.setup_gui()
    
    def setup_gui(self):
        """Setup the main GUI layout"""
        
        # Configure grid weights
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Left sidebar
        self.setup_sidebar()
        
        # Main content area
        self.setup_main_area()
        
        # Bottom controls
        self.setup_bottom_controls()
    
    def setup_sidebar(self):
        """Setup left sidebar with file selection and settings"""
        
        sidebar = ctk.CTkFrame(self, width=300, corner_radius=0)
        sidebar.grid(row=0, column=0, rowspan=3, sticky="nsew")
        sidebar.grid_rowconfigure(4, weight=1)
        
        # Title
        title_label = ctk.CTkLabel(
            sidebar,
            text="Audio-PDF Sync Tool",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        # File selection section
        files_frame = ctk.CTkFrame(sidebar)
        files_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        
        # PDF file selection
        pdf_label = ctk.CTkLabel(files_frame, text="PDF File:")
        pdf_label.pack(anchor="w", padx=10, pady=(10, 5))
        
        pdf_frame = ctk.CTkFrame(files_frame)
        pdf_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        self.pdf_entry = ctk.CTkEntry(pdf_frame, placeholder_text="Select PDF file...")
        self.pdf_entry.pack(side="left", fill="x", expand=True, padx=5)
        
        pdf_button = ctk.CTkButton(
            pdf_frame,
            text="Browse",
            width=80,
            command=self.select_pdf_file
        )
        pdf_button.pack(side="right", padx=5)
        
        # Audio file selection
        audio_label = ctk.CTkLabel(files_frame, text="Audio File:")
        audio_label.pack(anchor="w", padx=10, pady=(5, 5))
        
        audio_frame = ctk.CTkFrame(files_frame)
        audio_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        self.audio_entry = ctk.CTkEntry(audio_frame, placeholder_text="Select audio file...")
        self.audio_entry.pack(side="left", fill="x", expand=True, padx=5)
        
        audio_button = ctk.CTkButton(
            audio_frame,
            text="Browse",
            width=80,
            command=self.select_audio_file
        )
        audio_button.pack(side="right", padx=5)
        
        # Output path selection
        output_label = ctk.CTkLabel(files_frame, text="Output MP4:")
        output_label.pack(anchor="w", padx=10, pady=(5, 5))
        
        output_frame = ctk.CTkFrame(files_frame)
        output_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        self.output_entry = ctk.CTkEntry(output_frame, placeholder_text="Output MP4 path...")
        self.output_entry.pack(side="left", fill="x", expand=True, padx=5)
        
        output_button = ctk.CTkButton(
            output_frame,
            text="Browse",
            width=80,
            command=self.select_output_path
        )
        output_button.pack(side="right", padx=5)
        
        # Color selection section
        color_frame = ctk.CTkFrame(sidebar)
        color_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        
        color_label = ctk.CTkLabel(color_frame, text="Highlight Colors:")
        color_label.pack(anchor="w", padx=10, pady=(10, 5))
        
        # Predefined colors
        colors_grid = ctk.CTkFrame(color_frame)
        colors_grid.pack(fill="x", padx=10, pady=5)
        
        self.color_buttons = []
        for i, color in enumerate(self.highlight_colors):
            btn = ctk.CTkButton(
                colors_grid,
                text="",
                width=40,
                height=30,
                fg_color=color,
                hover_color=color,
                command=lambda c=color: self.select_color(c)
            )
            btn.grid(row=i//3, column=i%3, padx=2, pady=2)
            self.color_buttons.append(btn)
        
        # Custom color selector
        custom_color_frame = ctk.CTkFrame(color_frame)
        custom_color_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(custom_color_frame, text="Custom:").pack(side="left", padx=5)
        self.color_selector = ColorSelector(
            custom_color_frame,
            initial_color=self.selected_color,
            callback=self.select_color
        )
        self.color_selector.pack(side="right", padx=5)
        
        # Process button
        self.process_button = ctk.CTkButton(
            sidebar,
            text="Start Processing",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=50,
            command=self.start_processing
        )
        self.process_button.grid(row=3, column=0, padx=20, pady=20, sticky="ew")
        
        # Status text
        self.status_text = ScrolledText(
            sidebar,
            height=8,
            wrap=tk.WORD
        )
        self.status_text.grid(row=4, column=0, padx=20, pady=(0, 20), sticky="nsew")
    
    def setup_main_area(self):
        """Setup main content area for PDF preview"""
        
        main_frame = ctk.CTkFrame(self)
        main_frame.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(0, 20), pady=20)
        main_frame.grid_rowconfigure(1, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)
        
        # PDF preview title
        preview_label = ctk.CTkLabel(
            main_frame,
            text="PDF Preview",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        preview_label.grid(row=0, column=0, pady=10)
        
        # PDF display frame with scrollbar
        self.pdf_frame = ctk.CTkScrollableFrame(main_frame)
        self.pdf_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        
        # Placeholder for PDF content
        self.pdf_label = ctk.CTkLabel(
            self.pdf_frame,
            text="Load PDF file to see preview",
            font=ctk.CTkFont(size=14)
        )
        self.pdf_label.pack(expand=True)
    
    def setup_bottom_controls(self):
        """Setup bottom playback controls"""
        
        controls_frame = ctk.CTkFrame(self, height=100)
        controls_frame.grid(row=2, column=1, sticky="ew", padx=(0, 20), pady=(0, 20))
        controls_frame.grid_columnconfigure(0, weight=1)
        
        self.playback_controls = PlaybackControls(controls_frame)
        self.playback_controls.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        
        # Set callbacks for playback controls
        self.playback_controls.set_callback("play_pause", self.on_play_pause)
        self.playback_controls.set_callback("stop", self.on_stop)
        self.playback_controls.set_callback("seek", self.on_seek)
        self.playback_controls.set_callback("speed_change", self.on_speed_change)
    
    def select_pdf_file(self):
        """Open file dialog for PDF selection"""
        file_path = filedialog.askopenfilename(
            title="Select PDF File",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        if file_path:
            self.pdf_path = file_path
            self.pdf_entry.delete(0, tk.END)
            self.pdf_entry.insert(0, os.path.basename(file_path))
            self.log_message(f"Selected PDF: {os.path.basename(file_path)}")
    
    def select_audio_file(self):
        """Open file dialog for audio selection"""
        file_path = filedialog.askopenfilename(
            title="Select Audio File",
            filetypes=[
                ("Audio files", "*.wav *.mp3 *.m4a *.ogg *.flac"),
                ("All files", "*.*")
            ]
        )
        if file_path:
            self.audio_path = file_path
            self.audio_entry.delete(0, tk.END)
            self.audio_entry.insert(0, os.path.basename(file_path))
            self.log_message(f"Selected Audio: {os.path.basename(file_path)}")
    
    def select_output_path(self):
        """Open file dialog for output path selection"""
        file_path = filedialog.asksaveasfilename(
            title="Save MP4 As",
            defaultextension=".mp4",
            filetypes=[("MP4 files", "*.mp4"), ("All files", "*.*")]
        )
        if file_path:
            self.output_path = file_path
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, os.path.basename(file_path))
            self.log_message(f"Output path: {os.path.basename(file_path)}")
    
    def select_color(self, color):
        """Handle color selection"""
        self.selected_color = color
        self.log_message(f"Selected highlight color: {color}")
        
        # Update color button appearances
        for btn in self.color_buttons:
            btn.configure(border_width=0)
        
        # Highlight selected color
        for i, btn_color in enumerate(self.highlight_colors):
            if btn_color == color:
                self.color_buttons[i].configure(border_width=2)
                break
    
    def start_processing(self):
        """Start the processing workflow"""
        if not self.pdf_path or not self.audio_path or not self.output_path:
            messagebox.showerror("Error", "Please select all required files")
            return
        
        if self.is_processing:
            messagebox.showwarning("Warning", "Processing is already in progress")
            return
        
        self.is_processing = True
        self.process_button.configure(text="Processing...", state="disabled")
        
        # Start processing in a separate thread
        processing_thread = threading.Thread(target=self.process_files)
        processing_thread.daemon = True
        processing_thread.start()
    
    def process_files(self):
        """Process files in background thread"""
        try:
            if "start_processing" in self.callbacks:
                self.callbacks["start_processing"](
                    self.pdf_path,
                    self.audio_path,
                    self.output_path,
                    self.selected_color
                )
        except Exception as e:
            self.log_message(f"Error during processing: {str(e)}")
        finally:
            self.is_processing = False
            self.process_button.configure(text="Start Processing", state="normal")
    
    def log_message(self, message):
        """Add message to status log"""
        import time
        timestamp = time.strftime('%H:%M:%S')
        full_message = f"{timestamp} - {message}\n"
        
        # Insert message
        self.status_text.insert(tk.END, full_message)
        self.status_text.see(tk.END)
        
        # Force update of the GUI
        self.update_idletasks()
        self.update()
    
    def update_pdf_preview(self, image):
        """Update PDF preview with new image"""
        if image:
            # Convert PIL image to PhotoImage
            photo = ImageTk.PhotoImage(image)
            self.pdf_label.configure(image=photo, text="")
            self.pdf_label.image = photo  # Keep a reference
    
    def on_play_pause(self, is_playing):
        """Handle play/pause events"""
        if "play_pause" in self.callbacks:
            self.callbacks["play_pause"](is_playing)
    
    def on_stop(self):
        """Handle stop events"""
        if "stop" in self.callbacks:
            self.callbacks["stop"]()
    
    def on_seek(self, time):
        """Handle seek events"""
        if "seek" in self.callbacks:
            self.callbacks["seek"](time)
    
    def on_speed_change(self, speed):
        """Handle speed change events"""
        if "speed_change" in self.callbacks:
            self.callbacks["speed_change"](speed)
    
    def set_callback(self, event_name, callback):
        """Set callback for events"""
        self.callbacks[event_name] = callback
    
    def update_playback_time(self, current_time):
        """Update playback time display"""
        self.playback_controls.update_time(current_time)
    
    def set_audio_duration(self, duration):
        """Set total audio duration"""
        self.playback_controls.set_duration(duration)

def main():
    """Main function to run the GUI"""
    app = MainGUI()
    app.mainloop()

if __name__ == "__main__":
    main()