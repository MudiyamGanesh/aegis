"""
Splash screen component for Aegis.
"""

import tkinter as tk


class SplashWindow(tk.Tk):
    """
    Borderless, centered splash screen showing Aegis loading.
    """

    def __init__(self, duration_ms: int = 1500) -> None:
        super().__init__()
        self.duration_ms = duration_ms
        
        # Configure window
        self.title("Aegis")
        self.overrideredirect(True)  # Remove window title bar and border
        self.configure(bg="#1E1E1E")  # Dark gray theme background
        
        # Center the window on the screen
        width = 400
        height = 250
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")
        
        # Title Widget
        title_label = tk.Label(
            self,
            text="AEGIS",
            font=("Segoe UI", 24, "bold"),
            fg="#FFFFFF",
            bg="#1E1E1E"
        )
        title_label.pack(pady=(50, 10))
        
        # Subtitle Widget
        sub_label = tk.Label(
            self,
            text="Workspace Orchestration Engine",
            font=("Segoe UI", 12),
            fg="#AAAAAA",
            bg="#1E1E1E"
        )
        sub_label.pack(pady=5)
        
        # Status loading message
        status_label = tk.Label(
            self,
            text="Initializing...",
            font=("Segoe UI", 10, "italic"),
            fg="#56B6C2",  # Sleek cyan/blue tone
            bg="#1E1E1E"
        )
        status_label.pack(pady=(25, 5))
        
        # Version footer
        ver_label = tk.Label(
            self,
            text="Version 1.0",
            font=("Segoe UI", 8),
            fg="#666666",
            bg="#1E1E1E"
        )
        ver_label.pack(side="bottom", pady=10)
        
        # Automatically close window after delay
        self.after(self.duration_ms, self.destroy)
