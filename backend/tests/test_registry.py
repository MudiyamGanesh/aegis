import pytest
import json
from unittest.mock import patch

from app.discovery.application import AppRecord
from app.domain.application import ApplicationIdentity, ApplicationClassification, ApplicationArchitecture, DiscoveryEvidence
from app.storage.registry import ApplicationRegistry

def make_test_record():
    return AppRecord(
        identity=ApplicationIdentity(
            id="myapp",
            display_name="My App",
            executable_path="C:\\myapp.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        evidence=[DiscoveryEvidence(source="manual", type="manual", value="C:\\myapp.exe", reliability=1.0)]
    )

@patch("app.storage.registry.get_aegis_data_dir")
@patch("app.storage.registry.validate_application_path")
def test_registry_registration(mock_validate, mock_data_dir, tmp_path):
    mock_data_dir.return_value = tmp_path
    mock_validate.return_value = True
    
    registry = ApplicationRegistry()
    
    # Test register
    record = make_test_record()
    registry.register(record)
    
    apps = registry.get_all()
    assert len(apps) == 1
    assert apps[0].identity.id == "myapp"
    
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
    record = make_test_record()
    registry.register(record)
    
    # Now pretend the executable was deleted
    mock_validate.return_value = False
    
    app = registry.get("myapp")
    assert app is None
    
    # And it should not be in get_all
    assert len(registry.get_all()) == 0
