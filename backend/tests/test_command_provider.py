import pytest
from unittest.mock import patch, MagicMock

from app.providers.command import CommandProvider
from app.domain.resource import Resource
from app.domain.state import DesiredState, CurrentState
import uuid

@pytest.mark.asyncio
async def test_command_provider_validation():
    provider = CommandProvider()
    
    # Valid
    res_valid = Resource(id=uuid.uuid4(), name="cmd1", resource_type="command", provider_type="command", desired_state=DesiredState.READY, config={"command": "npm install"})
    await provider.validate(res_valid)
    
    # Invalid (missing command)
    res_invalid1 = Resource(id=uuid.uuid4(), name="cmd2", resource_type="command", provider_type="command", desired_state=DesiredState.READY, config={})
    with pytest.raises(ValueError, match="requires 'command'"):
        await provider.validate(res_invalid1)
        
    # Invalid (bad cwd)
    res_invalid2 = Resource(id=uuid.uuid4(), name="cmd3", resource_type="command", provider_type="command", desired_state=DesiredState.READY, config={"command": "echo", "cwd": ""})
    with pytest.raises(ValueError, match="valid directory"):
        await provider.validate(res_invalid2)

@pytest.mark.asyncio
@patch("app.providers.command.subprocess.Popen")
async def test_command_provider_execution(mock_popen):
    provider = CommandProvider()
    res = Resource(id=uuid.uuid4(), name="cmd", resource_type="command", provider_type="command", desired_state=DesiredState.READY, config={"command": "echo hello", "cwd": "/tmp"})
    
    await provider.execute(res)
    
    mock_popen.assert_called_once()
    args, kwargs = mock_popen.call_args
    assert args[0] == ["echo", "hello"]
    assert kwargs.get("cwd") == "/tmp"
    assert "shell" not in kwargs or not kwargs["shell"]

@pytest.mark.asyncio
async def test_command_provider_reconcile():
    provider = CommandProvider()
    res = Resource(id=uuid.uuid4(), name="cmd", resource_type="command", provider_type="command", desired_state=DesiredState.READY)
    
    # If it hasn't run, it should report absent, and reconcile should return True
    needs_action = await provider.reconcile(res, CurrentState.ABSENT.value)
    assert needs_action is True
    
    needs_action2 = await provider.reconcile(res, CurrentState.READY.value)
    assert needs_action2 is False
