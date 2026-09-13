import pytest
import os
from unittest.mock import patch, MagicMock

from app.discovery.application import discover_applications, validate_application_path, AppRecord

def test_validate_application_path(tmp_path):
    # Test non-existent path
    assert not validate_application_path(str(tmp_path / "doesnotexist.exe"))
    
    # Test empty path
    assert not validate_application_path("")
    assert not validate_application_path(None)
    
    # Test valid path
    valid_file = tmp_path / "app.exe"
    valid_file.write_text("dummy")
    assert validate_application_path(str(valid_file))
    
    # Test directory (should be false, must be a file)
    valid_dir = tmp_path / "appdir"
    valid_dir.mkdir()
    assert not validate_application_path(str(valid_dir))

@patch("app.discovery.application.platform.system")
def test_discovery_non_windows(mock_system):
    # Should return empty on non-Windows
    mock_system.return_value = "Linux"
    apps = discover_applications()
    assert len(apps) == 0

@patch("app.discovery.application.platform.system")
@patch("app.discovery.application.os.path.exists")
@patch("app.discovery.application._get_uninstall_records")
@patch("app.discovery.application._get_start_apps")
def test_discovery_windows(mock_get_start_apps, mock_get_uninstall, mock_exists, mock_system):
    mock_system.return_value = "Windows"
    mock_exists.return_value = True  # Pretend all paths exist
    
    # Mock uninstall records
    mock_get_uninstall.return_value = [
        {"display_name": "Google Chrome", "install_location": "C:\\Program Files\\Google\\Chrome", "display_icon": "", "publisher": "Google"},
        {"display_name": "Microsoft Visual Studio Code", "install_location": "C:\\Program Files\\VSCode", "display_icon": "", "publisher": "Microsoft Corporation"}
    ]
    
    # Mock start apps
    mock_get_start_apps.return_value = [
        {"Name": "Android Studio", "AppID": "C:\\Program Files\\Android\\Android Studio\\bin\\studio64.exe"},
        {"Name": "Calculator", "AppID": "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"},
        {"Name": "Google Calendar", "AppID": "Chrome._crx_kjbdgfilnfpgamdcdgpehopbep"},
        {"Name": "Google Chrome", "AppID": "Chrome"} # Should deduplicate with App Paths Chrome
    ]
    
    # Mock winreg
    import sys
    mock_winreg = MagicMock()
    sys.modules['winreg'] = mock_winreg
    
    # Setup mock keys
    mock_winreg.HKEY_LOCAL_MACHINE = 1
    mock_winreg.HKEY_CURRENT_USER = 2
    mock_winreg.KEY_READ = 3
    
    mock_key = MagicMock()
    mock_winreg.OpenKey.return_value.__enter__.return_value = mock_key
    mock_winreg.QueryInfoKey.side_effect = [(2, 0, 0), (0, 0, 0)] # First hive has 2 keys, second has 0
    
    # Fake App Paths
    mock_winreg.EnumKey.side_effect = ["chrome.exe", "code.exe", "dllhost.exe"]
    mock_winreg.QueryValueEx.side_effect = [
        ("C:\\Program Files\\Google\\Chrome\\chrome.exe", 1),
        ("C:\\Program Files\\VSCode\\Code.exe", 1),
        ("C:\\Windows\\System32\\dllhost.exe", 1)  # noisy executable
    ]
    
    # Override QueryInfoKey to return 3 keys
    mock_winreg.QueryInfoKey.side_effect = [(3, 0, 0), (0, 0, 0)]
    
    apps = discover_applications()
    
    assert len(apps) == 5
    
    # Order should be alphabetical by display name
    assert apps[0].display_name == "Android Studio"
    assert apps[0].app_type == "desktop"
    assert apps[0].executable_path == "C:\\Program Files\\Android\\Android Studio\\bin\\studio64.exe"
    
    assert apps[1].display_name == "Calculator"
    assert apps[1].app_type == "packaged"
    assert apps[1].executable_path == "shell:AppsFolder\\Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"
    
    assert apps[2].display_name == "Google Calendar"
    assert apps[2].app_type == "pwa"
    assert apps[2].executable_path == "shell:AppsFolder\\Chrome._crx_kjbdgfilnfpgamdcdgpehopbep"
    
    assert apps[3].display_name == "Google Chrome"
    assert apps[3].app_type == "desktop"
    assert apps[3].source == "start_menu"
    assert apps[3].executable_path == "C:\\Program Files\\Google\\Chrome\\chrome.exe"
    
    assert apps[4].display_name == "Microsoft Visual Studio Code"
    assert apps[4].app_type == "desktop"
    assert apps[4].publisher == "Microsoft Corporation"
    
    # Clean up
    del sys.modules['winreg']

def test_validate_application_path_shell():
    assert validate_application_path("shell:AppsFolder\\Microsoft.WindowsCalculator_8wekyb3d8bbwe!App")

