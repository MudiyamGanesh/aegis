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
    assert state == CurrentState.STOPPED.value
    
    # Stale file should be cleaned up
    assert not tracking_file.exists()

@pytest.mark.asyncio
async def test_process_exits_immediately(provider, resource):
    # Use a command that exits right away
    resource.config["args"] = ["-c", "pass"]
    
    await provider.execute(resource)
    
    # Wait for it to exit
    import asyncio
    for _ in range(20):
        await asyncio.sleep(0.5)
        state = await provider.detect(resource)
        if state == CurrentState.STOPPED.value:
            break
            
    assert state == CurrentState.STOPPED.value
