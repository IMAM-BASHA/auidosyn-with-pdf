"""
Minimal Audio-PDF Synchronization Tool
A simplified version that works with minimal dependencies for testing
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import sys
from pathlib import Path

class MinimalApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Audio-PDF Sync Tool (Minimal)")
        self.root.geometry("800x600")
        
        self.pdf_path = None
        self.audio_path = None
        self.output_path = None
        
        self.setup_gui()
    
    def setup_gui(self):
        """Setup basic GUI"""
        
        # Title
        title_label = tk.Label(
            self.root,
            text="Audio-PDF Synchronization Tool",
            font=("Arial", 16, "bold")
        )
        title_label.pack(pady=20)
        
        # Status label
        self.status_label = tk.Label(
            self.root,
            text="Setting up interface...",
            fg="blue"
        )
        self.status_label.pack(pady=10)
        
        # File selection frame
        file_frame = tk.Frame(self.root)
        file_frame.pack(pady=20, padx=20, fill="x")
        
        # PDF file
        tk.Label(file_frame, text="PDF File:").grid(row=0, column=0, sticky="w", pady=5)
        self.pdf_entry = tk.Entry(file_frame, width=50)
        self.pdf_entry.grid(row=0, column=1, padx=10, pady=5)
        tk.Button(file_frame, text="Browse", command=self.select_pdf).grid(row=0, column=2, pady=5)
        
        # Audio file
        tk.Label(file_frame, text="Audio File:").grid(row=1, column=0, sticky="w", pady=5)
        self.audio_entry = tk.Entry(file_frame, width=50)
        self.audio_entry.grid(row=1, column=1, padx=10, pady=5)
        tk.Button(file_frame, text="Browse", command=self.select_audio).grid(row=1, column=2, pady=5)
        
        # Output file
        tk.Label(file_frame, text="Output MP4:").grid(row=2, column=0, sticky="w", pady=5)
        self.output_entry = tk.Entry(file_frame, width=50)
        self.output_entry.grid(row=2, column=1, padx=10, pady=5)
        tk.Button(file_frame, text="Browse", command=self.select_output).grid(row=2, column=2, pady=5)
        
        # Process button
        self.process_btn = tk.Button(
            self.root,
            text="Start Processing",
            command=self.start_processing,
            bg="green",
            fg="white",
            font=("Arial", 12, "bold"),
            height=2
        )
        self.process_btn.pack(pady=20)
        
        # Status text
        status_frame = tk.Frame(self.root)
        status_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        tk.Label(status_frame, text="Status Log:").pack(anchor="w")
        
        self.status_text = tk.Text(status_frame, height=15, wrap="word")
        scrollbar = tk.Scrollbar(status_frame, orient="vertical", command=self.status_text.yview)
        self.status_text.configure(yscrollcommand=scrollbar.set)
        
        self.status_text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Now that status_text exists, we can check dependencies and log
        self.log("Minimal Audio-PDF Sync Tool loaded")
        self.log("This version works with basic dependencies")
        self.check_minimal_deps()
    
    def check_minimal_deps(self):
        """Check minimal dependencies"""
        missing = []
        available = []
        
        # Check basic dependencies
        deps = [
            ("tkinter", "GUI framework"),
            ("os", "File operations"), 
            ("pathlib", "Path handling")
        ]
        
        for module, desc in deps:
            try:
                __import__(module)
                available.append(f"{desc} ({module})")
            except ImportError:
                missing.append(f"{desc} ({module})")
        
        # Check advanced dependencies
        advanced_deps = [
            ("fitz", "PyMuPDF - PDF processing"),
            ("whisper", "OpenAI Whisper - Audio transcription"),
            ("pydub", "Audio processing"),
            ("cv2", "OpenCV - Video processing"),
            ("moviepy", "Video creation"),
            ("customtkinter", "Modern GUI")
        ]
        
        advanced_available = []
        advanced_missing = []
        
        for module, desc in advanced_deps:
            try:
                __import__(module)
                advanced_available.append(desc)
            except ImportError:
                advanced_missing.append(desc)
        
        # Update status
        if not missing:
            self.status_label.config(text="Basic dependencies: OK", fg="green")
        else:
            self.status_label.config(text=f"Missing: {', '.join(missing)}", fg="red")
        
        # Log details
        self.log(f"✅ Available: {len(available)} basic modules")
        self.log(f"✅ Advanced modules: {len(advanced_available)}")
        if advanced_missing:
            self.log(f"⚠️  Missing advanced: {len(advanced_missing)} modules")
            self.log("   Install with: python install_python313.py")
    
    def select_pdf(self):
        """Select PDF file"""
        file_path = filedialog.askopenfilename(
            title="Select PDF File",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        if file_path:
            self.pdf_path = file_path
            self.pdf_entry.delete(0, tk.END)
            self.pdf_entry.insert(0, os.path.basename(file_path))
            self.log(f"Selected PDF: {os.path.basename(file_path)}")
    
    def select_audio(self):
        """Select audio file"""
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
            self.log(f"Selected Audio: {os.path.basename(file_path)}")
    
    def select_output(self):
        """Select output path"""
        file_path = filedialog.asksaveasfilename(
            title="Save MP4 As",
            defaultextension=".mp4",
            filetypes=[("MP4 files", "*.mp4"), ("All files", "*.*")]
        )
        if file_path:
            self.output_path = file_path
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, os.path.basename(file_path))
            self.log(f"Output path: {os.path.basename(file_path)}")
    
    def start_processing(self):
        """Start processing"""
        if not all([self.pdf_path, self.audio_path, self.output_path]):
            messagebox.showerror("Error", "Please select all required files")
            return
        
        self.log("Starting processing...")
        
        # Check if advanced modules are available
        try:
            # Try to import and run the full application
            from main_app import AudioPDFSyncApp
            
            self.log("Advanced modules available - starting full processing...")
            
            # Create and run the full app
            app = AudioPDFSyncApp()
            app.start_processing(
                self.pdf_path,
                self.audio_path, 
                self.output_path,
                "#FFFF00"  # Default yellow highlight
            )
            
        except ImportError as e:
            self.log(f"Advanced modules not available: {e}")
            self.log("Please install dependencies first:")
            self.log("  python install_python313.py")
            messagebox.showwarning(
                "Dependencies Missing",
                "Advanced modules not available.\n\n"
                "Please run: python install_python313.py\n"
                "Then try again."
            )
    
    def log(self, message):
        """Add message to log"""
        self.status_text.insert(tk.END, f"{message}\n")
        self.status_text.see(tk.END)
        self.root.update()
    
    def run(self):
        """Run the application"""
        self.root.mainloop()

def main():
    """Main function"""
    print("🎥 Audio-PDF Sync Tool (Minimal Version)")
    print("This version works with basic Python installation")
    print("For full functionality, install dependencies first")
    print()
    
    app = MinimalApp()
    app.run()

if __name__ == "__main__":
    main()