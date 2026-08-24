import pytest
import uuid
from typing import List
from app.domain.workspace import Workspace
from app.domain.resource import Resource
from app.domain.dependency import Dependency
from app.domain.state import DesiredState
from app.execution.planner import ExecutionPlanner, ExecutionPlanningError, ExecutionPlan, ExecutionStep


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
