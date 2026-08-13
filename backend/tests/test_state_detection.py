import pytest
from uuid import uuid4
from typing import Any

from app.domain.resource import Resource
from app.domain.state import DesiredState, CurrentState
from app.providers.base import BaseProvider
from app.providers.registry import ProviderRegistry
from app.providers.resolver import ProviderResolver
from app.state.detector import ResourceDetector, StateDetectionError


class MockStateProvider(BaseProvider):
    """A mock provider that simulates state detection."""
    
    # Store returned state directly on the class for tests to manipulate easily
    return_state: Any = CurrentState.READY
    raise_error: bool = False
    detect_called: bool = False
    
    async def validate(self, resource: Resource) -> None: pass
    
    async def detect(self, resource: Resource) -> Any:
        MockStateProvider.detect_called = True
        if MockStateProvider.raise_error:
            raise Exception("Simulated provider detection error")
        return MockStateProvider.return_state
        
    async def reconcile(self, resource: Resource, current_state: Any) -> bool: return False
    async def execute(self, resource: Resource) -> None: pass
    async def verify(self, resource: Resource) -> bool: return True
    async def stop(self, resource: Resource) -> None: pass


@pytest.fixture
def registry():
    reg = ProviderRegistry()
    reg.register("mock_state", MockStateProvider)
    return reg


@pytest.fixture
def resolver(registry):
    return ProviderResolver(registry)


@pytest.fixture
def detector(resolver):
    return ResourceDetector(resolver)


@pytest.fixture
def resource():
    return Resource(
        id=uuid4(),
        name="test-resource",
        resource_type="dummy",
        provider_type="mock_state",
        config={},
        desired_state=DesiredState.READY
    )


@pytest.fixture(autouse=True)
def reset_mock_provider():
    MockStateProvider.return_state = CurrentState.READY
    MockStateProvider.raise_error = False
    MockStateProvider.detect_called = False
    yield


@pytest.mark.asyncio
async def test_detect_state_success(detector, resource):
    """Verify state detection correctly invokes the provider and returns CurrentState."""
    MockStateProvider.return_state = CurrentState.RUNNING
    
    state = await detector.detect_state(resource)
    
    assert MockStateProvider.detect_called
    assert state == CurrentState.RUNNING


@pytest.mark.asyncio
async def test_detect_state_normalizes_string(detector, resource):
    """Verify that a string state is normalized into the CurrentState enum."""
    MockStateProvider.return_state = "absent"
    
    state = await detector.detect_state(resource)
    
    assert state == CurrentState.ABSENT


@pytest.mark.asyncio
async def test_detect_state_unknown_provider_raises_error(detector, resource):
    """Verify an unknown provider correctly propagates a StateDetectionError."""
    resource.provider_type = "unknown_type"
    
    with pytest.raises(StateDetectionError) as exc_info:
        await detector.detect_state(resource)
        
    assert "Cannot detect state" in str(exc_info.value)
    assert "unknown_type" in str(exc_info.value)


@pytest.mark.asyncio
async def test_detect_state_provider_error_raises_error(detector, resource):
    """Verify that provider detection errors are wrapped in StateDetectionError."""
    MockStateProvider.raise_error = True
    
    with pytest.raises(StateDetectionError) as exc_info:
        await detector.detect_state(resource)
        
    assert "Provider detection failed" in str(exc_info.value)
    assert "test-resource" in str(exc_info.value)


@pytest.mark.asyncio
async def test_detect_state_invalid_state_raises_error(detector, resource):
    """Verify that if the provider returns an invalid state string, it's caught."""
    MockStateProvider.return_state = "totally_invalid_state"
    
    with pytest.raises(StateDetectionError) as exc_info:
        await detector.detect_state(resource)
        
    assert "invalid state" in str(exc_info.value)
