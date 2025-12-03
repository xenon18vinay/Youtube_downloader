import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import yt_dlp
import threading
import os
import shutil  # Added to check for FFmpeg availability


class YouTubeDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Python YouTube Downloader (yt-dlp)")
        self.root.geometry("600x450")
        self.root.resizable(False, False)

        # Style configuration
        self.style = ttk.Style()
        self.style.configure("TButton", padding=6, relief="flat", background="#ccc")
        self.style.configure("TLabel", font=("Helvetica", 11))

        # --- UI Components ---

        # Title
        title_label = tk.Label(root, text="YouTube Video Downloader", font=("Helvetica", 16, "bold"), fg="#e62117")
        title_label.pack(pady=20)

        # URL Input
        input_frame = ttk.Frame(root)
        input_frame.pack(pady=10, padx=20, fill="x")

        ttk.Label(input_frame, text="Video URL:").pack(anchor="w")
        self.url_entry = ttk.Entry(input_frame, width=50)
        self.url_entry.pack(fill="x", pady=5)

        # Download Path Selection
        path_frame = ttk.Frame(root)
        path_frame.pack(pady=10, padx=20, fill="x")

        ttk.Label(path_frame, text="Save to:").pack(anchor="w")
        self.path_var = tk.StringVar()
        path_entry = ttk.Entry(path_frame, textvariable=self.path_var, state="readonly")
        path_entry.pack(side="left", fill="x", expand=True, pady=5)

        browse_btn = ttk.Button(path_frame, text="Browse", command=self.browse_folder)
        browse_btn.pack(side="right", padx=(10, 0))

        # Format Selection (Radio Buttons)
        format_frame = ttk.LabelFrame(root, text="Format Options")
        format_frame.pack(pady=10, padx=20, fill="x")

        self.format_var = tk.StringVar(value="video")
        ttk.Radiobutton(format_frame, text="Best Video (MP4)", variable=self.format_var, value="video").pack(
            side="left", padx=20, pady=10)
        ttk.Radiobutton(format_frame, text="Audio Only (MP3)", variable=self.format_var, value="audio").pack(
            side="left", padx=20, pady=10)

        # Progress Bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(root, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(pady=20, padx=20, fill="x")

        # Status Label
        self.status_label = tk.Label(root, text="Ready", fg="grey")
        self.status_label.pack()

        # Download Button
        self.download_btn = tk.Button(root, text="Start Download", bg="#e62117", fg="white",
                                      font=("Helvetica", 12, "bold"), command=self.start_download_thread)
        self.download_btn.pack(pady=10, ipadx=20, ipady=5)

    def browse_folder(self):
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.path_var.set(folder_selected)

    def start_download_thread(self):
        """Starts the download in a separate thread to keep UI responsive."""
        url = self.url_entry.get().strip()
        path = self.path_var.get()

        if not url:
            messagebox.showerror("Error", "Please enter a YouTube URL")
            return
        if not path:
            messagebox.showerror("Error", "Please select a save folder")
            return

        # Disable button to prevent double clicks
        self.download_btn.config(state="disabled", text="Downloading...")
        self.status_label.config(text="Initializing...", fg="blue")
        self.progress_var.set(0)

        # Run download in a worker thread
        thread = threading.Thread(target=self.download_logic, args=(url, path))
        thread.start()

    def progress_hook(self, d):
        """Callback function that yt-dlp calls during download."""
        if d['status'] == 'downloading':
            # Calculate percentage
            try:
                p = d.get('_percent_str', '0%').replace('%', '')
                self.progress_var.set(float(p))
                self.status_label.config(text=f"Downloading: {d['_percent_str']} | Speed: {d.get('_speed_str', 'N/A')}")
                self.root.update_idletasks()  # Force UI update
            except Exception:
                pass
        elif d['status'] == 'finished':
            self.status_label.config(text="Processing complete. Finalizing...", fg="green")
            self.progress_var.set(100)

    def download_logic(self, url, path):
        """The core download logic using yt-dlp."""
        try:
            ydl_opts = {
                'outtmpl': f'{path}/%(title)s.%(ext)s',
                'progress_hooks': [self.progress_hook],
                'quiet': True,
                'no_warnings': True,
            }

            # Check if FFmpeg is installed on the system
            ffmpeg_available = shutil.which('ffmpeg') is not None

            if self.format_var.get() == 'audio':
                if ffmpeg_available:
                    # If FFmpeg is present, we can convert to MP3
                    ydl_opts.update({
                        'format': 'bestaudio/best',
                        'postprocessors': [{
                            'key': 'FFmpegExtractAudio',
                            'preferredcodec': 'mp3',
                            'preferredquality': '192',
                        }],
                    })
                else:
                    # Fallback: Download best audio (m4a/webm) without conversion
                    ydl_opts.update({'format': 'bestaudio/best'})
                    print("Note: FFmpeg not found. Downloading native audio format (e.g., m4a).")
            else:
                # Video Mode
                if ffmpeg_available:
                    # Best video + best audio (Requires FFmpeg to merge)
                    ydl_opts.update({'format': 'bestvideo+bestaudio/best'})
                else:
                    # Fallback: Best single file (Usually 720p, no merge needed)
                    ydl_opts.update({'format': 'best'})
                    print("Note: FFmpeg not found. Downloading best single file (720p).")

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            # Success feedback (back on main thread essentially)
            self.root.after(0, lambda: messagebox.showinfo("Success", "Download Completed Successfully!"))
            self.root.after(0, lambda: self.status_label.config(text="Download Complete", fg="green"))

        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"An error occurred: {str(e)}"))
            self.root.after(0, lambda: self.status_label.config(text="Error Occurred", fg="red"))

        finally:
            # Re-enable button
            self.root.after(0, lambda: self.download_btn.config(state="normal", text="Start Download"))


if __name__ == "__main__":
    root = tk.Tk()
    app = YouTubeDownloaderApp(root)
    root.mainloop()