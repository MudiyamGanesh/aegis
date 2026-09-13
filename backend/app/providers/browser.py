import os
import subprocess
import ctypes
from urllib.parse import urlparse
from app.domain.resource import Resource
from app.domain.state import DesiredState, CurrentState
from app.providers.base import BaseProvider


def _get_window_titles():
    """Returns a list of visible window titles using ctypes."""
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
    return titles


def _normalize_url(url: str) -> str:
    """Normalizes a URL for comparison."""
    if not url:
        return ""
    try:
        parsed = urlparse(url)
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()
        if scheme == 'http' and netloc.endswith(':80'):
            netloc = netloc[:-3]
        elif scheme == 'https' and netloc.endswith(':443'):
            netloc = netloc[:-4]
        path = parsed.path
        if path.endswith('/') and len(path) > 1:
            path = path.rstrip('/')
        elif not path:
            path = '/'
        from urllib.parse import urlunparse
        return urlunparse((scheme, netloc, path, parsed.params, parsed.query, parsed.fragment))
    except Exception:
        return url.lower()


def _get_default_browser() -> str:
    """Detects the Windows default browser by reading the UserChoice ProgId."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\Shell\Associations\UrlAssociations\http\UserChoice') as key:
            prog_id, _ = winreg.QueryValueEx(key, 'ProgId')
            prog_id = prog_id.lower()
            if "chrome" in prog_id:
                return "google chrome"
            elif "msedge" in prog_id or "edge" in prog_id:
                return "microsoft edge"
            elif "firefox" in prog_id:
                return "firefox"
            elif "brave" in prog_id:
                return "brave"
            else:
                raise RuntimeError(f"Unrecognized default browser ProgId: {prog_id}")
    except Exception as e:
        raise RuntimeError(f"Could not determine Windows default browser: {str(e)}")


class BrowserProvider(BaseProvider):
    """
    Provider for launching websites in a browser.
    Verifies state by robustly inspecting visible window titles.
    """

    async def validate(self, resource: Resource) -> None:
        if "url" not in resource.config:
            raise ValueError(f"BrowserProvider requires 'url' in config for resource {resource.id}")

    async def detect(self, resource: Resource) -> str:
        url = resource.config["url"]
        browser = resource.config.get("browser", "default").lower()
        if browser == "default":
            browser = _get_default_browser()
        
        target_url_norm = _normalize_url(url)
        parsed = urlparse(target_url_norm)
        
        domain = parsed.hostname or target_url_norm
        if domain.startswith("www."):
            domain = domain[4:]
        domain_main = domain.split('.')[0].lower() if domain else ""
        
        path = parsed.path
        path_parts = [p for p in path.split('/') if p]
        last_path = path_parts[-1].lower() if path_parts else ""
        
        log_path = "e:/wrkspc/Aegis/backend/diagnostic.log"
        with open(log_path, "a", encoding="utf-8") as logf:
            def log_msg(msg):
                print(msg)
                logf.write(msg + "\n")
                
            log_msg("\n" + "="*60)
            log_msg("DIAGNOSTIC LOG: BrowserProvider.detect")
            log_msg(f"1. Requested URL: {url}")
            log_msg(f"2. Normalized URL: {target_url_norm}")
            log_msg(f"3. Extracted domain_main: '{domain_main}'")
            log_msg(f"4. Extracted last_path: '{last_path}'")
            log_msg(f"   Requested browser identity: '{browser}'")
            log_msg("="*60)
            
            try:
                titles = _get_window_titles()
                log_msg(f"5. EnumWindows returned {len(titles)} visible windows.")
                
                for title in titles:
                    title_lower = title.lower()
                    log_msg(f"\nWINDOW TITLE: '{title}'")
                    
                    if title_lower.startswith("aegis") or "aegis workspace" in title_lower:
                        log_msg("  REJECTED: reason = Aegis UI window")
                        continue
                        
                    # Determine observable identity
                    has_domain = domain_main and domain_main in title_lower
                    
                    path_match = False
                    if last_path:
                        start_idx = 0
                        while True:
                            idx = title_lower.find(last_path, start_idx)
                            if idx == -1:
                                break
                            
                            after_idx = idx + len(last_path)
                            while after_idx < len(title_lower) and title_lower[after_idx].isspace():
                                after_idx += 1
                                
                            if after_idx < len(title_lower) and title_lower[after_idx] in ('/', '\\'):
                                start_idx = idx + len(last_path)
                            else:
                                path_match = True
                                break
                                
                    if last_path:
                        if not path_match:
                            log_msg(f"  REJECTED: reason = URL identity mismatch (path '{last_path}' invalid or not found)")
                            continue
                    else:
                        if not has_domain:
                            log_msg(f"  REJECTED: reason = URL identity mismatch (domain '{domain_main}' not found and no path provided)")
                            continue
                    # Finally, verify browser identity
                    is_correct_browser = False
                    if "edge" in browser and "edge" in title_lower:
                        is_correct_browser = True
                    elif "chrome" in browser and "chrome" in title_lower:
                        is_correct_browser = True
                    elif "firefox" in browser and "firefox" in title_lower:
                        is_correct_browser = True
                    elif "brave" in browser and "brave" in title_lower:
                        is_correct_browser = True
                        
                    if not is_correct_browser:
                        log_msg(f"  REJECTED: reason = browser identity mismatch (required '{browser}')")
                        continue
                        
                    log_msg("  MATCH: final_match = true")
                    log_msg("="*60)
                    return CurrentState.RUNNING.value
                    
            except Exception as e:
                log_msg(f"Exception during detection: {e}")
                
            log_msg("\nFINAL RESULT: STOPPED")
            log_msg("="*60 + "\n")
        return CurrentState.STOPPED.value

    async def reconcile(self, resource: Resource, current_state: str) -> bool:
        if resource.desired_state == DesiredState.RUNNING:
            return current_state != CurrentState.RUNNING.value
        return False

    async def execute(self, resource: Resource) -> None:
        url = resource.config["url"]
        browser = resource.config.get("browser", "default").lower()
        if browser == "default":
            browser = _get_default_browser()
        
        try:
            if browser == "google chrome":
                subprocess.Popen(["start", "chrome", url], shell=True)
            elif browser == "microsoft edge":
                subprocess.Popen(["start", "msedge", url], shell=True)
            elif browser == "firefox":
                subprocess.Popen(["start", "firefox", url], shell=True)
            elif browser == "brave":
                subprocess.Popen(["start", "brave", url], shell=True)
            else:
                os.startfile(url)
        except Exception:
            # Fallback to default
            os.startfile(url)

    async def verify(self, resource: Resource) -> bool:
        # We assume it succeeds because we delegate to the OS
        return True

    async def stop(self, resource: Resource) -> None:
        # Stopping a specific browser tab is not supported
        pass
