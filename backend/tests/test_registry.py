import pytest
import json
from unittest.mock import patch

from app.discovery.application import AppRecord
from app.storage.registry import ApplicationRegistry

@patch("app.storage.registry.get_aegis_data_dir")
@patch("app.storage.registry.validate_application_path")
def test_registry_registration(mock_validate, mock_data_dir, tmp_path):
    mock_data_dir.return_value = tmp_path
    mock_validate.return_value = True
    
    registry = ApplicationRegistry()
    
    # Test register
    record = AppRecord(id="myapp", display_name="My App", executable_path="C:\\myapp.exe", source="manual")
    registry.register(record)
    
    apps = registry.get_all()
    assert len(apps) == 1
    assert apps[0].id == "myapp"
    
    # Check persistence
    registry_file = tmp_path / "registry.json"
    assert registry_file.exists()
    
    with open(registry_file, "r") as f:
        data = json.load(f)
        assert "myapp" in data

@patch("app.storage.registry.get_aegis_data_dir")
@patch("app.storage.registry.validate_application_path")
def test_registry_validation(mock_validate, mock_data_dir, tmp_path):
    mock_data_dir.return_value = tmp_path
    
    # First it's valid
    mock_validate.return_value = True
    registry = ApplicationRegistry()
    record = AppRecord(id="myapp", display_name="My App", executable_path="C:\\myapp.exe", source="manual")
    registry.register(record)
    
    # Now pretend the executable was deleted
    mock_validate.return_value = False
    
    app = registry.get("myapp")
    assert app is not None
    assert app.is_valid is False  # Stale configuration detected
