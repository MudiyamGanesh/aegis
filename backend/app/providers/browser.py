import os
import time
import logging
import shutil
import subprocess
import ctypes
from urllib.parse import urlparse
import psutil
from app.domain.resource import Resource
from app.domain.state import DesiredState, CurrentState
from app.providers.base import BaseProvider

logger = logging.getLogger(__name__)
_OPENED_URLS: dict[str, float] = {}
_VERIFY_TTL_SECONDS = 15.0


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
                return "default"
    except Exception:
        return "default"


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
        
        logger.debug(
            "BrowserProvider.detect url=%s norm=%s domain=%s last_path=%s browser=%s",
            url, target_url_norm, domain_main, last_path, browser,
        )

        try:
            titles = _get_window_titles()
            for title in titles:
                title_lower = title.lower()
                if title_lower.startswith("aegis") or "aegis workspace" in title_lower:
                    continue

                is_correct_browser = False
                if browser == "default":
                    is_correct_browser = any(
                        b in title_lower for b in ("edge", "chrome", "firefox", "brave")
                    )
                elif "edge" in browser and "edge" in title_lower:
                    is_correct_browser = True
                elif "chrome" in browser and "chrome" in title_lower:
                    is_correct_browser = True
                elif "firefox" in browser and "firefox" in title_lower:
                    is_correct_browser = True
                elif "brave" in browser and "brave" in title_lower:
                    is_correct_browser = True

                if not is_correct_browser:
                    continue

                # Strip trailing browser suffix before checking domain so "GitHub - Google Chrome"
                # does not falsely match domain_main="google".
                page_title_lower = title_lower
                for suffix in (
                    " - google chrome",
                    " - microsoft edge",
                    " - brave",
                    " — mozilla firefox",
                    " - mozilla firefox",
                ):
                    if page_title_lower.endswith(suffix):
                        page_title_lower = page_title_lower[: -len(suffix)]
                        break

                has_domain = bool(domain_main and domain_main in page_title_lower)

                path_match = False
                path_collision = False
                if last_path:
                    start_idx = 0
                    while True:
                        idx = page_title_lower.find(last_path, start_idx)
                        if idx == -1:
                            break
                        after_idx = idx + len(last_path)
                        while after_idx < len(page_title_lower) and page_title_lower[after_idx].isspace():
                            after_idx += 1
                        if after_idx < len(page_title_lower) and page_title_lower[after_idx] in ('/', '\\'):
                            path_collision = True
                            start_idx = idx + len(last_path)
                        else:
                            path_match = True
                            break

                if last_path:
                    if path_collision and not path_match:
                        continue
                    if not (path_match or has_domain):
                        continue
                else:
                    if not has_domain:
                        continue

                return CurrentState.RUNNING.value

        except Exception as e:
            logger.warning("Exception during browser detection: %s", e)

        ts = _OPENED_URLS.get(target_url_norm)
        if ts is not None and (time.monotonic() - ts) < _VERIFY_TTL_SECONDS and self._is_browser_process_running(browser):
            return CurrentState.RUNNING.value

        return CurrentState.STOPPED.value

    def _is_browser_process_running(self, browser: str) -> bool:
        targets = {
            "google chrome": ("chrome.exe",),
            "microsoft edge": ("msedge.exe",),
            "firefox": ("firefox.exe",),
            "brave": ("brave.exe",),
        }
        expected = targets.get(browser, ("chrome.exe", "msedge.exe", "firefox.exe", "brave.exe"))
        try:
            for proc in psutil.process_iter(["name"]):
                name = (proc.info.get("name") or "").lower()
                if name in expected:
                    return True
        except Exception:
            pass
        return False

    async def reconcile(self, resource: Resource, current_state: str) -> bool:
        if resource.desired_state == DesiredState.RUNNING:
            return current_state != CurrentState.RUNNING.value
        return False

    async def execute(self, resource: Resource) -> None:
        url = resource.config["url"]
        target_url_norm = _normalize_url(url)
        raw_browser = resource.config.get("browser", "default").lower()

        exe_map = {
            "google chrome": "chrome",
            "microsoft edge": "msedge",
            "firefox": "firefox",
            "brave": "brave",
        }

        try:
            if raw_browser == "default":
                os.startfile(url)
            else:
                cmd_name = exe_map.get(raw_browser)
                resolved = shutil.which(cmd_name) if cmd_name else None
                if resolved:
                    subprocess.Popen([resolved, url])
                else:
                    os.startfile(url)
            _OPENED_URLS[target_url_norm] = time.monotonic()
        except Exception as e:
            raise RuntimeError(f"Failed to launch browser for {url}: {e}")

    async def verify(self, resource: Resource) -> bool:
        # We assume it succeeds because we delegate to the OS
        return True

    async def stop(self, resource: Resource) -> None:
        # Stopping a specific browser tab is not supported
        pass
