import pytest
from unittest.mock import patch, MagicMock
import winreg
from app.discovery.capabilities import (
    _get_all_registry_file_evidence,
    _check_registry_file_capability,
    CapabilityResult
)
import app.discovery.capabilities as capabilities_module

def test_registry_file_capability_with_mocked_registry():
    # Clear the cache before test
    capabilities_module._registry_file_evidence_cache = None
    
    # We will mock winreg functions to simulate:
    # 1. .blend -> BlendFile -> "C:\\Blender\\blender.exe %1"
    # 2. .txt -> txtfile -> "C:\\Windows\\notepad.exe %1"
    # 3. .pdf -> missing command
    # 4. Applications\\winword.exe -> "C:\\Office\\winword.exe %1"
    
    # A mapping of (key_path) -> (value)
    # We will simulate a small subset of HKCR
    
    mock_hkcr = {
        ".blend": ("BlendFile",),
        ".blend\\OpenWithProgids": ["AlternateBlend"],
        ".txt": ("txtfile",),
        ".pdf": ("pdffile",),
        "Applications": ["winword.exe"],
        "BlendFile\\shell\\open\\command": ("\"C:\\Blender\\blender.exe\" \"%1\"",),
        "AlternateBlend\\shell\\open\\command": ("\"C:\\AltBlend\\altblend.exe\" \"%1\"",),
        "txtfile\\shell\\open\\command": ("\"C:\\Windows\\notepad.exe\" \"%1\"",),
        "pdffile\\shell\\open\\command": None,
        "Applications\\winword.exe\\shell\\open\\command": ("\"C:\\Office\\winword.exe\" \"%1\"",),
        "Applications\\notsupported.exe": {"NoOpenWith": ""}
    }

    class MockKey:
        def __init__(self, path):
            self.path = path
        def __enter__(self):
            return self
        def __exit__(self, exc_type, exc_val, exc_tb):
            pass

    def mock_open_key(key, sub_key, *args, **kwargs):
        # Strip trailing slashes
        sub_key = sub_key.strip('\\')
        
        if key == winreg.HKEY_CURRENT_USER:
             raise OSError("HKCU not mocked")
        
        # When opening root
        if sub_key == "":
            return MockKey("")
            
        if sub_key in mock_hkcr:
            return MockKey(sub_key)
            
        # Special case for NoOpenWith check
        if sub_key == "Applications\\notsupported.exe":
            return MockKey(sub_key)
            
        raise OSError(f"Key {sub_key} not found")

    def mock_query_info_key(key):
        if key.path == "":
            # Root keys: .blend, .txt, .pdf, Applications
            return (4, 0, 0)
        elif key.path == ".blend\\OpenWithProgids":
            return (1, 0, 0)
        elif key.path == "Applications":
            return (2, 0, 0)
        raise OSError("Info not available")

    def mock_enum_key(key, index):
        if key.path == "":
            return [".blend", ".txt", ".pdf", "Applications"][index]
        elif key.path == "Applications":
            return ["winword.exe", "notsupported.exe"][index]
        raise OSError("No more keys")

    def mock_enum_value(key, index):
        if key.path == ".blend\\OpenWithProgids":
            return (mock_hkcr[key.path][index], "", 1)
        raise OSError("No more values")

    def mock_query_value_ex(key, value_name):
        if value_name == "NoOpenWith" and key.path == "Applications\\notsupported.exe":
            return ("", 1)
            
        if value_name == "":
            val = mock_hkcr.get(key.path)
            if val is None or not val[0]:
                raise OSError("No default value")
            return (val[0], 1)
            
        raise OSError("Value not found")

    with patch('winreg.OpenKey', side_effect=mock_open_key), \
         patch('winreg.QueryInfoKey', side_effect=mock_query_info_key), \
         patch('winreg.EnumKey', side_effect=mock_enum_key), \
         patch('winreg.EnumValue', side_effect=mock_enum_value), \
         patch('winreg.QueryValueEx', side_effect=mock_query_value_ex), \
         patch('platform.system', return_value='Windows'):
         
        # 1. Test Blender (ProgID association)
        cmds = _get_all_registry_file_evidence()
        
        status, cmd, evidence_list = _check_registry_file_capability("blender.exe", "C:\\Blender\\blender.exe")
        assert status == CapabilityResult.SUPPORTED
        assert "blender.exe" in cmd.lower()
        assert len(evidence_list) == 1
        assert evidence_list[0].metadata["extension"] == ".blend"
        assert evidence_list[0].metadata["progid"] == "BlendFile"

        # 2. Test AltBlend (OpenWithProgids association)
        status, cmd, evidence_list = _check_registry_file_capability("altblend.exe", "C:\\AltBlend\\altblend.exe")
        assert status == CapabilityResult.SUPPORTED
        assert "altblend.exe" in cmd.lower()
        assert len(evidence_list) == 1
        assert evidence_list[0].metadata["extension"] == ".blend"
        assert evidence_list[0].metadata["progid"] == "AlternateBlend"

        # 3. Test Notepad (Direct ProgID)
        status, cmd, evidence_list = _check_registry_file_capability("notepad.exe", "C:\\Windows\\notepad.exe")
        assert status == CapabilityResult.SUPPORTED
        assert "notepad.exe" in cmd.lower()
        assert len(evidence_list) == 1
        assert evidence_list[0].metadata["extension"] == ".txt"
        
        # 4. Test Missing (PDF handler missing command)
        status, cmd, evidence_list = _check_registry_file_capability("acrobat.exe", "C:\\Adobe\\acrobat.exe")
        assert status == CapabilityResult.UNKNOWN
        assert cmd is None
        assert len(evidence_list) == 0

        # 5. Test WinWord (Applications\\exe_name Registration)
        status, cmd, evidence_list = _check_registry_file_capability("winword.exe", "C:\\Office\\winword.exe")
        assert status == CapabilityResult.SUPPORTED
        assert "winword.exe" in cmd.lower()
        assert len(evidence_list) == 1
        assert evidence_list[0].metadata["progid"] == "winword.exe"

        # 6. Test NoOpenWith explicit block
        status, cmd, evidence_list = _check_registry_file_capability("notsupported.exe", "C:\\Office\\notsupported.exe")
        assert status == CapabilityResult.UNSUPPORTED
        assert cmd is None
        assert len(evidence_list) == 0
