from typing import Type
from app.domain.resource import Resource
from app.providers.base import BaseProvider
from app.providers.registry import ProviderRegistry


class ProviderResolver:
    """
    Resolves the appropriate BaseProvider implementation for a given Resource.
    
    This acts as the bridge between the domain Resource definition and the 
    ProviderRegistry, ensuring the execution engine can obtain providers 
    dynamically without containing resource-specific conditional logic.
    """
    
    def __init__(self, registry: ProviderRegistry):
        self._registry = registry
        
    def resolve(self, resource: Resource) -> Type[BaseProvider]:
        """
        Resolves the provider class for the given resource.
        
        Args:
            resource: The domain Resource to resolve.
            
        Returns:
            The registered BaseProvider subclass for this resource's provider_type.
            
        Raises:
            UnknownProviderError: If the resource's provider_type is not registered
                                  in the underlying registry.
        """
        return self._registry.get(resource.provider_type)
