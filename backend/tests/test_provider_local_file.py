import os
import pytest
import psutil
import uuid
from collections import namedtuple
from app.domain.resource import Resource
from app.domain.state import DesiredState, CurrentState
from app.providers.local_file import LocalFileProvider

MockProcInfo = namedtuple('MockProcInfo', ['info'])

@pytest.fixture
def provider():
    return LocalFileProvider()

@pytest.fixture
def valid_uuid():
    return str(uuid.uuid4())

def test_normalize_path(provider):
    if os.name == 'nt':
        assert provider._normalize_path("C:\\TEMP\\TEST.txt") == provider._normalize_path("c:\\temp\\test.txt")
        assert provider._normalize_path("C:\\TEMP/TEST.txt") == provider._normalize_path("c:\\temp\\test.txt")
    else:
        assert provider._normalize_path("/tmp/test.txt") == "/tmp/test.txt"

@pytest.mark.asyncio
async def test_detect_absent_file(provider, valid_uuid):
    resource = Resource(
        id=valid_uuid,
        name="Test",
        resource_type="file",
        provider_type="local_file",
        desired_state=DesiredState.READY,
        config={"path": "does_not_exist_xyz123.txt"}
    )
    
    state = await provider.detect(resource)
    assert state == CurrentState.ABSENT.value

@pytest.mark.asyncio
async def test_detect_strong_cmdline_match(provider, monkeypatch, tmp_path, valid_uuid):
    test_file = tmp_path / "IEEE_Paper.docx"
    test_file.write_text("dummy")
    target_path = str(test_file)
    
    resource = Resource(
        id=valid_uuid,
        name="Test",
        resource_type="file",
        provider_type="local_file",
        desired_state=DesiredState.READY,
        config={"path": target_path}
    )
    
    def mock_process_iter(attrs):
        return [
            MockProcInfo(info={
                'name': 'winword.exe',
                'cmdline': ['winword.exe', '/n', f'"{target_path}"']
            })
        ]
        
    monkeypatch.setattr(psutil, "process_iter", mock_process_iter)
    
    state = await provider.detect(resource)
    assert state == CurrentState.READY.value

@pytest.mark.asyncio
async def test_detect_strong_cmdline_mismatch(provider, monkeypatch, tmp_path, valid_uuid):
    test_file_target = tmp_path / "IEEE_Paper.docx"
    test_file_target.write_text("dummy")
    
    test_file_other = tmp_path / "Other_Paper.docx"
    test_file_other.write_text("dummy")
    
    resource = Resource(
        id=valid_uuid,
        name="Test",
        resource_type="file",
        provider_type="local_file",
        desired_state=DesiredState.READY,
        config={"path": str(test_file_target)}
    )
    
    def mock_process_iter(attrs):
        return [
            MockProcInfo(info={
                'name': 'winword.exe',
                'cmdline': ['winword.exe', str(test_file_other)]
            })
        ]
        
    monkeypatch.setattr(psutil, "process_iter", mock_process_iter)
    monkeypatch.setattr("app.providers.local_file._get_window_titles", lambda: [], raising=False)
    
    state = await provider.detect(resource)
    assert state == CurrentState.STOPPED.value

@pytest.mark.asyncio
async def test_detect_weak_window_title_match(provider, monkeypatch, tmp_path, valid_uuid):
    test_file = tmp_path / "IEEE_Paper.docx"
    test_file.write_text("dummy")
    target_path = str(test_file)
    
    resource = Resource(
        id=valid_uuid,
        name="Test",
        resource_type="file",
        provider_type="local_file",
        desired_state=DesiredState.READY,
        config={"path": target_path}
    )
    
    def mock_process_iter(attrs):
        # Empty cmdline list so strong verification fails
        return []
        
    def mock_get_window_titles():
        return ["IEEE_Paper.docx - Microsoft Word"]
        
        monkeypatch.setattr(psutil, "process_iter", mock_process_iter)
    monkeypatch.setattr("app.providers.browser._get_window_titles", mock_get_window_titles, raising=False)
    
    state = await provider.detect(resource)
    assert state == CurrentState.READY.value
