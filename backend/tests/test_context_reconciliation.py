import pytest
from uuid import uuid4
from unittest.mock import MagicMock, AsyncMock

from app.domain.resource import Resource, RetryPolicy
from app.domain.state import CurrentState, DesiredState
from app.domain.context import Context, ContextType
from app.domain.runtime_state import ContextRuntimeState, ContextRuntimeStatus
from app.state.reconciler import StateReconciler, ReconciliationAction, ReconciliationDecision
from app.providers.generic_application import GenericApplicationProvider
from app.state.runtime_identity import RuntimeIdentityDetector


# ---------------------------------------------------------------------------
# 1. Application Only + Running
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_reconcile_application_only_running():
    """
    Application-only resource (no Context configured):
    If the application is running, reconciliation returns NO_ACTION_REQUIRED.
    A running application must not be launched again.
    """
    res = Resource(
        id=uuid4(),
        name="Calculator",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Windows\System32\calc.exe"},
        context=None
    )

    decision = StateReconciler.decide(
        current=CurrentState.RUNNING,
        desired=DesiredState.RUNNING,
        context_state=None,
        resource=res
    )

    assert decision.action == ReconciliationAction.NO_ACTION_REQUIRED
    assert decision.needs_action is False
    assert decision.is_satisfied is True

    # Provider-level reconciliation check
    provider = GenericApplicationProvider()
    needs_action = await provider.reconcile(res, CurrentState.RUNNING.value)
    assert needs_action is False


# ---------------------------------------------------------------------------
# 2. Application Only + Not Running
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_reconcile_application_only_not_running():
    """
    Application-only resource:
    If the application is not running, reconciliation returns ACTION_REQUIRED.
    """
    res = Resource(
        id=uuid4(),
        name="Calculator",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Windows\System32\calc.exe"},
        context=None
    )

    decision = StateReconciler.decide(
        current=CurrentState.STOPPED,
        desired=DesiredState.RUNNING,
        context_state=None,
        resource=res
    )

    assert decision.action == ReconciliationAction.ACTION_REQUIRED
    assert decision.needs_action is True
    assert decision.is_satisfied is False

    provider = GenericApplicationProvider()
    needs_action = await provider.reconcile(res, CurrentState.STOPPED.value)
    assert needs_action is True


# ---------------------------------------------------------------------------
# 3. Context + APP_NOT_RUNNING
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_reconcile_context_app_not_running():
    """
    Application + Context resource:
    APP_NOT_RUNNING produces ACTION_REQUIRED to open the configured application/context.
    """
    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res = Resource(
        id=uuid4(),
        name="Aegis Workspace",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx
    )

    ctx_state = ContextRuntimeState.app_not_running(
        configured_identity=ctx.canonical_id
    )

    decision = StateReconciler.decide(
        current=CurrentState.STOPPED,
        desired=DesiredState.RUNNING,
        context_state=ctx_state,
        resource=res
    )

    assert decision.action == ReconciliationAction.ACTION_REQUIRED
    assert decision.needs_action is True
    assert decision.context_state.status == ContextRuntimeStatus.APP_NOT_RUNNING

    provider = GenericApplicationProvider()
    needs_action = await provider.reconcile(res, CurrentState.STOPPED.value)
    assert needs_action is True


# ---------------------------------------------------------------------------
# 4. Context + CONTEXT_MATCH
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_reconcile_context_match():
    """
    Application + Context resource:
    CONTEXT_MATCH produces NO_ACTION_REQUIRED (already satisfied).
    """
    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res = Resource(
        id=uuid4(),
        name="Aegis Workspace",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx
    )

    ctx_state = ContextRuntimeState.context_match(
        configured_identity=ctx.canonical_id,
        observed_cmdline=[r"C:\Apps\Code.exe", r"C:\Projects\Aegis"]
    )

    decision = StateReconciler.decide(
        current=CurrentState.RUNNING,
        desired=DesiredState.RUNNING,
        context_state=ctx_state,
        resource=res
    )

    assert decision.action == ReconciliationAction.NO_ACTION_REQUIRED
    assert decision.needs_action is False
    assert decision.is_satisfied is True
    assert decision.context_state.status == ContextRuntimeStatus.CONTEXT_MATCH

    provider = GenericApplicationProvider()
    needs_action = await provider.reconcile(res, CurrentState.RUNNING.value)
    assert needs_action is False


# ---------------------------------------------------------------------------
# 5. Context + DIFFERENT_CONTEXT
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_reconcile_context_different_context():
    """
    Application + Context resource:
    DIFFERENT_CONTEXT produces ACTION_REQUIRED to open the configured Context.
    Must not terminate or close another Context automatically.
    """
    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res = Resource(
        id=uuid4(),
        name="Aegis Workspace",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx
    )

    ctx_state = ContextRuntimeState.different_context(
        configured_identity=ctx.canonical_id,
        observed_identity=r"folder:c:\projects\other_project"
    )

    decision = StateReconciler.decide(
        current=CurrentState.STOPPED,
        desired=DesiredState.RUNNING,
        context_state=ctx_state,
        resource=res
    )

    assert decision.action == ReconciliationAction.ACTION_REQUIRED
    assert decision.needs_action is True
    assert decision.context_state.status == ContextRuntimeStatus.DIFFERENT_CONTEXT

    provider = GenericApplicationProvider()
    needs_action = await provider.reconcile(res, CurrentState.STOPPED.value)
    assert needs_action is True


# ---------------------------------------------------------------------------
# 6. Context + CONTEXT_UNKNOWN
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_reconcile_context_unknown():
    """
    Application + Context resource:
    CONTEXT_UNKNOWN produces ACTION_REQUIRED.
    Explicit safe decision; never treat as MATCH or satisfied.
    """
    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res = Resource(
        id=uuid4(),
        name="Aegis Workspace",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx
    )

    ctx_state = ContextRuntimeState.context_unknown(
        configured_identity=ctx.canonical_id,
        details={"reason": "Generic window title"}
    )

    decision = StateReconciler.decide(
        current=CurrentState.READY,
        desired=DesiredState.RUNNING,
        context_state=ctx_state,
        resource=res
    )

    assert decision.action == ReconciliationAction.ACTION_REQUIRED
    assert decision.needs_action is True
    assert decision.can_execute is False
    assert decision.is_executable is False
    assert decision.context_state.status == ContextRuntimeStatus.CONTEXT_UNKNOWN

    # For context-aware resources, READY must NOT satisfy RUNNING
    provider = GenericApplicationProvider()
    needs_action = await provider.reconcile(res, CurrentState.READY.value)
    assert needs_action is True


# ---------------------------------------------------------------------------
# 7. Same Application with Two Different Context Resources
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_reconcile_same_application_two_different_contexts():
    """
    Same application configured for two distinct Context resources:
    - Resource 1: Code + Project A
    - Resource 2: Code + Project B
    When Project A is active:
    - Resource 1 evaluates to CONTEXT_MATCH -> NO_ACTION_REQUIRED.
    - Resource 2 evaluates to DIFFERENT_CONTEXT -> ACTION_REQUIRED.
    Demonstrates that A and B are distinct and never collapse.
    """
    ctx_a = Context.from_path(r"C:\Projects\ProjectA", is_folder=True)
    ctx_b = Context.from_path(r"C:\Projects\ProjectB", is_folder=True)

    res_a = Resource(
        id=uuid4(),
        name="Project A",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx_a
    )

    res_b = Resource(
        id=uuid4(),
        name="Project B",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx_b
    )

    # Machine environment has Project A running
    detector = RuntimeIdentityDetector(
        process_provider=lambda: [{
            "pid": 501,
            "name": "Code.exe",
            "exe": r"C:\Apps\Code.exe",
            "cmdline": [r"C:\Apps\Code.exe", r"C:\Projects\ProjectA"]
        }],
        window_provider=lambda: []
    )

    app_profile = MagicMock()
    app_profile.identity.executable_path = r"C:\Apps\Code.exe"
    app_profile.identity.display_name = "Visual Studio Code"
    app_profile.identity.id = "vscode"
    app_profile.architecture = None

    state_a = detector.evaluate_runtime_state(app_profile, res_a.context)
    state_b = detector.evaluate_runtime_state(app_profile, res_b.context)

    # Resource A is matched
    assert state_a.status == ContextRuntimeStatus.CONTEXT_MATCH
    dec_a = StateReconciler.decide(CurrentState.RUNNING, DesiredState.RUNNING, context_state=state_a, resource=res_a)
    assert dec_a.action == ReconciliationAction.NO_ACTION_REQUIRED
    assert dec_a.needs_action is False

    # Resource B sees different context
    assert state_b.status == ContextRuntimeStatus.DIFFERENT_CONTEXT
    dec_b = StateReconciler.decide(CurrentState.STOPPED, DesiredState.RUNNING, context_state=state_b, resource=res_b)
    assert dec_b.action == ReconciliationAction.ACTION_REQUIRED
    assert dec_b.needs_action is True


# ---------------------------------------------------------------------------
# 8. Repeated Evaluation of an Already Satisfied Context
# ---------------------------------------------------------------------------
def test_reconcile_repeated_evaluation_satisfied_context():
    """
    Repeated evaluation of an already satisfied Context returns deterministic
    NO_ACTION_REQUIRED without drift or state corruption.
    """
    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res = Resource(
        id=uuid4(),
        name="Aegis Workspace",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx
    )

    ctx_state = ContextRuntimeState.context_match(
        configured_identity=ctx.canonical_id
    )

    for i in range(10):
        decision = StateReconciler.decide(
            current=CurrentState.RUNNING,
            desired=DesiredState.RUNNING,
            context_state=ctx_state,
            resource=res
        )
        assert decision.action == ReconciliationAction.NO_ACTION_REQUIRED
        assert decision.needs_action is False
        assert decision.is_satisfied is True


# ---------------------------------------------------------------------------
# 9. Context Launch Arguments Generation (Provider Execute Path)
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_provider_execute_context_aware_arguments(monkeypatch, tmp_path):
    """
    Verify that GenericApplicationProvider.execute passes the configured Context
    through to the subprocess command line.
    """
    provider = GenericApplicationProvider()

    launched_command = []

    def mock_popen(cmd, creationflags=0):
        nonlocal launched_command
        launched_command = cmd
        mock_proc = MagicMock()
        mock_proc.pid = 9988
        return mock_proc

    mock_psutil_proc = MagicMock()
    mock_psutil_proc.create_time.return_value = 12345.67

    monkeypatch.setattr("subprocess.Popen", mock_popen)
    monkeypatch.setattr("psutil.Process", lambda pid: mock_psutil_proc)
    monkeypatch.setattr(provider, "_get_tracking_file", lambda rid: tmp_path / f"{rid}.json")

    # 1. File/Folder Context
    res_folder = Resource(
        id=uuid4(),
        name="Editor",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    )
    await provider.execute(res_folder)
    assert launched_command == [r"C:\Apps\Code.exe", r"C:\Projects\Aegis"]

    # 2. Browser + Profile + Website Context
    res_browser = Resource(
        id=uuid4(),
        name="Browser",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\chrome.exe"},
        context=Context.from_website("https://github.com", browser="chrome", profile="Work")
    )
    await provider.execute(res_browser)
    assert launched_command == [r"C:\Apps\chrome.exe", "--profile-directory=Work", "https://github.com"]

    # 3. Virtual Machine Context
    res_vm = Resource(
        id=uuid4(),
        name="VM",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\VirtualBox\VBoxManage.exe"},
        context=Context.from_vm("Ubuntu-Dev")
    )
    await provider.execute(res_vm)
    assert launched_command == [r"C:\VirtualBox\VBoxManage.exe", "startvm", "Ubuntu-Dev"]

    # 4. Context overrides stale/default config["args"]
    res_stale_args = Resource(
        id=uuid4(),
        name="EditorWithStaleArgs",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe", "args": ["--some-stale-default"]},
        context=Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    )
    await provider.execute(res_stale_args)
    assert launched_command == [r"C:\Apps\Code.exe", r"C:\Projects\Aegis"]

    # 5. Explicit command_line takes top precedence
    res_explicit_cmd = Resource(
        id=uuid4(),
        name="CustomCmd",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe", "command_line": [r"C:\Apps\Code.exe", "--diff", "a.txt", "b.txt"]},
        context=Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    )
    await provider.execute(res_explicit_cmd)
    assert launched_command == [r"C:\Apps\Code.exe", "--diff", "a.txt", "b.txt"]

    # 6. Application-only resource preserves config["args"]
    res_app_only = Resource(
        id=uuid4(),
        name="Calc",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Windows\System32\calc.exe", "args": ["/programmer"]},
        context=None
    )
    await provider.execute(res_app_only)
    assert launched_command == [r"C:\Windows\System32\calc.exe", "/programmer"]


# ---------------------------------------------------------------------------
# 10. End-to-End Orchestrator Lifecycle (Validate -> Detect -> Reconcile -> Execute -> Verify)
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_10_orchestrator_lifecycle_context_aware():
    """
    Test that ExecutionOrchestrator correctly uses Context-aware reconciliation:
    - Case A: Context already matched -> skips execution (already satisfied).
    - Case B: Context different -> executes provider action to open configured context.
    """
    from app.domain.workspace import Workspace
    from app.execution.orchestrator import ExecutionOrchestrator, ResourceExecutionStatus
    from app.execution.planner import ExecutionPlanner
    from app.providers.resolver import ProviderResolver
    from app.state.detector import ResourceDetector
    from app.state.verifier import ResourceVerifier

    # Case A: Context already matches
    ctx_a = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res_a = Resource(
        id=uuid4(),
        name="App with Match",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx_a
    )

    mock_provider = AsyncMock()
    mock_provider.validate = AsyncMock()
    mock_provider.execute = AsyncMock()

    mock_resolver = MagicMock()
    mock_resolver.resolve.return_value = lambda: mock_provider

    mock_detector = AsyncMock()
    mock_detector.detect_state.return_value = CurrentState.RUNNING
    mock_detector.detect_context_state.return_value = ContextRuntimeState.context_match(
        configured_identity=ctx_a.canonical_id
    )

    mock_verifier = AsyncMock()
    mock_ver_res = MagicMock()
    mock_ver_res.is_verified = True
    mock_verifier.verify.return_value = mock_ver_res

    events = []
    async def capture_event(ev):
        events.append(ev)

    orchestrator = ExecutionOrchestrator(
        planner=ExecutionPlanner(),
        resolver=mock_resolver,
        detector=mock_detector,
        verifier=mock_verifier,
        event_callback=capture_event
    )

    ws_a = Workspace(id=uuid4(), name="WS_A", resources=[res_a])
    result_a = await orchestrator.orchestrate(ws_a)

    assert result_a.resource_results[res_a.id].status == ResourceExecutionStatus.SUCCESS
    # Provider execute should NOT be called because context was already matched!
    mock_provider.execute.assert_not_called()
    event_types = [e["type"] for e in events]
    assert "RESOURCE_SKIPPED_EXECUTION" in event_types

    # Case B: Context different -> execution is required
    mock_provider.reset_mock()
    events.clear()

    mock_detector.detect_state.return_value = CurrentState.STOPPED
    mock_detector.detect_context_state.return_value = ContextRuntimeState.different_context(
        configured_identity=ctx_a.canonical_id,
        observed_identity=r"folder:c:\projects\other"
    )

    result_b = await orchestrator.orchestrate(ws_a)
    assert result_b.resource_results[res_a.id].status == ResourceExecutionStatus.SUCCESS
    # Provider execute MUST be called to launch the configured context!
    mock_provider.execute.assert_called_once()
    event_types_b = [e["type"] for e in events]
    assert "RESOURCE_EXECUTING" in event_types_b


# ---------------------------------------------------------------------------
# 11. CONTEXT_UNKNOWN Does Not Execute Provider in Orchestrator
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_11_orchestrator_context_unknown_does_not_execute_provider():
    """
    Verify that when Context runtime state is CONTEXT_UNKNOWN:
    1. Reconciliation decision has can_execute=False.
    2. ExecutionOrchestrator does NOT call provider.execute().
    3. Emits RESOURCE_EXECUTION_BLOCKED and fails safely.
    """
    from app.domain.workspace import Workspace
    from app.execution.orchestrator import ExecutionOrchestrator, ResourceExecutionStatus
    from app.execution.planner import ExecutionPlanner

    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res = Resource(
        id=uuid4(),
        name="Ambiguous App",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx
    )

    mock_provider = AsyncMock()
    mock_provider.validate = AsyncMock()
    mock_provider.execute = AsyncMock()

    mock_resolver = MagicMock()
    mock_resolver.resolve.return_value = lambda: mock_provider

    mock_detector = AsyncMock()
    mock_detector.detect_state.return_value = CurrentState.READY
    mock_detector.detect_context_state.return_value = ContextRuntimeState.context_unknown(
        configured_identity=ctx.canonical_id,
        details={"reason": "Generic window title"}
    )

    mock_verifier = AsyncMock()
    mock_ver_res = MagicMock()
    mock_ver_res.is_verified = False
    mock_verifier.verify.return_value = mock_ver_res

    events = []
    async def capture_event(ev):
        events.append(ev)

    orchestrator = ExecutionOrchestrator(
        planner=ExecutionPlanner(),
        resolver=mock_resolver,
        detector=mock_detector,
        verifier=mock_verifier,
        event_callback=capture_event
    )

    ws = Workspace(id=uuid4(), name="WS_Unknown", resources=[res])
    result = await orchestrator.orchestrate(ws)

    # Provider execute MUST NOT be called!
    mock_provider.execute.assert_not_called()

    # Orchestration result must reflect failure due to execution being blocked
    res_result = result.resource_results[res.id]
    assert res_result.status == ResourceExecutionStatus.FAILED
    assert "Execution blocked" in res_result.message

    # Events must show BLOCKED, never EXECUTING
    event_types = [e["type"] for e in events]
    assert "RESOURCE_EXECUTION_BLOCKED" in event_types
    assert "RESOURCE_EXECUTING" not in event_types


# ---------------------------------------------------------------------------
# 12. Context Verification Hardening (None, UNKNOWN, MATCH, Application-only)
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_12_context_verification_hardening():
    """
    Hardened Context Verification:
    - For a resource with Context, verification succeeds ONLY when detect_context_state() returns CONTEXT_MATCH.
    - None or UNKNOWN must NOT silently fall through to ordinary application verification.
    - Return the existing failure structure with a clear reason.
    - Application-only verification remains unchanged.
    """
    from app.state.verifier import ResourceVerifier, VerificationStatus

    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res_ctx = Resource(
        id=uuid4(),
        name="Context App",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx
    )

    mock_detector = AsyncMock()
    mock_detector.detect_state.return_value = CurrentState.RUNNING
    verifier = ResourceVerifier(detector=mock_detector)

    # 1. detect_context_state returns None -> fails verification
    mock_detector.detect_context_state.return_value = None
    res_none = await verifier.verify(res_ctx)
    assert res_none.is_verified is False
    assert res_none.status == VerificationStatus.VERIFICATION_FAILED
    assert "could not be detected" in res_none.reason

    # 2. detect_context_state returns CONTEXT_UNKNOWN -> fails verification
    mock_detector.detect_context_state.return_value = ContextRuntimeState.context_unknown(
        configured_identity=ctx.canonical_id
    )
    res_unknown = await verifier.verify(res_ctx)
    assert res_unknown.is_verified is False
    assert res_unknown.status == VerificationStatus.VERIFICATION_FAILED
    assert "CONTEXT_UNKNOWN" in res_unknown.reason

    # 3. detect_context_state returns DIFFERENT_CONTEXT -> fails verification
    mock_detector.detect_context_state.return_value = ContextRuntimeState.different_context(
        configured_identity=ctx.canonical_id,
        observed_identity=r"folder:c:\projects\other"
    )
    res_diff = await verifier.verify(res_ctx)
    assert res_diff.is_verified is False
    assert res_diff.status == VerificationStatus.VERIFICATION_FAILED
    assert "DIFFERENT_CONTEXT" in res_diff.reason

    # 4. detect_context_state returns CONTEXT_MATCH -> succeeds verification
    mock_detector.detect_context_state.return_value = ContextRuntimeState.context_match(
        configured_identity=ctx.canonical_id
    )
    res_match = await verifier.verify(res_ctx)
    assert res_match.is_verified is True
    assert res_match.status == VerificationStatus.VERIFIED
    assert res_match.reason is None

    # 5. Application-only resource (no context) -> unchanged behavior
    res_app_only = Resource(
        id=uuid4(),
        name="Calc App",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Windows\System32\calc.exe"},
        context=None
    )
    mock_detector.detect_context_state.reset_mock()
    res_app = await verifier.verify(res_app_only)
    assert res_app.is_verified is True
    assert res_app.status == VerificationStatus.VERIFIED
    # detect_context_state should NOT be called for Application-only resources
    mock_detector.detect_context_state.assert_not_called()


