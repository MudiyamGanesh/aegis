import pytest
from typing import Any

from app.domain.resource import Resource
from app.providers.base import BaseProvider
from app.providers.registry import (
    ProviderRegistry,
    DuplicateProviderRegistrationError,
    UnknownProviderError,
    InvalidProviderImplementationError
)


class ValidTestProvider(BaseProvider):
    """A minimal valid concrete implementation for testing the registry."""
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


class AnotherValidTestProvider(ValidTestProvider):
    """Another valid provider to test multiple registrations."""
    pass


def test_register_and_retrieve_valid_provider():
    registry = ProviderRegistry()
    registry.register("test_provider", ValidTestProvider)
    
    retrieved_provider = registry.get("test_provider")
    assert retrieved_provider is ValidTestProvider


def test_unknown_provider_raises_error():
    registry = ProviderRegistry()
    
    with pytest.raises(UnknownProviderError) as exc_info:
        registry.get("unknown_provider")
    assert "unknown_provider" in str(exc_info.value)


def test_duplicate_registration_raises_error():
    registry = ProviderRegistry()
    registry.register("test_provider", ValidTestProvider)
    
    with pytest.raises(DuplicateProviderRegistrationError) as exc_info:
        registry.register("test_provider", AnotherValidTestProvider)
    assert "test_provider" in str(exc_info.value)


def test_invalid_provider_implementation_raises_error():
    registry = ProviderRegistry()
    
    class InvalidProvider:
        # Doesn't subclass BaseProvider
        pass

    with pytest.raises(InvalidProviderImplementationError) as exc_info:
        registry.register("bad_provider", InvalidProvider)
    assert "InvalidProvider" in str(exc_info.value)


def test_multiple_providers_registered_independently():
    registry = ProviderRegistry()
    registry.register("provider_one", ValidTestProvider)
    registry.register("provider_two", AnotherValidTestProvider)
    
    assert registry.get("provider_one") is ValidTestProvider
    assert registry.get("provider_two") is AnotherValidTestProvider
