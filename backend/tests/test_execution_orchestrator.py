import pytest
import asyncio
from uuid import uuid4
from typing import Any, List

from app.domain.workspace import Workspace
from app.domain.resource import Resource, RetryPolicy
from app.domain.dependency import Dependency
from app.domain.state import DesiredState, CurrentState
from app.execution.planner import ExecutionPlanner
from app.execution.dependency_resolver import DependencyResolver
from app.execution.orchestrator import (
    ExecutionOrchestrator,
    WorkspaceExecutionStatus,
    ResourceExecutionStatus
)
from app.providers.base import BaseProvider
from app.providers.registry import ProviderRegistry
from app.providers.resolver import ProviderResolver as ProvResolver
from app.state.detector import ResourceDetector
from app.state.verifier import ResourceVerifier


class MockLifecycleProvider(BaseProvider):
    # Class-level state to persist across instantiations by ResourceDetector
    calls: List[str] = []
    should_validate: bool = True
    detect_states: List[Any] = []
    executed_order: List[str] = []
    optional_boom: bool = False
    execution_boom: bool = False
    advance_clock_amount: float = 0.0
    orchestrator_ref: Any = None
    
    @classmethod
    def reset(cls):
        cls.calls = []
        cls.should_validate = True
        cls.detect_states = []
        cls.executed_order = []
        cls.optional_boom = False
        cls.execution_boom = False
        cls.advance_clock_amount = 0.0
        cls.orchestrator_ref = None
        
    async def validate(self, resource: Resource) -> None:
        self.__class__.calls.append("validate")
        if not self.__class__.should_validate:
            raise ValueError("Validation failed")
            
    async def detect(self, resource: Resource) -> Any:
        self.__class__.calls.append("detect")
        if self.__class__.advance_clock_amount > 0 and self.__class__.orchestrator_ref:
            self.__class__.orchestrator_ref.ft.advance(self.__class__.advance_clock_amount)
            
        return self.__class__.detect_states.pop(0) if self.__class__.detect_states else "absent"
        
    async def reconcile(self, resource: Resource, current_state: Any) -> bool:
        self.__class__.calls.append("reconcile")
        return current_state != resource.desired_state.value
        
    async def execute(self, resource: Resource) -> None:
        if self.__class__.execution_boom:
            raise RuntimeError("Execution boom")
        if self.__class__.optional_boom and not resource.required:
            raise RuntimeError("Optional boom")
            
        self.__class__.calls.append("execute")
        self.__class__.executed_order.append(resource.name)
        
    async def verify(self, resource: Resource) -> bool:
        self.__class__.calls.append("verify")
        return True
        
    async def stop(self, resource: Resource) -> None:
        self.__class__.calls.append("stop")


@pytest.fixture
def mock_registry():
    MockLifecycleProvider.reset()
    registry = ProviderRegistry()
    registry.register("mock", MockLifecycleProvider)
    return registry


@pytest.fixture
def orchestrator(mock_registry):
    resolver = ProvResolver(mock_registry)
    detector = ResourceDetector(resolver)
    verifier = ResourceVerifier(detector)
    planner = ExecutionPlanner()
    
    async def fast_sleep(s: float):
        pass
        
    class FastTime:
        def __init__(self):
            self.t = 0.0
        def time(self):
            return self.t
        def advance(self, amount: float):
            self.t += amount

    ft = FastTime()
    
    orch = ExecutionOrchestrator(
        planner=planner,
        resolver=resolver,
        detector=detector,
        verifier=verifier,
        sleep_fn=fast_sleep,
        time_fn=ft.time
    )
    orch.ft = ft  # attach for test manipulation
    return orch


def create_resource(
    name: str = "test-res",
    required: bool = True,
    desired_state: DesiredState = DesiredState.READY,
    max_attempts: int = 3,
    timeout: float = 300.0
) -> Resource:
    return Resource(
        id=uuid4(),
        name=name,
        resource_type="dummy",
        provider_type="mock",
        config={},
        desired_state=desired_state,
        required=required,
        retry_policy=RetryPolicy(max_attempts=max_attempts, timeout_seconds=timeout)
    )


@pytest.mark.asyncio
async def test_empty_workspace(orchestrator):
    workspace = Workspace(id=uuid4(), name="empty", resources=[], dependencies=[])
    result = await orchestrator.orchestrate(workspace)
    assert result.status == WorkspaceExecutionStatus.SUCCESS
    assert not result.resource_results


@pytest.mark.asyncio
async def test_single_resource_already_satisfied(orchestrator, mock_registry):
    resource = create_resource(desired_state=DesiredState.READY)
    workspace = Workspace(id=uuid4(), name="single", resources=[resource], dependencies=[])
    
    # 1st detect: ready -> NO execution needed
    # 2nd detect (via verify): ready -> verify succeeds
    MockLifecycleProvider.detect_states = ["ready", "ready"]
    
    result = await orchestrator.orchestrate(workspace)
    
    assert result.status == WorkspaceExecutionStatus.SUCCESS
    res_result = result.resource_results[resource.id]
    assert res_result.status == ResourceExecutionStatus.SUCCESS
    assert "Execution succeeded and verified" in res_result.message
    
    calls = MockLifecycleProvider.calls
    # Should skip 'execute' but still call 'verify'
    assert calls == ["validate", "detect", "detect"]


@pytest.mark.asyncio
async def test_resource_requiring_execution(orchestrator, mock_registry):
    resource = create_resource(desired_state=DesiredState.READY)
    workspace = Workspace(id=uuid4(), name="test", resources=[resource], dependencies=[])
    
    # 1st detect: absent -> needs execution
    # 2nd detect (via verify): ready -> success
    MockLifecycleProvider.detect_states = ["absent", "ready"]
    
    result = await orchestrator.orchestrate(workspace)
    
    assert result.status == WorkspaceExecutionStatus.SUCCESS
    assert result.resource_results[resource.id].status == ResourceExecutionStatus.SUCCESS
    
    calls = MockLifecycleProvider.calls
    # validate -> detect (reconcile says action required) -> execute -> detect (from verify)
    assert calls == ["validate", "detect", "execute", "detect"]


@pytest.mark.asyncio
async def test_provider_validation_failure(orchestrator, mock_registry):
    resource = create_resource()
    workspace = Workspace(id=uuid4(), name="test", resources=[resource], dependencies=[])
    
    MockLifecycleProvider.should_validate = False
            
    result = await orchestrator.orchestrate(workspace)
    
    assert result.status == WorkspaceExecutionStatus.FAILED
    assert result.resource_results[resource.id].status == ResourceExecutionStatus.FAILED
    assert "Validation failed" in result.resource_results[resource.id].message


@pytest.mark.asyncio
async def test_verification_failure_and_retry_exhaustion(orchestrator, mock_registry):
    # Setup resource with only 2 attempts
    resource = create_resource(max_attempts=2)
    workspace = Workspace(id=uuid4(), name="test", resources=[resource], dependencies=[])
    
    # never reaches ready, so verify fails
    MockLifecycleProvider.detect_states = ["absent", "absent", "absent", "absent"]
    
    result = await orchestrator.orchestrate(workspace)
    
    assert result.status == WorkspaceExecutionStatus.FAILED
    assert result.resource_results[resource.id].status == ResourceExecutionStatus.FAILED
    assert "Verification failed" in result.resource_results[resource.id].message
    assert "Max attempts" in result.resource_results[resource.id].message
    
    calls = MockLifecycleProvider.calls
    # attempt 1: validate -> detect -> execute -> detect(verify fails)
    # attempt 2: detect(verify fails) -> exhaust
    assert calls == ["validate", "detect", "execute", "detect", "detect"]


@pytest.mark.asyncio
async def test_timeout_termination(orchestrator, mock_registry):
    resource = create_resource(timeout=5.0)
    workspace = Workspace(id=uuid4(), name="test", resources=[resource], dependencies=[])
    
    MockLifecycleProvider.advance_clock_amount = 10.0
    MockLifecycleProvider.orchestrator_ref = orchestrator
    MockLifecycleProvider.detect_states = ["absent", "absent"]
    
    result = await orchestrator.orchestrate(workspace)
    
    assert result.status == WorkspaceExecutionStatus.FAILED
    assert result.resource_results[resource.id].status == ResourceExecutionStatus.FAILED
    assert "Timeout" in result.resource_results[resource.id].message


@pytest.mark.asyncio
async def test_required_resource_failure_continues_independent_and_skips_dependents(orchestrator, mock_registry):
    r1 = create_resource(name="r1", required=True)
    r2 = create_resource(name="r2", required=True)
    r3 = create_resource(name="r3", required=True)
    # r3 depends on r1; r2 is independent
    dep = Dependency(prerequisite_id=r1.id, dependent_id=r3.id)
    workspace = Workspace(id=uuid4(), name="test", resources=[r1, r2, r3], dependencies=[dep])

    # r1 fails execution, r2 detects absent -> executes -> verifies ready
    MockLifecycleProvider.detect_states = ["absent", "absent", "ready"]
    call_count = 0
    orig_execute = MockLifecycleProvider.execute

    async def selective_execute(self, resource):
        nonlocal call_count
        call_count += 1
        if resource.id == r1.id:
            raise RuntimeError("Boom r1")
        return await orig_execute(self, resource)

    MockLifecycleProvider.execute = selective_execute
    try:
        result = await orchestrator.orchestrate(workspace)
    finally:
        MockLifecycleProvider.execute = orig_execute

    assert result.status == WorkspaceExecutionStatus.FAILED
    assert result.resource_results[r1.id].status == ResourceExecutionStatus.FAILED
    # Independent r2 still runs and succeeds
    assert result.resource_results[r2.id].status == ResourceExecutionStatus.SUCCESS
    # Dependent r3 is skipped because its prerequisite r1 failed
    assert result.resource_results[r3.id].status == ResourceExecutionStatus.SKIPPED
    assert "Skipped due to failed prerequisite dependency" in result.resource_results[r3.id].message


@pytest.mark.asyncio
async def test_optional_resource_failure_allows_continuation(orchestrator, mock_registry):
    r1 = create_resource(name="r1", required=False)
    r2 = create_resource(name="r2", required=True)
    workspace = Workspace(id=uuid4(), name="test", resources=[r1, r2], dependencies=[])
    
    MockLifecycleProvider.detect_states = ["absent", "ready", "absent", "ready"]
    MockLifecycleProvider.optional_boom = True
            
    result = await orchestrator.orchestrate(workspace)
    
    assert result.status == WorkspaceExecutionStatus.SUCCESS
    
    r1_res = result.resource_results[r1.id]
    r2_res = result.resource_results[r2.id]
    
    assert r1_res.status == ResourceExecutionStatus.FAILED
    assert r2_res.status == ResourceExecutionStatus.SUCCESS


@pytest.mark.asyncio
async def test_dependency_respecting_execution_order(orchestrator, mock_registry):
    r1 = create_resource(name="r1")
    r2 = create_resource(name="r2")
    # r2 depends on r1
    dep = Dependency(prerequisite_id=r1.id, dependent_id=r2.id)
    # Order in list is reversed to ensure planner does the sorting
    workspace = Workspace(id=uuid4(), name="test", resources=[r2, r1], dependencies=[dep])
    
    MockLifecycleProvider.detect_states = ["absent", "ready", "absent", "ready"]
    
    await orchestrator.orchestrate(workspace)
    
    assert MockLifecycleProvider.executed_order == ["r1", "r2"]
