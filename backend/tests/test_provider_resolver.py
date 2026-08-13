import pytest
from uuid import uuid4
from typing import Any

from app.domain.resource import Resource
from app.domain.state import DesiredState
from app.providers.base import BaseProvider
from app.providers.registry import ProviderRegistry, UnknownProviderError
from app.providers.resolver import ProviderResolver


class MockTestProvider(BaseProvider):
    """A mock provider class solely for testing resolution."""
    async def validate(self, resource: Resource) -> None: pass
    async def detect(self, resource: Resource) -> Any: pass
    async def reconcile(self, resource: Resource, current_state: Any) -> bool: return False
    async def execute(self, resource: Resource) -> None: pass
    async def verify(self, resource: Resource) -> bool: return True
    async def stop(self, resource: Resource) -> None: pass


@pytest.fixture
def registry():
    reg = ProviderRegistry()
    reg.register("mock_type", MockTestProvider)
    return reg


@pytest.fixture
def resolver(registry):
    return ProviderResolver(registry)


def test_resolve_registered_provider(resolver):
    resource = Resource(
        id=uuid4(),
        name="test-resource",
        resource_type="dummy",
        provider_type="mock_type",
        config={},
        desired_state=DesiredState.READY
    )
    
    provider_class = resolver.resolve(resource)
    assert provider_class is MockTestProvider


def test_resolve_unknown_provider_raises_error(resolver):
    resource = Resource(
        id=uuid4(),
        name="test-resource",
        resource_type="dummy",
        provider_type="unregistered_type",
        config={},
        desired_state=DesiredState.READY
    )
    
    with pytest.raises(UnknownProviderError) as exc_info:
        resolver.resolve(resource)
        
    assert "unregistered_type" in str(exc_info.value)

def test_resolve_does_not_instantiate():
    """Verify that resolution only returns the class, without instantiating or executing."""
    class StateTrackingProvider(MockTestProvider):
        instantiated = False
        
        def __init__(self):
            StateTrackingProvider.instantiated = True
            
    registry = ProviderRegistry()
    registry.register("state_tracker", StateTrackingProvider)
    resolver = ProviderResolver(registry)
    
    resource = Resource(
        id=uuid4(),
        name="test-resource",
        resource_type="dummy",
        provider_type="state_tracker",
        config={},
        desired_state=DesiredState.READY
    )
    
    provider_class = resolver.resolve(resource)
    
    assert provider_class is StateTrackingProvider
    assert not StateTrackingProvider.instantiated
