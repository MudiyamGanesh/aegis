import pytest
import os
import sys
import json
import psutil
from uuid import uuid4
from pathlib import Path
from typing import Dict, Any

from app.domain.resource import Resource, RetryPolicy
from app.domain.state import DesiredState, CurrentState
from app.providers.generic_application import GenericApplicationProvider


@pytest.fixture
def provider():
    return GenericApplicationProvider()

@pytest.fixture(autouse=True)
def mock_process_iter(monkeypatch):
    # By default, don't let the fallback find the pytest process (sys.executable)
    # Tests that want to test the fallback can override this monkeypatch
    monkeypatch.setattr(psutil, "process_iter", lambda attrs=None: [])


@pytest.fixture
def valid_config() -> Dict[str, Any]:
    return {
        "executable": sys.executable,
        "args": ["-c", "import time; time.sleep(10)"]
    }


@pytest.fixture
def resource(valid_config) -> Resource:
    return Resource(
        id=uuid4(),
        name="test_app",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        required=True,
        config=valid_config,
        retry_policy=RetryPolicy(max_attempts=1, timeout_seconds=5)
    )

@pytest.fixture
def cleanup(resource, provider):
    yield
    # Force cleanup after test
    import asyncio
    asyncio.run(provider.stop(resource))

@pytest.mark.asyncio
async def test_validate_success(provider, resource):
    await provider.validate(resource)

@pytest.mark.asyncio
async def test_validate_missing_executable(provider, resource):
    del resource.config["executable"]
    with pytest.raises(ValueError, match="requires 'executable'"):
        await provider.validate(resource)

@pytest.mark.asyncio
async def test_validate_invalid_executable_type(provider, resource):
    resource.config["executable"] = 123
    with pytest.raises(ValueError, match="'executable' must be a non-empty string"):
        await provider.validate(resource)

@pytest.mark.asyncio
async def test_detect_absent_initially(provider, resource):
    state = await provider.detect(resource)
    assert state == CurrentState.STOPPED.value

@pytest.mark.asyncio
async def test_execute_and_detect_running(provider, resource, cleanup):
    # Execute should launch the process
    await provider.execute(resource)
    
    # State should now be running
    state = await provider.detect(resource)
    assert state == CurrentState.RUNNING.value
    
    # Verify should succeed
    assert await provider.verify(resource) is True

@pytest.mark.asyncio
async def test_reconcile_decisions(provider, resource):
    resource.desired_state = DesiredState.RUNNING
    
    # STOPPED -> RUNNING requires action
    assert await provider.reconcile(resource, CurrentState.STOPPED.value) is True
    
    # RUNNING -> RUNNING requires no action
    assert await provider.reconcile(resource, CurrentState.RUNNING.value) is False
    
    resource.desired_state = DesiredState.STOPPED
    
    # RUNNING -> STOPPED requires action
    assert await provider.reconcile(resource, CurrentState.RUNNING.value) is True
    
    # STOPPED -> STOPPED requires no action
    assert await provider.reconcile(resource, CurrentState.STOPPED.value) is False

@pytest.mark.asyncio
async def test_stop_terminates_process(provider, resource):
    await provider.execute(resource)
    
    # Confirm it's running
    assert await provider.detect(resource) == CurrentState.RUNNING.value
    
    # Stop it
    await provider.stop(resource)
    
    # Confirm it's stopped
    assert await provider.detect(resource) == CurrentState.STOPPED.value

@pytest.mark.asyncio
async def test_detect_handles_stale_pid_file(provider, resource):
    # Manually create a tracking file with a bad PID (extremely unlikely to be python and match creation time)
    tracking_file = provider._get_tracking_file(str(resource.id))
    with open(tracking_file, "w") as f:
        json.dump({"pid": 999999, "create_time": 0.0, "executable": "fake.exe"}, f)
        
    state = await provider.detect(resource)
    # The tracking file exists, but we can't verify it via PID, Window, or Cmdline.
    # So it honestly falls back to READY to prevent infinite loops.
    assert state == CurrentState.READY.value

@pytest.mark.asyncio
async def test_process_exits_immediately(provider, resource, monkeypatch):
    # Use a command that exits right away
    resource.config["args"] = ["-c", "pass"]
    
    # Mock process_iter so the fallback doesn't incorrectly find the pytest runner itself (which is sys.executable)
    monkeypatch.setattr(psutil, "process_iter", lambda attrs=None: [])
    
    await provider.execute(resource)
    
    # Wait for it to exit
    import asyncio
    for _ in range(20):
        await asyncio.sleep(0.5)
        state = await provider.detect(resource)
        if state in (CurrentState.STOPPED.value, CurrentState.READY.value):
            break
            
    # Since tracking file exists but it exited, it reports READY (unverified dispatch)
    assert state == CurrentState.READY.value

@pytest.mark.asyncio
async def test_detect_fallback_to_psutil(provider, resource, monkeypatch):
    # Ensure tracking file is absent
    tracking_file = provider._get_tracking_file(str(resource.id))
    if tracking_file.exists():
        tracking_file.unlink()
        
    class MockProcess:
        def __init__(self, exe_path):
            self.info = {'exe': exe_path}
            self.pid = 12345
        def create_time(self):
            return 1000.0
        def is_running(self):
            return True
        def status(self):
            return psutil.STATUS_RUNNING
            
    def mock_process_iter(attrs=None):
        return [MockProcess(sys.executable)]
        
    monkeypatch.setattr(psutil, "process_iter", mock_process_iter)

    # It should detect it based on sys.executable matching, but since there's no project_path or window match,
    # and tracking file is absent, it returns STOPPED. 
    # Wait, if tracking file is absent, and project_path is just '-c', it can't verify it.
    # Let's mock a scenario where it fully verifies it.
    resource.config["args"] = []
    
    # It should detect it based on sys.executable matching
    state = await provider.detect(resource)
    assert state == CurrentState.RUNNING.value
    
    # And it should have created a new tracking file
    assert tracking_file.exists()
    with open(tracking_file, "r") as f:
        data = json.load(f)
        assert data["pid"] == 12345
        assert data["executable"] == sys.executable
