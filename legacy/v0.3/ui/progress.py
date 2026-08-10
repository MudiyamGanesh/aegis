"""
Execution Progress component for Aegis.
"""

import queue
import time
import tkinter as tk
from pathlib import Path
from typing import Any

from engine.workspace_engine import WorkspaceEngine


class ProgressFrame(tk.Frame):
    """
    Frame that executes a workspace, updates checklist icons,
    keeps timer ticking, and displays success/error states.
    """

    def __init__(self, parent: tk.Tk, workspace_path: Path) -> None:
        super().__init__(parent, bg="#1E1E1E")
        self.parent = parent
        self.workspace_path = workspace_path

        self.queue: queue.Queue = queue.Queue()
        self.engine = WorkspaceEngine()
        self.is_executing = False
        self.execution_start_time = 0.0
        self.action_rows: list[dict[str, tk.Label]] = []

        self._create_widgets()
        self._start_execution()

    def _create_widgets(self) -> None:
        # Title placeholder
        self.title_label = tk.Label(
            self,
            text="Preparing Workspace...",
            font=("Segoe UI", 16, "bold"),
            fg="#FFFFFF",
            bg="#1E1E1E"
        )
        self.title_label.pack(pady=(25, 10))

        # Status subtitle
        self.status_label = tk.Label(
            self,
            text="Initializing engine...",
            font=("Segoe UI", 10, "italic"),
            fg="#AAAAAA",
            bg="#1E1E1E"
        )
        self.status_label.pack(pady=(0, 15))

        # Actions checklist container box
        self.checklist_frame = tk.Frame(
            self,
            bg="#252526",
            bd=0,
            highlightbackground="#3F3F46",
            highlightthickness=1
        )
        self.checklist_frame.pack(fill="both", expand=True, padx=30, pady=(5, 15))

        # Loading text
        self.loading_label = tk.Label(
            self.checklist_frame,
            text="Loading workspace actions list...",
            fg="#888888",
            bg="#252526",
            font=("Segoe UI", 10)
        )
        self.loading_label.pack(expand=True)

        # Elapsed Timer Section
        self.timer_container = tk.Frame(self, bg="#1E1E1E")
        self.timer_container.pack(fill="x", side="bottom", pady=(5, 20))

        timer_title = tk.Label(
            self.timer_container,
            text="Elapsed Time",
            font=("Segoe UI", 8),
            fg="#666666",
            bg="#1E1E1E"
        )
        timer_title.pack()

        self.timer_label = tk.Label(
            self.timer_container,
            text="00:00",
            font=("Consolas", 14, "bold"),
            fg="#56B6C2",
            bg="#1E1E1E"
        )
        self.timer_label.pack()

    def _start_execution(self) -> None:
        self.is_executing = True
        self.execution_start_time = time.time()
        self._update_timer()

        # Build callback that pushes engine updates to our thread-safe queue
        def callback(event_type: str, event_data: Any) -> None:
            self.queue.put((event_type, event_data))

        # Delegate execution asynchronously to a daemon thread
        self.engine.execute_async(self.workspace_path, callback)

        # Start queue polling in the Tkinter main thread
        self.after(100, self._process_queue)

    def _update_timer(self) -> None:
        if self.is_executing:
            elapsed = int(time.time() - self.execution_start_time)
            mins, secs = divmod(elapsed, 60)
            self.timer_label.config(text=f"{mins:02d}:{secs:02d}")
            self.after(1000, self._update_timer)

    def _process_queue(self) -> None:
        try:
            while True:
                event_type, event_data = self.queue.get_nowait()
                self._handle_engine_event(event_type, event_data)
                self.queue.task_done()
        except queue.Empty:
            pass

        # Keep polling while running
        if self.is_executing:
            self.after(100, self._process_queue)

    def _handle_engine_event(self, event_type: str, event_data: Any) -> None:
        if event_type == "load_start":
            self.status_label.config(text="Loading workspace configuration...")
        elif event_type == "load_success":
            workspace = event_data
            self.title_label.config(text=f"Preparing {workspace.name} Workspace")
            self.status_label.config(text="Workspace configuration loaded.")
            self._build_checklist(workspace)
        elif event_type == "validation_start":
            self.status_label.config(text="Validating requirements and environment...")
        elif event_type == "validation_success":
            self.status_label.config(text="Validation passed. Launching workspace...")
        elif event_type == "action_start":
            idx, name = event_data
            self._update_action_state(idx, "running")
            self.status_label.config(text=f"Executing: {name}")
        elif event_type == "action_success":
            idx, _, _ = event_data
            self._update_action_state(idx, "success")
        elif event_type == "action_warning":
            idx, _, _, _ = event_data
            self._update_action_state(idx, "warning")
        elif event_type == "action_failed":
            idx, _, _, _ = event_data
            self._update_action_state(idx, "failed")
        elif event_type == "workspace_success":
            self.is_executing = False
            self._show_completion(event_data)
        elif event_type == "workspace_failed":
            self.is_executing = False
            self._show_failure(event_data)

    def _build_checklist(self, workspace: Any) -> None:
        self.loading_label.destroy()

        self.actions_container = tk.Frame(self.checklist_frame, bg="#252526")
        self.actions_container.pack(fill="both", expand=True, padx=15, pady=10)

        self.action_rows = []
        for idx, action_data in enumerate(workspace.actions):
            action_type = action_data.get("type")
            action_name = action_data.get("name", f"Action {idx+1} ({action_type})")

            row_frame = tk.Frame(self.actions_container, bg="#252526")
            row_frame.pack(fill="x", pady=4)

            # Bullet status icon
            icon_label = tk.Label(
                row_frame,
                text="•",
                font=("Segoe UI", 12, "bold"),
                fg="#666666",
                bg="#252526",
                width=3
            )
            icon_label.pack(side="left")

            # Name status label
            name_label = tk.Label(
                row_frame,
                text=action_name,
                font=("Segoe UI", 10),
                fg="#CCCCCC",
                bg="#252526",
                anchor="w"
            )
            name_label.pack(side="left", fill="x", expand=True)

            self.action_rows.append({
                "icon": icon_label,
                "name": name_label
            })

    def _update_action_state(self, idx: int, state: str) -> None:
        if 0 <= idx < len(self.action_rows):
            row = self.action_rows[idx]
            icon = row["icon"]
            name = row["name"]

            if state == "running":
                icon.config(text="⟳", fg="#61AFEF")  # Cyan/Blue rotating arrow
                name.config(fg="#FFFFFF", font=("Segoe UI", 10, "bold"))
            elif state == "success":
                icon.config(text="✓", fg="#98C379")  # Green check
                name.config(fg="#888888", font=("Segoe UI", 10))
            elif state == "warning":
                icon.config(text="⚠", fg="#E5C07B")  # Orange warning triangle
                name.config(fg="#888888", font=("Segoe UI", 10))
            elif state == "failed":
                icon.config(text="✗", fg="#E06C75")  # Red cross
                name.config(fg="#E06C75", font=("Segoe UI", 10))

    def _show_completion(self, total_duration: float) -> None:
        self.status_label.config(
            text=f"Completed successfully in {total_duration:.1f} seconds.",
            fg="#98C379"
        )
        self.checklist_frame.destroy()

        self.success_frame = tk.Frame(
            self,
            bg="#252526",
            bd=0,
            highlightbackground="#98C379",
            highlightthickness=1
        )
        self.success_frame.pack(fill="both", expand=True, padx=30, pady=(5, 15))

        success_title = tk.Label(
            self.success_frame,
            text="Workspace Ready",
            font=("Segoe UI", 18, "bold"),
            fg="#98C379",
            bg="#252526"
        )
        success_title.pack(expand=True, pady=(20, 5))

        duration_desc = tk.Label(
            self.success_frame,
            text=f"Completed in {total_duration:.1f} seconds.",
            font=("Segoe UI", 11),
            fg="#CCCCCC",
            bg="#252526"
        )
        duration_desc.pack(expand=True, pady=(0, 10))

        # Close exit button
        close_btn = tk.Button(
            self.success_frame,
            text="Close",
            font=("Segoe UI", 10, "bold"),
            bg="#3F3F46",
            fg="#FFFFFF",
            activebackground="#505055",
            activeforeground="#FFFFFF",
            borderwidth=0,
            padx=15,
            pady=5,
            command=self.parent.destroy
        )
        close_btn.pack(pady=(5, 15))

    def _show_failure(self, error_message: str) -> None:
        self.status_label.config(text="Workspace initialization aborted.", fg="#E06C75")
        self.checklist_frame.destroy()

        self.error_frame = tk.Frame(
            self,
            bg="#252526",
            bd=0,
            highlightbackground="#E06C75",
            highlightthickness=1
        )
        self.error_frame.pack(fill="both", expand=True, padx=30, pady=(5, 15))

        err_title = tk.Label(
            self.error_frame,
            text="Initialization Failed",
            font=("Segoe UI", 16, "bold"),
            fg="#E06C75",
            bg="#252526"
        )
        err_title.pack(pady=(15, 5))

        # Detailed error log box
        err_text = tk.Text(
            self.error_frame,
            wrap="word",
            bg="#1E1E1E",
            fg="#F44747",  # Soft error color
            font=("Consolas", 10),
            borderwidth=0,
            highlightthickness=0,
            padx=10,
            pady=10,
            height=6
        )
        err_text.pack(fill="both", expand=True, padx=15, pady=10)
        err_text.insert(tk.END, error_message)
        err_text.config(state="disabled")

        # Close exit button
        close_btn = tk.Button(
            self.error_frame,
            text="Close",
            font=("Segoe UI", 10, "bold"),
            bg="#3F3F46",
            fg="#FFFFFF",
            activebackground="#505055",
            activeforeground="#FFFFFF",
            borderwidth=0,
            padx=15,
            pady=5,
            command=self.parent.destroy
        )
        close_btn.pack(pady=(5, 15))
