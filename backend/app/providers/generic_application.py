import os
import json
import subprocess
import psutil
from pathlib import Path
from app.domain.resource import Resource
from app.domain.state import DesiredState, CurrentState
from app.providers.base import BaseProvider


class GenericApplicationProvider(BaseProvider):
    """
    Provider that launches and tracks a generic local application or process.
    Tracks processes using a PID and creation time stored in .aegis/run/{resource_id}.json
    """

    def _get_tracking_file(self, resource_id: str) -> Path:
        # We store the tracking files in the backend directory .aegis/run
        base_dir = Path(__file__).parent.parent.parent.parent / ".aegis" / "run"
        base_dir.mkdir(parents=True, exist_ok=True)
        return base_dir / f"{resource_id}.json"

    def _get_running_process(self, resource: Resource) -> psutil.Process | None:
        """
        Reads the tracking file and returns the psutil.Process if it is still running
        and matches the creation time (preventing PID recycling issues).
        """
        tracking_file = self._get_tracking_file(str(resource.id))

        if tracking_file.exists():
            try:
                with open(tracking_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                pid = data.get("pid")
                create_time = data.get("create_time")
                
                if pid and create_time:
                    process = psutil.Process(pid)
                    
                    # Compare creation times to prevent matching a recycled PID
                    # We allow a small tolerance in float comparison if necessary, but psutil usually returns exact float
                    if abs(process.create_time() - create_time) < 0.1:
                        return process
                
            except (json.JSONDecodeError, psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            except Exception:
                pass

        # Fallback: scan all system processes for the exact executable path
        # This allows us to detect applications launched before Aegis, or manually relaunched by the user.
        expected_exe = resource.config.get("executable")
        if expected_exe and isinstance(expected_exe, str):
            try:
                # Normalize the expected path for comparison
                expected_norm = os.path.normcase(os.path.normpath(expected_exe))
                
                # Iterate through all running processes
                for proc in psutil.process_iter(['exe']):
                    try:
                        proc_exe = proc.info.get('exe')
                        if proc_exe:
                            proc_norm = os.path.normcase(os.path.normpath(proc_exe))
                            if proc_norm == expected_norm:
                                # Found the application!
                                # Let's update the tracking file so we can fast-path next time.
                                try:
                                    tracking_data = {
                                        "pid": proc.pid,
                                        "create_time": proc.create_time(),
                                        "executable": expected_exe
                                    }
                                    with open(tracking_file, "w", encoding="utf-8") as f:
                                        json.dump(tracking_data, f)
                                except Exception:
                                    pass # Best effort tracking update
                                    
                                return proc
                    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                        continue
            except Exception:
                pass

        return None

    async def validate(self, resource: Resource) -> None:
        """Validates the configuration."""
        if "executable" not in resource.config:
            raise ValueError(f"GenericApplicationProvider requires 'executable' in config for resource {resource.id}")
        
        executable = resource.config["executable"]
        if not isinstance(executable, str) or not executable.strip():
            raise ValueError(f"'executable' must be a non-empty string for resource {resource.id}")

        args = resource.config.get("args", [])
        if not isinstance(args, list):
            raise ValueError(f"'args' must be a list for resource {resource.id}")

    def _verify_window_titles(self, executable: str, project_path: str) -> bool:
        import ctypes
        import os
        
        titles = []
        EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def callback(hwnd, lParam):
            if ctypes.windll.user32.IsWindowVisible(hwnd):
                length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buff = ctypes.create_unicode_buffer(length + 1)
                    ctypes.windll.user32.GetWindowTextW(hwnd, buff, length + 1)
                    titles.append(buff.value)
            return True
        ctypes.windll.user32.EnumWindows(EnumWindowsProc(callback), 0)
        
        app_base = os.path.splitext(os.path.basename(executable))[0].lower()
        project_name = os.path.basename(project_path.strip('"')).lower()
        
        for t in titles:
            t_lower = t.lower()
            if project_name in t_lower and app_base in t_lower:
                return True
                
        return False

    async def detect(self, resource: Resource) -> str:
        """Detects if the process is running and verifies the target."""
        executable = resource.config.get("executable")
        args = resource.config.get("args", [])
        project_path = args[0] if args else None
        
        # 1. Check if the exact process we launched is still running
        process = self._get_running_process(resource)
        if process:
            try:
                if process.is_running() and process.status() != psutil.STATUS_ZOMBIE:
                    # If the tracked launcher is still alive, we trust it's running
                    return CurrentState.RUNNING.value
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
                
        # 2. Verify via command lines of all matching executables (for single-instance apps where launcher died)
        if executable and project_path:
            import os
            expected_norm = os.path.normcase(os.path.normpath(executable))
            try:
                for proc in psutil.process_iter(['exe', 'cmdline']):
                    try:
                        proc_exe = proc.info.get('exe')
                        if proc_exe and os.path.normcase(os.path.normpath(proc_exe)) == expected_norm:
                            cmdline = proc.info.get('cmdline') or []
                            for arg in cmdline:
                                if project_path in arg:
                                    return CurrentState.RUNNING.value
                    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                        continue
            except Exception:
                pass
                
        # 3. Verify via Window Titles (for single-instance apps that hide cmdline)
        if executable and project_path:
            if self._verify_window_titles(executable, project_path):
                return CurrentState.RUNNING.value
        
        # 4. If we launched it recently (tracking file exists) but cannot verify, return READY
        # This honestly represents "dispatched but unverified" to prevent infinite retries.
        tracking_file = self._get_tracking_file(str(resource.id))
        if tracking_file.exists():
            return CurrentState.READY.value
                
        return CurrentState.STOPPED.value

    async def reconcile(self, resource: Resource, current_state: str) -> bool:
        """
        Reconciliation decision.
        If desired is RUNNING, and current is not RUNNING or READY, action required.
        If desired is STOPPED/ABSENT, and current is RUNNING, action required.
        """
        if resource.desired_state == DesiredState.RUNNING:
            return current_state not in (CurrentState.RUNNING.value, CurrentState.READY.value)
        elif resource.desired_state in (DesiredState.STOPPED, DesiredState.ABSENT):
            return current_state == CurrentState.RUNNING.value
        
        # Default behavior for other states
        return current_state != resource.desired_state.value

    async def execute(self, resource: Resource) -> None:
        """Launches the application."""
        executable = resource.config["executable"]
        args = resource.config.get("args", [])
        command_line = resource.config.get("command_line")
        
        if command_line:
            command = command_line
        else:
            command = [executable] + args

        # Use CREATE_NEW_CONSOLE on Windows so the application is visible
        creationflags = 0
        if os.name == 'nt':
            creationflags = subprocess.CREATE_NEW_CONSOLE

        try:
            # We don't want to wait for it, so we don't use check_call or await communicate
            process = subprocess.Popen(
                command,
                creationflags=creationflags
            )
            
            # Immediately get the creation time via psutil
            ps_proc = psutil.Process(process.pid)
            create_time = ps_proc.create_time()
            
            # Write tracking file
            tracking_file = self._get_tracking_file(str(resource.id))
            tracking_data = {
                "pid": process.pid,
                "create_time": create_time,
                "executable": executable
            }
            with open(tracking_file, "w", encoding="utf-8") as f:
                json.dump(tracking_data, f)
                
        except Exception as e:
            raise RuntimeError(f"Failed to launch application {executable}: {e}")

    async def verify(self, resource: Resource) -> bool:
        """Verifies if the application successfully launched and is running."""
        current_state = await self.detect(resource)
        
        if resource.desired_state == DesiredState.RUNNING:
            return current_state in (CurrentState.RUNNING.value, CurrentState.READY.value)
        elif resource.desired_state in (DesiredState.STOPPED, DesiredState.ABSENT):
            return current_state != CurrentState.RUNNING.value
            
        return current_state == resource.desired_state.value

    async def stop(self, resource: Resource) -> None:
        """Terminates the application."""
        process = self._get_running_process(resource)
        if process:
            try:
                process.terminate()
                process.wait(timeout=3)
            except psutil.TimeoutExpired:
                process.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
                
        tracking_file = self._get_tracking_file(str(resource.id))
        if tracking_file.exists():
            try:
                tracking_file.unlink()
            except OSError:
                pass
