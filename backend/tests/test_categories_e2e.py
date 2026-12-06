import os
import sys
import uuid
from unittest.mock import patch, MagicMock
import pytest

from app.domain.resource import Resource
from app.domain.state import DesiredState, CurrentState
from app.domain.workspace import Workspace
from app.domain.dependency import Dependency
from app.providers.generic_application import GenericApplicationProvider
from app.providers.packaged_application import PackagedApplicationProvider
from app.providers.browser import BrowserProvider
from app.providers.command import CommandProvider
from app.providers.local_file import LocalFileProvider
from app.execution.orchestrator import (
    ExecutionOrchestrator,
    ResourceExecutionStatus,
    WorkspaceExecutionStatus,
)
from app.execution.planner import ExecutionPlanner
from app.providers.registry import ProviderRegistry
from app.providers.resolver import ProviderResolver
from app.state.detector import ResourceDetector
from app.state.verifier import ResourceVerifier


@pytest.mark.asyncio
async def test_category_1_generic_application_notepad(tmp_path):
    """Category: Generic Application (Process: notepad.exe / system executable)"""
    exe_path = r"C:\Windows\System32\notepad.exe" if os.name == "nt" else sys.executable
    provider = GenericApplicationProvider()
    res = Resource(
        id=uuid.uuid4(),
        name="Notepad (Generic App)",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": exe_path},
    )

    await provider.validate(res)

    mock_proc = MagicMock()
    mock_proc.pid = 4242
    mock_proc.create_time.return_value = 1000.0
    mock_proc.is_running.return_value = True

    with patch.object(provider, "_get_tracking_file", return_value=tmp_path / "notepad.json"), \
         patch("app.providers.generic_application.subprocess.Popen", return_value=mock_proc), \
         patch("app.providers.generic_application.psutil.Process", return_value=mock_proc):
        assert await provider.detect(res) == CurrentState.STOPPED.value
        await provider.execute(res)
        assert await provider.detect(res) == CurrentState.RUNNING.value


@pytest.mark.asyncio
async def test_category_2_packaged_application_windows_terminal():
    """Category: Packaged Application (Process: WindowsTerminal.exe)"""
    provider = PackagedApplicationProvider()
    res = Resource(
        id=uuid.uuid4(),
        name="Terminal",
        resource_type="application",
        provider_type="packaged_application",
        desired_state=DesiredState.RUNNING,
        config={
            "executable": r"shell:AppsFolder\Microsoft.WindowsTerminal_8wekyb3d8bbwe!App",
            "display_name": "Terminal",
        },
    )

    await provider.validate(res)

    fake_proc = MagicMock(stdout="WindowsTerminal.exe          12345 Console                    1     45,000 K\n")
    with patch("app.providers.packaged_application.subprocess.run", return_value=fake_proc):
        assert await provider.detect(res) == CurrentState.RUNNING.value


@pytest.mark.asyncio
async def test_category_3_browser_website_url(monkeypatch):
    """Category: Browser / Website (Process: msedge.exe / chrome.exe -> https://example.com)"""
    provider = BrowserProvider()
    res = Resource(
        id=uuid.uuid4(),
        name="Example Website",
        resource_type="browser",
        provider_type="browser",
        desired_state=DesiredState.RUNNING,
        config={"url": "https://example.com/docs/intro", "browser": "default"},
    )

    await provider.validate(res)

    monkeypatch.setattr(
        "app.providers.browser._get_window_titles",
        lambda: ["Introduction - Example Domain - Google Chrome"],
    )
    assert await provider.detect(res) == CurrentState.RUNNING.value


@pytest.mark.asyncio
async def test_category_4_command_execution():
    """Category: Command (Process: cmd.exe / echo)"""
    provider = CommandProvider()
    res = Resource(
        id=uuid.uuid4(),
        name="Echo Check Command",
        resource_type="command",
        provider_type="command",
        desired_state=DesiredState.READY,
        config={"command": "echo aegis_ok"},
    )

    await provider.validate(res)
    with patch("app.providers.command.subprocess.Popen") as mock_popen:
        await provider.execute(res)
        mock_popen.assert_called_once()
    assert await provider.detect(res) == CurrentState.READY.value


@pytest.mark.asyncio
async def test_category_5_local_file_and_folder(tmp_path):
    """Category: Local File / Folder (Process: explorer.exe / default handler)"""
    sample_file = tmp_path / "sample_notes.txt"
    sample_file.write_text("Aegis category test", encoding="utf-8")

    provider = LocalFileProvider()
    res = Resource(
        id=uuid.uuid4(),
        name="Sample Notes File",
        resource_type="file",
        provider_type="local_file",
        desired_state=DesiredState.READY,
        config={"path": str(sample_file)},
    )

    await provider.validate(res)
    with patch("os.startfile", create=True), \
         patch("app.providers.local_file.subprocess.Popen"):
        await provider.execute(res)
    assert await provider.detect(res) == CurrentState.READY.value
    assert await provider.reconcile(res, CurrentState.READY.value) is False


@pytest.mark.asyncio
async def test_category_6_sequence_continues_when_one_process_fails(tmp_path):
    """Category: Sequence & Failure Isolation (missing_app.exe fails, notepad.exe still launches)"""
    registry = ProviderRegistry()
    registry.register("command", CommandProvider)
    resolver = ProviderResolver(registry)
    detector = ResourceDetector(resolver)
    verifier = ResourceVerifier(detector)
    orchestrator = ExecutionOrchestrator(ExecutionPlanner(), resolver, detector, verifier)

    failing_cmd = Resource(
        id=uuid.uuid4(),
        name="Missing App / Bad Command",
        resource_type="command",
        provider_type="command",
        desired_state=DesiredState.READY,
        required=True,
        config={"command": "nonexistent_app_12345.exe"},
    )
    independent_cmd = Resource(
        id=uuid.uuid4(),
        name="Healthy Independent Command",
        resource_type="command",
        provider_type="command",
        desired_state=DesiredState.READY,
        required=True,
        config={"command": "echo healthy_process"},
    )
    dependent_cmd = Resource(
        id=uuid.uuid4(),
        name="Dependent Command (depends on Failing)",
        resource_type="command",
        provider_type="command",
        desired_state=DesiredState.READY,
        required=False,
        config={"command": "echo should_skip"},
    )

    ws = Workspace(
        id=uuid.uuid4(),
        name="Failure Isolation Verification",
        resources=[failing_cmd, independent_cmd, dependent_cmd],
        dependencies=[Dependency(prerequisite_id=failing_cmd.id, dependent_id=dependent_cmd.id)],
    )

    with patch("app.providers.command.subprocess.Popen") as mock_popen:
        def side_effect(args, **kwargs):
            if "nonexistent_app_12345.exe" in " ".join(args):
                raise FileNotFoundError("Executable not found")
            return MagicMock()

        mock_popen.side_effect = side_effect
        result = await orchestrator.orchestrate(ws)

    assert result.status == WorkspaceExecutionStatus.FAILED
    assert result.resource_results[failing_cmd.id].status == ResourceExecutionStatus.FAILED
    assert result.resource_results[independent_cmd.id].status == ResourceExecutionStatus.SUCCESS
    assert result.resource_results[dependent_cmd.id].status == ResourceExecutionStatus.SKIPPED
