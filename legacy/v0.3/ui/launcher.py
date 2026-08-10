"""
Workspace Launcher component for Aegis.
"""

import sys
import tkinter as tk
from pathlib import Path

from engine.workspace_loader import discover_workspaces, load_workspace
from core.exceptions import WorkspaceError
from ui.progress import ProgressFrame


class LauncherFrame(tk.Frame):
    """
    Frame responsible for workspace profile discovery, listing, and user selection.
    """

    def __init__(self, parent: tk.Tk, on_select_callback: Path) -> None:
        super().__init__(parent, bg="#1E1E1E")
        self.parent = parent
        self.on_select = on_select_callback
        self.workspaces: list[tuple[Path, Any]] = []

        self._load_workspaces()
        self._create_widgets()
        self._bind_keys()

    def _load_workspaces(self) -> None:
        paths = discover_workspaces()
        for path in paths:
            try:
                ws = load_workspace(path)
                self.workspaces.append((path, ws))
            except WorkspaceError:
                # Loader already logs failures
                pass
        # Sort alphabetically by name
        self.workspaces.sort(key=lambda item: item[1].name.lower())

    def _create_widgets(self) -> None:
        # Main Title
        title_label = tk.Label(
            self,
            text="AEGIS",
            font=("Segoe UI", 20, "bold"),
            fg="#FFFFFF",
            bg="#1E1E1E"
        )
        title_label.pack(pady=(30, 5))

        # Subtitle
        subtitle_label = tk.Label(
            self,
            text="Choose a Workspace",
            font=("Segoe UI", 12),
            fg="#AAAAAA",
            bg="#1E1E1E"
        )
        subtitle_label.pack(pady=(0, 20))

        # Listbox for profiles
        self.listbox = tk.Listbox(
            self,
            bg="#252526",
            fg="#FFFFFF",
            selectbackground="#007ACC",
            selectforeground="#FFFFFF",
            font=("Segoe UI", 11),
            borderwidth=0,
            highlightthickness=1,
            highlightbackground="#3F3F46",
            highlightcolor="#007ACC",
            activestyle="none",
            height=8,
            width=45
        )
        self.listbox.pack(pady=10)

        # Populate with prefix index
        for idx, (path, ws) in enumerate(self.workspaces, 1):
            self.listbox.insert(tk.END, f"  [{idx}]  {ws.name}")

        # Set default selection
        if self.workspaces:
            self.listbox.selection_set(0)
            self.listbox.activate(0)
            self.listbox.focus_set()

        # Keyboard Navigation Help
        separator = tk.Frame(self, height=1, bg="#3F3F46", width=360)
        separator.pack(pady=(15, 10))

        help_label = tk.Label(
            self,
            text="Use ↑/↓ arrows to navigate, Enter to launch.\nPress 1-9 for quick selection, or Esc to exit.",
            font=("Segoe UI", 9),
            fg="#888888",
            bg="#1E1E1E",
            justify="center"
        )
        help_label.pack()

    def _bind_keys(self) -> None:
        # Binding double clicks and enter
        self.listbox.bind("<Double-Button-1>", lambda e: self._launch_selected())
        self.listbox.bind("<Return>", lambda e: self._launch_selected())

        # Bind numeric shortcut keys 1-9
        for i in range(1, 10):
            self.parent.bind(str(i), lambda e, val=i: self._quick_launch(val))

        # Bind Esc key to exit
        self.parent.bind("<Escape>", lambda e: self.parent.destroy())

    def _launch_selected(self) -> None:
        selection = self.listbox.curselection()
        if selection:
            idx = selection[0]
            path, _ = self.workspaces[idx]
            self.on_select(path)

    def _quick_launch(self, key_num: int) -> None:
        idx = key_num - 1
        if 0 <= idx < len(self.workspaces):
            path, _ = self.workspaces[idx]
            self.on_select(path)


class AegisApp(tk.Tk):
    """
    Main application window and state machine.
    """

    def __init__(self) -> None:
        super().__init__()
        self.title("Aegis")
        self.configure(bg="#1E1E1E")
        self.resizable(False, False)

        # Center the window
        width = 500
        height = 420
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")

        # Keep on top while selecting
        self.attributes("-topmost", True)

        self.current_frame: tk.Frame | None = None
        self.show_launcher()

    def show_launcher(self) -> None:
        """
        Switches the frame to show the launcher list.
        """
        if self.current_frame:
            self.current_frame.destroy()

        self.current_frame = LauncherFrame(self, self.launch_workspace)
        self.current_frame.pack(fill="both", expand=True)

    def launch_workspace(self, workspace_path: Path) -> None:
        """
        Transitions window to start running the selected workspace.
        """
        # Disable topmost so that target windows can take focus
        self.attributes("-topmost", False)

        if self.current_frame:
            self.current_frame.destroy()

        self.current_frame = ProgressFrame(self, workspace_path)
        self.current_frame.pack(fill="both", expand=True)
