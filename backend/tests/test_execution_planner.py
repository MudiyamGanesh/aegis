import pytest
import uuid
from typing import List
from app.domain.workspace import Workspace
from app.domain.resource import Resource
from app.domain.dependency import Dependency
from app.domain.state import DesiredState
from app.domain.context import Context
from app.execution.planner import (
    ExecutionPlanner,
    ExecutionPlanningError,
    ExecutionPlan,
    ExecutionStep,
    StepExecutionDisposition
)


def make_resource(name: str, required: bool = True) -> Resource:
    return Resource(
        id=uuid.uuid4(),
        name=name,
        resource_type="dummy",
        provider_type="dummy",
        config={},
        desired_state=DesiredState.READY,
        required=required
    )


def extract_resource_ids(plan: ExecutionPlan) -> List[uuid.UUID]:
    """Helper to extract resource IDs from the steps in order."""
    return [step.resource.id for step in plan.steps]


def test_empty_workspace_produces_empty_plan():
    workspace = Workspace(id=uuid.uuid4(), name="test")
    plan = ExecutionPlanner.plan(workspace)
    assert isinstance(plan, ExecutionPlan)
    assert plan.steps == []


def test_single_resource_produces_plan_with_that_resource():
    res_a = make_resource("A", required=True)
    workspace = Workspace(id=uuid.uuid4(), name="test", resources=[res_a])
    
    plan = ExecutionPlanner.plan(workspace)
    assert len(plan.steps) == 1
    assert plan.steps[0].resource == res_a
    assert plan.steps[0].required is True


def test_optional_resource_is_represented_as_optional():
    res_a = make_resource("A", required=False)
    workspace = Workspace(id=uuid.uuid4(), name="test", resources=[res_a])
    
    plan = ExecutionPlanner.plan(workspace)
    assert len(plan.steps) == 1
    assert plan.steps[0].required is False


def test_mixed_workspace_preserves_required_status():
    res_a = make_resource("A", required=True)
    res_b = make_resource("B", required=False)
    
    workspace = Workspace(id=uuid.uuid4(), name="test", resources=[res_a, res_b])
    plan = ExecutionPlanner.plan(workspace)
    
    assert len(plan.steps) == 2
    assert plan.steps[0].required is True
    assert plan.steps[1].required is False


def test_required_status_does_not_alter_dependency_ordering():
    res_a = make_resource("A", required=True)
    res_b = make_resource("B", required=False)
    
    # A depends on B. B must come first regardless of its optional status.
    dep = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)
    workspace = Workspace(
        id=uuid.uuid4(), 
        name="test", 
        resources=[res_a, res_b], 
        dependencies=[dep]
    )
    
    plan = ExecutionPlanner.plan(workspace)
    expected_order = [res_b.id, res_a.id]
    assert extract_resource_ids(plan) == expected_order
    
    assert plan.steps[0].resource.id == res_b.id
    assert plan.steps[0].required is False
    
    assert plan.steps[1].resource.id == res_a.id
    assert plan.steps[1].required is True


def test_multiple_independent_resources_preserve_dependency_resolver_ordering():
    res_a = make_resource("A")
    res_b = make_resource("B")
    res_c = make_resource("C")
    
    workspace = Workspace(id=uuid.uuid4(), name="test", resources=[res_a, res_b, res_c])
    plan = ExecutionPlanner.plan(workspace)
    
    # DependencyResolver returns original declaration order for independent resources
    expected_order = [res_a.id, res_b.id, res_c.id]
    assert extract_resource_ids(plan) == expected_order


def test_dependency_preserves_order_b_then_a():
    res_a = make_resource("A")
    res_b = make_resource("B")
    
    # A depends on B
    dep = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)
    workspace = Workspace(
        id=uuid.uuid4(), 
        name="test", 
        resources=[res_a, res_b], 
        dependencies=[dep]
    )
    
    plan = ExecutionPlanner.plan(workspace)
    expected_order = [res_b.id, res_a.id]
    assert extract_resource_ids(plan) == expected_order


def test_multi_level_dependencies_preserve_c_b_a():
    res_a = make_resource("A")
    res_b = make_resource("B")
    res_c = make_resource("C")
    
    # A depends on B, B depends on C
    dep1 = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)
    dep2 = Dependency(dependent_id=res_b.id, prerequisite_id=res_c.id)
    
    workspace = Workspace(
        id=uuid.uuid4(),
        name="test",
        resources=[res_a, res_b, res_c],
        dependencies=[dep1, dep2]
    )
    
    plan = ExecutionPlanner.plan(workspace)
    expected_order = [res_c.id, res_b.id, res_a.id]
    assert extract_resource_ids(plan) == expected_order


def test_multiple_prerequisites_preserve_resolver_order():
    res_a = make_resource("A")
    res_b = make_resource("B")
    res_c = make_resource("C")
    
    # A depends on B and C. B and C are independent.
    dep1 = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)
    dep2 = Dependency(dependent_id=res_a.id, prerequisite_id=res_c.id)
    
    workspace = Workspace(
        id=uuid.uuid4(),
        name="test",
        resources=[res_a, res_b, res_c],
        dependencies=[dep1, dep2]
    )
    
    plan = ExecutionPlanner.plan(workspace)
    # Resolver preserves declaration order for independent zeroes (B then C)
    expected_order = [res_b.id, res_c.id, res_a.id]
    assert extract_resource_ids(plan) == expected_order


def test_planner_does_not_reorder_resources_independently():
    # Construct a tricky workspace where if planner sorted alphabetically, it would fail
    res_z = make_resource("Z")
    res_y = make_resource("Y")
    res_x = make_resource("X")
    
    # X depends on Z
    dep = Dependency(dependent_id=res_x.id, prerequisite_id=res_z.id)
    
    workspace = Workspace(
        id=uuid.uuid4(),
        name="test",
        resources=[res_z, res_y, res_x],
        dependencies=[dep]
    )
    
    plan = ExecutionPlanner.plan(workspace)
    
    # Z and Y are independent. Their order in resources is Z then Y.
    # So initial zeroes: Z, Y. Popping Z frees X.
    # However X comes after Y in zero_in_degree list extension inside resolver.
    # Expected order: Z, Y, X
    expected_order = [res_z.id, res_y.id, res_x.id]
    assert extract_resource_ids(plan) == expected_order


def test_repeated_planning_produces_same_plan():
    res_a = make_resource("A")
    res_b = make_resource("B")
    res_c = make_resource("C")
    
    dep1 = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)
    
    workspace = Workspace(
        id=uuid.uuid4(),
        name="test",
        resources=[res_a, res_b, res_c],
        dependencies=[dep1]
    )
    
    plan1 = ExecutionPlanner.plan(workspace)
    plan2 = ExecutionPlanner.plan(workspace)
    
    assert extract_resource_ids(plan1) == extract_resource_ids(plan2)


def test_invalid_unresolvable_resource_references_handled():
    res_a = make_resource("A")
    res_b = make_resource("B")
    
    # B depends on A, A depends on B -> Cycle
    dep1 = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)
    dep2 = Dependency(dependent_id=res_b.id, prerequisite_id=res_a.id)
    
    # Bypass Workspace validation to trigger the error in DependencyResolver which planner should catch
    workspace = Workspace.model_construct(
        id=uuid.uuid4(),
        name="test",
        resources=[res_a, res_b],
        dependencies=[dep1, dep2],
        metadata={},
        config={},
        desired_state=DesiredState.READY
    )
    
    with pytest.raises(ExecutionPlanningError) as exc_info:
        ExecutionPlanner.plan(workspace)
        
    assert "Failed to resolve dependencies" in str(exc_info.value)


def test_empty_dependency_graphs_continue_to_work_correctly():
    res_a = make_resource("A")
    res_b = make_resource("B")
    
    # No dependencies
    workspace = Workspace(
        id=uuid.uuid4(),
        name="test",
        resources=[res_a, res_b],
        dependencies=[]
    )
    
    plan = ExecutionPlanner.plan(workspace)
    expected_order = [res_a.id, res_b.id]
    assert extract_resource_ids(plan) == expected_order


# ---------------------------------------------------------------------------
# Step 5: Context-Aware Execution Planning Tests
# ---------------------------------------------------------------------------

def test_application_only_planning_remains_unchanged():
    """
    Application-only resources:
    - Planning remains unchanged.
    - Each step has context=None and is_context_aware=False.
    - Preserves required flag and dependency ordering.
    """
    res_a = make_resource("AppA", required=True)
    res_b = make_resource("AppB", required=False)
    dep = Dependency(dependent_id=res_b.id, prerequisite_id=res_a.id)

    ws = Workspace(
        id=uuid.uuid4(),
        name="AppOnlyWorkspace",
        resources=[res_a, res_b],
        dependencies=[dep]
    )

    plan = ExecutionPlanner.plan(ws)
    assert len(plan.steps) == 2
    assert plan.steps[0].resource.id == res_a.id
    assert plan.steps[0].context is None
    assert plan.steps[0].is_context_aware is False
    assert plan.steps[0].order_index == 0
    assert plan.steps[0].disposition == StepExecutionDisposition.DEPENDENCY_ORDERED

    assert plan.steps[1].resource.id == res_b.id
    assert plan.steps[1].context is None
    assert plan.steps[1].is_context_aware is False
    assert plan.steps[1].order_index == 1

    assert len(plan.application_only_steps) == 2
    assert len(plan.context_aware_steps) == 0


def test_context_is_preserved_on_planned_resources():
    """
    Application + Context resources:
    - Each planned step preserves the resource's configured Context.
    - is_context_aware is True.
    - Context canonical_id, path, and attributes are preserved on the step.
    """
    ctx_folder = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res_folder = Resource(
        id=uuid.uuid4(),
        name="VSCode Workspace",
        resource_type="application",
        provider_type="generic_application",
        config={"executable": r"C:\Apps\Code.exe"},
        desired_state=DesiredState.RUNNING,
        context=ctx_folder
    )

    ctx_browser = Context.from_website("https://github.com", browser="chrome", profile="Work")
    res_browser = Resource(
        id=uuid.uuid4(),
        name="GitHub Work",
        resource_type="application",
        provider_type="generic_application",
        config={"executable": r"C:\Apps\chrome.exe"},
        desired_state=DesiredState.RUNNING,
        context=ctx_browser
    )

    ws = Workspace(
        id=uuid.uuid4(),
        name="ContextWorkspace",
        resources=[res_folder, res_browser]
    )

    plan = ExecutionPlanner.plan(ws)
    assert len(plan.steps) == 2

    step_folder = plan.get_step(res_folder.id)
    assert step_folder is not None
    assert step_folder.is_context_aware is True
    assert step_folder.context is not None
    assert step_folder.context.canonical_id == ctx_folder.canonical_id
    assert step_folder.context.path == ctx_folder.path

    step_browser = plan.get_step(res_browser.id)
    assert step_browser is not None
    assert step_browser.is_context_aware is True
    assert step_browser.context is not None
    assert step_browser.context.canonical_id == ctx_browser.canonical_id
    assert step_browser.context.profile == "Work"

    assert len(plan.context_aware_steps) == 2
    assert len(plan.application_only_steps) == 0


def test_multiple_different_context_resources_remain_distinct():
    """
    Multiple resources using the same Application with different Contexts:
    - Both planned steps are distinct in the plan.
    - Contexts never collapse or merge.
    - Steps preserve distinct IDs and distinct canonical_ids.
    """
    ctx_a = Context.from_path(r"C:\Projects\ProjectA", is_folder=True)
    ctx_b = Context.from_path(r"C:\Projects\ProjectB", is_folder=True)

    res_a = Resource(
        id=uuid.uuid4(),
        name="Code - Project A",
        resource_type="application",
        provider_type="generic_application",
        config={"executable": r"C:\Apps\Code.exe"},
        desired_state=DesiredState.RUNNING,
        context=ctx_a
    )

    res_b = Resource(
        id=uuid.uuid4(),
        name="Code - Project B",
        resource_type="application",
        provider_type="generic_application",
        config={"executable": r"C:\Apps\Code.exe"},
        desired_state=DesiredState.RUNNING,
        context=ctx_b
    )

    ws = Workspace(
        id=uuid.uuid4(),
        name="MultiContextWorkspace",
        resources=[res_a, res_b]
    )

    plan = ExecutionPlanner.plan(ws)
    assert len(plan.steps) == 2
    assert plan.steps[0].resource.id != plan.steps[1].resource.id
    assert plan.steps[0].context.canonical_id != plan.steps[1].context.canonical_id
    assert plan.steps[0].context.canonical_id == ctx_a.canonical_id
    assert plan.steps[1].context.canonical_id == ctx_b.canonical_id


def test_existing_dependency_order_is_preserved_with_context():
    """
    Dependencies between Context-aware and Application-only resources:
    - Topological ordering is strictly preserved.
    - Prerequisites execute before dependents regardless of context presence.
    """
    res_c = make_resource("DatabaseService", required=True)
    ctx_b = Context.from_vm("Backend-VM")
    res_b = Resource(
        id=uuid.uuid4(),
        name="Backend VM",
        resource_type="application",
        provider_type="generic_application",
        config={"executable": r"C:\VBox\VBoxManage.exe"},
        desired_state=DesiredState.RUNNING,
        context=ctx_b
    )
    ctx_a = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res_a = Resource(
        id=uuid.uuid4(),
        name="Editor",
        resource_type="application",
        provider_type="generic_application",
        config={"executable": r"C:\Apps\Code.exe"},
        desired_state=DesiredState.RUNNING,
        context=ctx_a
    )

    dep_b_on_c = Dependency(dependent_id=res_b.id, prerequisite_id=res_c.id)
    dep_a_on_b = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)

    ws = Workspace(
        id=uuid.uuid4(),
        name="DependencyWorkspace",
        resources=[res_a, res_b, res_c],
        dependencies=[dep_b_on_c, dep_a_on_b]
    )

    plan = ExecutionPlanner.plan(ws)
    assert extract_resource_ids(plan) == [res_c.id, res_b.id, res_a.id]
    assert plan.steps[0].order_index == 0
    assert plan.steps[1].order_index == 1
    assert plan.steps[2].order_index == 2
    assert plan.steps[0].context is None
    assert plan.steps[1].context.canonical_id == ctx_b.canonical_id
    assert plan.steps[2].context.canonical_id == ctx_a.canonical_id


def test_planner_does_not_execute_providers_or_perform_runtime_detection(monkeypatch):
    """
    The planner consumes resource configuration and dependency information ONLY.
    Must NOT execute providers, detect process state, or perform runtime identity detection.
    """
    from unittest.mock import MagicMock
    from app.providers.generic_application import GenericApplicationProvider
    from app.state.runtime_identity import RuntimeIdentityDetector

    mock_execute = MagicMock()
    mock_detect = MagicMock()
    mock_evaluate_runtime = MagicMock()

    monkeypatch.setattr(GenericApplicationProvider, "execute", mock_execute)
    monkeypatch.setattr(GenericApplicationProvider, "detect", mock_detect)
    monkeypatch.setattr(RuntimeIdentityDetector, "evaluate_runtime_state", mock_evaluate_runtime)

    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res = Resource(
        id=uuid.uuid4(),
        name="Editor",
        resource_type="application",
        provider_type="generic_application",
        config={"executable": r"C:\Apps\Code.exe"},
        desired_state=DesiredState.RUNNING,
        context=ctx
    )

    ws = Workspace(id=uuid.uuid4(), name="NoExecutionWS", resources=[res])
    plan = ExecutionPlanner.plan(ws)

    assert len(plan.steps) == 1
    mock_execute.assert_not_called()
    mock_detect.assert_not_called()
    mock_evaluate_runtime.assert_not_called()


def test_repeated_planning_produces_same_plan_with_context():
    """
    Repeated execution of ExecutionPlanner.plan produces identical deterministic plans.
    """
    ctx_a = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    ctx_b = Context.from_vm("DevVM")

    res_a = Resource(
        id=uuid.uuid4(),
        name="A",
        resource_type="application",
        provider_type="generic_application",
        config={"executable": "a.exe"},
        desired_state=DesiredState.RUNNING,
        context=ctx_a
    )
    res_b = Resource(
        id=uuid.uuid4(),
        name="B",
        resource_type="application",
        provider_type="generic_application",
        config={"executable": "b.exe"},
        desired_state=DesiredState.RUNNING,
        context=ctx_b
    )
    dep = Dependency(dependent_id=res_b.id, prerequisite_id=res_a.id)

    ws = Workspace(id=uuid.uuid4(), name="DeterministicWS", resources=[res_a, res_b], dependencies=[dep])

    plan1 = ExecutionPlanner.plan(ws)
    plan2 = ExecutionPlanner.plan(ws)

    assert extract_resource_ids(plan1) == extract_resource_ids(plan2)
    for s1, s2 in zip(plan1.steps, plan2.steps):
        assert s1.resource.id == s2.resource.id
        assert s1.order_index == s2.order_index
        assert s1.context.canonical_id == s2.context.canonical_id
        assert s1.disposition == s2.disposition


def test_planned_resource_distinguishes_execution_dispositions():
    """
    Planned resources can distinguish:
    - already satisfied Context (CONTEXT_MATCH -> ALREADY_SATISFIED)
    - execution required (APP_NOT_RUNNING / DIFFERENT_CONTEXT -> EXECUTION_REQUIRED)
    - execution blocked because Context is unknown (CONTEXT_UNKNOWN -> EXECUTION_BLOCKED)
    - dependency-ordered execution (no context or no runtime evaluation -> DEPENDENCY_ORDERED)
    """
    from app.domain.runtime_state import ContextRuntimeState

    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res = Resource(
        id=uuid.uuid4(),
        name="App",
        resource_type="application",
        provider_type="generic_application",
        config={"executable": "app.exe"},
        desired_state=DesiredState.RUNNING,
        context=ctx
    )

    ws = Workspace(id=uuid.uuid4(), name="DistinguishWS", resources=[res])
    plan = ExecutionPlanner.plan(ws)
    step = plan.steps[0]

    # 1. Dependency-ordered by default
    assert step.distinguish_execution(None) == StepExecutionDisposition.DEPENDENCY_ORDERED
    assert step.disposition == StepExecutionDisposition.DEPENDENCY_ORDERED

    # 2. Already satisfied (CONTEXT_MATCH)
    match_state = ContextRuntimeState.context_match(ctx.canonical_id)
    assert step.distinguish_execution(match_state) == StepExecutionDisposition.ALREADY_SATISFIED

    # 3. Execution required (APP_NOT_RUNNING)
    not_running_state = ContextRuntimeState.app_not_running(ctx.canonical_id)
    assert step.distinguish_execution(not_running_state) == StepExecutionDisposition.EXECUTION_REQUIRED

    # 4. Execution required (DIFFERENT_CONTEXT)
    diff_state = ContextRuntimeState.different_context(ctx.canonical_id, observed_identity="folder:other")
    assert step.distinguish_execution(diff_state) == StepExecutionDisposition.EXECUTION_REQUIRED

    # 5. Execution blocked (CONTEXT_UNKNOWN)
    unknown_state = ContextRuntimeState.context_unknown(ctx.canonical_id)
    assert step.distinguish_execution(unknown_state) == StepExecutionDisposition.EXECUTION_BLOCKED

    # 6. Planning with pre-provided context states preserves disposition
    plan_with_states = ExecutionPlanner.plan(ws, context_states={res.id: unknown_state})
    step_blocked = plan_with_states.steps[0]
    assert step_blocked.disposition == StepExecutionDisposition.EXECUTION_BLOCKED
    assert step_blocked.is_blocked is True
    assert step_blocked.is_executable is False
    assert step_blocked.is_satisfied is False

    plan_satisfied = ExecutionPlanner.plan(ws, context_states={res.id: match_state})
    step_sat = plan_satisfied.steps[0]
    assert step_sat.disposition == StepExecutionDisposition.ALREADY_SATISFIED
    assert step_sat.is_satisfied is True
    assert step_sat.is_executable is True
    assert step_sat.is_blocked is False

