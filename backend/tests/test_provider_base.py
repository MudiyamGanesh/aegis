import pytest
from uuid import uuid4
from typing import Any

from app.domain.resource import Resource
from app.domain.state import DesiredState
from app.providers.base import BaseProvider


def test_base_provider_cannot_be_instantiated():
    """Verify that the abstract base class cannot be instantiated directly."""
    with pytest.raises(TypeError):
        BaseProvider()


def test_concrete_provider_satisfies_contract():
    """Verify that a minimal concrete implementation can satisfy the contract."""
    
    class MinimalTestProvider(BaseProvider):
        async def validate(self, resource: Resource) -> None:
            pass
            
        async def detect(self, resource: Resource) -> Any:
            return "READY"
            
        async def reconcile(self, resource: Resource, current_state: Any) -> bool:
            return False
            
        async def execute(self, resource: Resource) -> None:
            pass
            
        async def verify(self, resource: Resource) -> bool:
            return True
            
        async def stop(self, resource: Resource) -> None:
            pass
            
    provider = MinimalTestProvider()
    assert isinstance(provider, BaseProvider)
    
    # Optional: Verify it can be called with a Resource
    resource = Resource(
        id=uuid4(),
        name="test-resource",
        resource_type="dummy",
        provider_type="minimal",
        config={},
        desired_state=DesiredState.READY
    )
    
    import asyncio
    
    async def run_methods():
        await provider.validate(resource)
        state = await provider.detect(resource)
        assert state == "READY"
        action_needed = await provider.reconcile(resource, state)
        assert action_needed is False
        await provider.execute(resource)
        verified = await provider.verify(resource)
        assert verified is True
        await provider.stop(resource)
        
    asyncio.run(run_methods())

def test_missing_lifecycle_methods_raise_error():
    """Verify that missing methods prevent instantiation."""
    
    class IncompleteProvider(BaseProvider):
        async def validate(self, resource: Resource) -> None:
            pass
        # missing detect, reconcile, execute, verify, stop

    with pytest.raises(TypeError) as exc_info:
        IncompleteProvider()
    
    assert "Can't instantiate abstract class IncompleteProvider" in str(exc_info.value)
    
    # Check that it specifically complains about missing methods (or some subset)
    assert "detect" in str(exc_info.value)
    assert "execute" in str(exc_info.value)
