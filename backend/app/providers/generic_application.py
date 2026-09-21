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

    def _verify_window_titles(self, executable: str, context_target: str) -> bool:
        from app.domain.context import Context
        from app.state.runtime_identity import RuntimeIdentityDetector, ContextRuntimeStatus
        detector = RuntimeIdentityDetector()
        context = Context.from_legacy({"project_path": context_target})
        state = detector.evaluate_runtime_state(executable, context)
        return state.status == ContextRuntimeStatus.CONTEXT_MATCH

    async def detect_context_state(self, resource: Resource) -> Optional["ContextRuntimeState"]:
        """Detects the ContextRuntimeState using live process and window title inspection."""
        from app.domain.context import Context
        from app.state.runtime_identity import RuntimeIdentityDetector, ContextRuntimeState

        context = resource.get_context()
        if not context and resource.config.get("project_path"):
            context = Context.from_legacy(resource.config)
        if not context:
            return None

        executable = resource.config.get("executable")
        if not executable:
            return None

        process = self._get_running_process(resource)
        tracked_proc_info = None
        if process:
            try:
                if process.is_running() and process.status() != psutil.STATUS_ZOMBIE:
                    p_name = process.name() if callable(getattr(process, "name", None)) else getattr(process, "name", "")
                    p_exe = process.exe() if callable(getattr(process, "exe", None)) else (getattr(process, "info", {}).get("exe") or "")
                    p_cmd = process.cmdline() if callable(getattr(process, "cmdline", None)) else getattr(process, "cmdline", [])
                    tracked_proc_info = {
                        "pid": getattr(process, "pid", None),
                        "name": p_name,
                        "exe": p_exe,
                        "cmdline": p_cmd
                    }
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, AttributeError):
                pass

        extra = [tracked_proc_info] if tracked_proc_info else None
        detector = getattr(self, "_runtime_detector", None) or RuntimeIdentityDetector()
        return detector.evaluate_runtime_state(executable, context, extra_processes=extra)

    async def detect(self, resource: Resource) -> str:
        """Detects if the process is running and verifies the context."""
        executable = resource.config.get("executable")
        args = resource.config.get("args", [])
        
        from app.domain.context import Context
        from app.state.runtime_identity import RuntimeIdentityDetector, ContextRuntimeStatus
        
        context = resource.get_context()
        if not context and resource.config.get("project_path"):
            context = Context.from_legacy(resource.config)
        
        # 1. Check if the exact process we launched is still running
        process = self._get_running_process(resource)
        process_alive = False
        tracked_proc_info = None
        if process:
            try:
                if process.is_running() and process.status() != psutil.STATUS_ZOMBIE:
                    process_alive = True
                    try:
                        p_name = process.name() if callable(getattr(process, "name", None)) else getattr(process, "name", "")
                        p_exe = process.exe() if callable(getattr(process, "exe", None)) else (getattr(process, "info", {}).get("exe") or "")
                        p_cmd = process.cmdline() if callable(getattr(process, "cmdline", None)) else getattr(process, "cmdline", [])
                        tracked_proc_info = {
                            "pid": getattr(process, "pid", None),
                            "name": p_name,
                            "exe": p_exe,
                            "cmdline": p_cmd
                        }
                    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, AttributeError):
                        pass
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                process = None
                
        # 2. Application-only behavior: for resources without a Context,
        # a valid running tracked process establishes RUNNING.
        if context is None:
            if process_alive:
                return CurrentState.RUNNING.value
            if executable:
                detector = RuntimeIdentityDetector()
                extra = [tracked_proc_info] if tracked_proc_info else None
                runtime_state = detector.evaluate_runtime_state(executable, context=None, extra_processes=extra)
                if runtime_state.status == ContextRuntimeStatus.CONTEXT_MATCH:
                    return CurrentState.RUNNING.value
            tracking_file = self._get_tracking_file(str(resource.id))
            if tracking_file.exists():
                return CurrentState.READY.value
            return CurrentState.STOPPED.value

        # 3. Context-aware resources: tracked process must NOT establish RUNNING solely
        # because its tracked PID is alive. Must still be verified against RuntimeIdentityDetector.
        runtime_state = await self.detect_context_state(resource)
        if runtime_state is not None:
            if runtime_state.status == ContextRuntimeStatus.CONTEXT_MATCH:
                return CurrentState.RUNNING.value
            elif runtime_state.status == ContextRuntimeStatus.DIFFERENT_CONTEXT:
                return CurrentState.STOPPED.value
            elif runtime_state.status == ContextRuntimeStatus.CONTEXT_UNKNOWN:
                # UNKNOWN must remain UNKNOWN; never convert it into a match!
                if process_alive:
                    return CurrentState.READY.value
                tracking_file = self._get_tracking_file(str(resource.id))
                if tracking_file.exists():
                    return CurrentState.READY.value
                return CurrentState.STOPPED.value
            elif runtime_state.status == ContextRuntimeStatus.APP_NOT_RUNNING:
                return CurrentState.STOPPED.value

        tracking_file = self._get_tracking_file(str(resource.id))
        if tracking_file.exists():
            return CurrentState.READY.value
                
        return CurrentState.STOPPED.value

    async def reconcile(self, resource: Resource, current_state: str) -> bool:
        """
        Reconciliation decision.
        Returns True if execution is required to reach the desired state.
        Returns False if already satisfied.
        """
        context = resource.get_context()
        if not context and resource.config.get("project_path"):
            from app.domain.context import Context
            context = Context.from_legacy(resource.config)

        # 1. Context-aware reconciliation
        if context is not None:
            if resource.desired_state == DesiredState.RUNNING:
                # An Application + Context resource is satisfied ONLY when
                # its configured Context is confirmed active (CONTEXT_MATCH -> RUNNING).
                # READY (unknown), STOPPED (different context or not running) require action.
                return current_state != CurrentState.RUNNING.value
            elif resource.desired_state in (DesiredState.STOPPED, DesiredState.ABSENT):
                return current_state == CurrentState.RUNNING.value

        # 2. Application-only reconciliation (preserves existing Step 1 & 2 behavior)
        if resource.desired_state == DesiredState.RUNNING:
            return current_state not in (CurrentState.RUNNING.value, CurrentState.READY.value)
        elif resource.desired_state in (DesiredState.STOPPED, DesiredState.ABSENT):
            return current_state == CurrentState.RUNNING.value
        
        # Default behavior for other states
        return current_state != resource.desired_state.value

    async def execute(self, resource: Resource) -> None:
        """Launches the application with its configured context if applicable."""
        executable = resource.config["executable"]
        command_line = resource.config.get("command_line")
        
        # 1. Explicit command_line has top precedence (preserves explicit command_line behavior)
        if command_line:
            command = command_line
        else:
            context = resource.get_context()
            if not context and resource.config.get("project_path"):
                from app.domain.context import Context
                context = Context.from_legacy(resource.config)

            # 2. Context-aware resources: derive launch arguments directly from Context model
            if context:
                from app.domain.context import ContextType
                ctype = context.context_type
                if ctype in (ContextType.FILE_FOLDER, ContextType.FILE, ContextType.FOLDER) and context.path:
                    context_args = [context.path.strip('"')]
                elif ctype == ContextType.BROWSER_PROFILE_WEBSITE:
                    context_args = []
                    if context.profile:
                        context_args.append(f"--profile-directory={context.profile}")
                    if context.url:
                        context_args.append(context.url)
                elif ctype == ContextType.VIRTUAL_MACHINE and context.vm_name:
                    context_args = ["startvm", context.vm_name]
                elif ctype in (ContextType.WEBSITE, ContextType.BROWSER_WEBSITE):
                    context_args = [context.url] if context.url else []
                elif ctype == ContextType.BROWSER_PROFILE_GROUP:
                    context_args = []
                    if context.profile:
                        context_args.append(f"--profile-directory={context.profile}")
                    if context.group:
                        context_args.append(f"--group={context.group}")
                elif ctype == ContextType.VAULT:
                    if context.path:
                        context_args = [context.path.strip('"')]
                    elif context.vault_name:
                        context_args = [context.vault_name]
                    else:
                        context_args = []
                elif ctype == ContextType.DOCUMENTS and context.documents:
                    context_args = [d.strip('"') for d in context.documents]
                else:
                    context_args = list(resource.config.get("args", []))

                command = [executable] + context_args
            else:
                # 3. Application-only resources: preserve existing behavior using config["args"]
                args = list(resource.config.get("args", []))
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
