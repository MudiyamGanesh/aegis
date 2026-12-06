import os
import time
import subprocess
from app.domain.resource import Resource
from app.domain.state import DesiredState, CurrentState
from app.providers.base import BaseProvider


_OPENED_PATHS: dict[str, float] = {}
_VERIFY_TTL_SECONDS = 15.0


class LocalFileProvider(BaseProvider):
    """
    Provider for opening a local file or folder using the default system handler.
    Since we cannot easily track which application opens the file, this acts as a fire-and-forget mechanism.
    """

    async def validate(self, resource: Resource) -> None:
        if "path" not in resource.config:
            raise ValueError(f"LocalFileProvider requires 'path' in config for resource {resource.id}")

    def _normalize_path(self, path: str) -> str:
        norm = os.path.abspath(os.path.normpath(path))
        if os.name == 'nt':
            norm = norm.lower()
        return norm

    async def detect(self, resource: Resource) -> str:
        path = resource.config.get("path")
        if not path or not os.path.exists(path):
            return CurrentState.ABSENT.value
            
        target_norm = self._normalize_path(path)
        ts = _OPENED_PATHS.get(target_norm)
        if ts is not None and (time.monotonic() - ts) < _VERIFY_TTL_SECONDS:
            return CurrentState.READY.value

        basename = os.path.basename(path).lower()
        basename_no_ext = os.path.splitext(basename)[0].lower()
        print(f"[DEBUG File Verifier] target_norm={target_norm}, basename={basename}, basename_no_ext={basename_no_ext}")
        
        # Strategy 1: Strong Verification via Process Command Line
        import psutil
        try:
            for proc in psutil.process_iter(['cmdline']):
                cmdline = proc.info.get('cmdline')
                if not cmdline:
                    continue
                    
                for arg in cmdline[1:]:
                    if arg.startswith('-') or arg.startswith('/'):
                        continue
                        
                    arg_lower = arg.lower()
                    if basename in arg_lower:
                        arg_clean = arg.strip('"').strip("'")
                        try:
                            if os.path.isabs(arg_clean) or os.path.exists(arg_clean):
                                if self._normalize_path(arg_clean) == target_norm:
                                    print(f"[DEBUG File Verifier] Match found in cmdline of {proc.info.get('name')}: {arg_clean}")
                                    return CurrentState.READY.value
                        except Exception:
                            pass
        except Exception as e:
            print(f"[DEBUG File Verifier] Strategy 1 failed with {e}")
            pass
            
        # Strategy 2: Weak Verification via Window Title
        try:
            from app.providers.browser import _get_window_titles
            titles = _get_window_titles()
            print(f"[DEBUG File Verifier] Scanning {len(titles)} window titles...")
            for title in titles:
                title_lower = title.lower()
                if basename in title_lower or basename_no_ext in title_lower:
                    print(f"[DEBUG File Verifier] Match found in window title: {title}")
                    return CurrentState.READY.value
        except Exception as e:
            print(f"[DEBUG File Verifier] Strategy 2 failed with {e}")
            pass

        print(f"[DEBUG File Verifier] File {basename} not found in cmdline or window titles.")
        return CurrentState.STOPPED.value

    async def reconcile(self, resource: Resource, current_state: str) -> bool:
        # Only execute if we want it READY and it isn't already READY.
        if resource.desired_state == DesiredState.READY:
            return current_state != CurrentState.READY.value
        return False

    async def execute(self, resource: Resource) -> None:
        path = resource.config["path"]
        try:
            if os.name == 'nt':
                os.startfile(path)
            else:
                subprocess.Popen(["xdg-open", path])
            _OPENED_PATHS[self._normalize_path(path)] = time.monotonic()
        except Exception as e:
            raise RuntimeError(f"Failed to open path {path}: {e}")

    async def verify(self, resource: Resource) -> bool:
        # Verification succeeds as long as the file exists and we executed the command without error
        path = resource.config["path"]
        return os.path.exists(path)

    async def stop(self, resource: Resource) -> None:
        pass
