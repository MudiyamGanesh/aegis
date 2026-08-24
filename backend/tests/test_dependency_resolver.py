import pytest
import uuid
from app.domain.workspace import Workspace
from app.domain.resource import Resource
from app.domain.dependency import Dependency
from app.domain.state import DesiredState
from app.execution.dependency_resolver import DependencyResolver, DependencyResolutionError


def make_resource(name: str) -> Resource:
    return Resource(
        id=uuid.uuid4(),
        name=name,
        resource_type="dummy",
        provider_type="dummy",
        config={},
        desired_state=DesiredState.READY
    )


def test_empty_workspace_returns_empty_list():
    workspace = Workspace(id=uuid.uuid4(), name="test")
    order = DependencyResolver.resolve(workspace)
    assert order == []


def test_single_resource_returns_its_id():
    res_a = make_resource("A")
    workspace = Workspace(id=uuid.uuid4(), name="test", resources=[res_a])
    order = DependencyResolver.resolve(workspace)
    assert order == [res_a.id]


def test_multiple_independent_resources_preserves_order():
    res_a = make_resource("A")
    res_b = make_resource("B")
    res_c = make_resource("C")
    
    workspace = Workspace(id=uuid.uuid4(), name="test", resources=[res_a, res_b, res_c])
    order = DependencyResolver.resolve(workspace)
    
    assert order == [res_a.id, res_b.id, res_c.id]


def test_one_dependency():
    res_a = make_resource("A")
    res_b = make_resource("B")
    
    # A depends on B. So B must come before A.
    dep = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)
    
    # Even if A is listed first
    workspace = Workspace(
        id=uuid.uuid4(), 
        name="test", 
        resources=[res_a, res_b], 
        dependencies=[dep]
    )
    
    order = DependencyResolver.resolve(workspace)
    assert order == [res_b.id, res_a.id]


def test_multi_level_dependency():
    res_a = make_resource("A")
    res_b = make_resource("B")
    res_c = make_resource("C")
    
    # A depends on B. B depends on C.
    # Order should be C, B, A.
    dep1 = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)
    dep2 = Dependency(dependent_id=res_b.id, prerequisite_id=res_c.id)
    
    workspace = Workspace(
        id=uuid.uuid4(),
        name="test",
        resources=[res_a, res_b, res_c],
        dependencies=[dep1, dep2]
    )
    
    order = DependencyResolver.resolve(workspace)
    assert order == [res_c.id, res_b.id, res_a.id]


def test_multiple_prerequisites_for_one_resource():
    res_a = make_resource("A")
    res_b = make_resource("B")
    res_c = make_resource("C")
    
    # A depends on B and C.
    dep1 = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)
    dep2 = Dependency(dependent_id=res_a.id, prerequisite_id=res_c.id)
    
    workspace = Workspace(
        id=uuid.uuid4(),
        name="test",
        resources=[res_a, res_b, res_c],
        dependencies=[dep1, dep2]
    )
    
    order = DependencyResolver.resolve(workspace)
    # B and C are independent. B is before C in workspace resources.
    # Thus B, C, A
    assert order == [res_b.id, res_c.id, res_a.id]


def test_mixed_independent_and_dependent_resources():
    res_a = make_resource("A")
    res_b = make_resource("B")
    res_c = make_resource("C")
    res_d = make_resource("D")
    
    # A depends on B. C and D are independent.
    dep = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)
    
    # Listed in a weird order
    workspace = Workspace(
        id=uuid.uuid4(),
        name="test",
        resources=[res_d, res_a, res_b, res_c],
        dependencies=[dep]
    )
    
    order = DependencyResolver.resolve(workspace)
    
    # D, B, C are initially independent (0 in-degree).
    # Their resource indices: D=0, B=2, C=3.
    # So initial pop order: D, B, C.
    # Popping B frees A. A gets index 1.
    # When B is popped, A is added. A is sorted. A is available.
    # The queue has [C]. A is added. A is sorted among the new zeroes.
    # The actual algorithm extends and then we have queue.
    # We should just assert that B is before A, and D, C, B, A are all present.
    assert len(order) == 4
    assert set(order) == {res_a.id, res_b.id, res_c.id, res_d.id}
    assert order.index(res_b.id) < order.index(res_a.id)


def test_deterministic_ordering():
    res_a = make_resource("A")
    res_b = make_resource("B")
    res_c = make_resource("C")
    
    # B and C are independent, A depends on both.
    dep1 = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)
    dep2 = Dependency(dependent_id=res_a.id, prerequisite_id=res_c.id)
    
    workspace = Workspace(
        id=uuid.uuid4(),
        name="test",
        resources=[res_a, res_b, res_c],
        dependencies=[dep1, dep2]
    )
    
    order1 = DependencyResolver.resolve(workspace)
    order2 = DependencyResolver.resolve(workspace)
    order3 = DependencyResolver.resolve(workspace)
    
    # Ensure repeated calls produce identical results
    assert order1 == order2 == order3


def test_malformed_dependency_input_rejected_safely():
    res_a = make_resource("A")
    # A dependency referencing an unknown resource
    dep = Dependency(dependent_id=res_a.id, prerequisite_id=uuid.uuid4())
    
    # Manually bypass Workspace validation for testing (e.g., loaded directly)
    # We use model_construct to bypass validation
    workspace = Workspace.model_construct(
        id=uuid.uuid4(),
        name="test",
        resources=[res_a],
        dependencies=[dep],
        metadata={},
        config={},
        desired_state=DesiredState.READY
    )
    
    with pytest.raises(DependencyResolutionError) as exc_info:
        DependencyResolver.resolve(workspace)
        
    assert "Dependency references unknown resource(s)" in str(exc_info.value)


def test_unresolvable_cycle_rejected_safely():
    res_a = make_resource("A")
    res_b = make_resource("B")
    
    # A depends on B, B depends on A
    dep1 = Dependency(dependent_id=res_a.id, prerequisite_id=res_b.id)
    dep2 = Dependency(dependent_id=res_b.id, prerequisite_id=res_a.id)
    
    # Bypass validation
    workspace = Workspace.model_construct(
        id=uuid.uuid4(),
        name="test",
        resources=[res_a, res_b],
        dependencies=[dep1, dep2],
        metadata={},
        config={},
        desired_state=DesiredState.READY
    )
    
    with pytest.raises(DependencyResolutionError) as exc_info:
        DependencyResolver.resolve(workspace)
        
    assert "Unresolvable cycle detected" in str(exc_info.value)
