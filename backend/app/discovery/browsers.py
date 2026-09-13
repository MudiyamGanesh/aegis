import platform
from typing import List
from app.storage.registry import app_registry
import logging

logger = logging.getLogger(__name__)

KNOWN_BROWSERS = [
    "chrome",
    "msedge",
    "firefox",
    "brave",
    "opera",
    "vivaldi",
    "waterfox",
    "iexplore",
    "safari"
]

def get_installed_browsers() -> List[str]:
    """Returns a list of installed browser names based on the app registry."""
    browsers = set()
    for app in app_registry.get_all():
        if app.is_valid:
            # Check if it's a known browser by ID or executable name
            exe_name = app.id.lower()
            
            for kb in KNOWN_BROWSERS:
                if kb in exe_name:
                    browsers.add(app.display_name)
                    break
                    
    # Fallback if somehow none found (should not happen if they are installed)
    if not browsers:
        return ["Google Chrome", "Microsoft Edge"]
        
    return sorted(list(browsers))

def get_default_browser() -> str:
    """Gets the default browser name from the registry on Windows."""
    if platform.system() != "Windows":
        return ""
        
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\Shell\Associations\UrlAssociations\http\UserChoice") as key:
            prog_id, _ = winreg.QueryValueEx(key, "ProgId")
            
            prog_id = prog_id.lower()
            if "chrome" in prog_id:
                return "Google Chrome"
            if "edge" in prog_id or "msedge" in prog_id:
                return "Microsoft Edge"
            if "firefox" in prog_id:
                return "Firefox"
            if "brave" in prog_id:
                return "Brave"
            if "opera" in prog_id:
                return "Opera"
                
    except Exception as e:
        logger.debug(f"Failed to get default browser: {e}")
        
    return ""

def get_browser_inventory() -> dict:
    """Returns the installed browsers and the default browser."""
    browsers = get_installed_browsers()
    default_browser = get_default_browser()
    
    # Check if default browser string is in the installed list
    matched_default = ""
    if default_browser:
        for b in browsers:
            if default_browser.lower() in b.lower():
                matched_default = b
                break
                
    return {
        "browsers": browsers,
        "default_browser": matched_default or (browsers[0] if browsers else "")
    }
