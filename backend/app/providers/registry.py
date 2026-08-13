from typing import Dict, Type
from app.providers.base import BaseProvider


class ProviderRegistryError(Exception):
    """Base exception for provider registry errors."""
    pass


class DuplicateProviderRegistrationError(ProviderRegistryError):
    """Raised when attempting to register a provider type that is already registered."""
    pass


class UnknownProviderError(ProviderRegistryError):
    """Raised when attempting to retrieve an unknown provider type."""
    pass


class InvalidProviderImplementationError(ProviderRegistryError):
    """Raised when attempting to register a class that does not implement BaseProvider."""
    pass


class ProviderRegistry:
    """
    Central registry for Aegis resource providers.
    
    This registry maps provider types (e.g., 'virtualbox', 'subprocess') to their
    respective BaseProvider implementations, allowing the execution engine to 
    dynamically resolve providers without conditional logic.
    """
    
    def __init__(self):
        self._providers: Dict[str, Type[BaseProvider]] = {}
        
    def register(self, provider_type: str, provider_class: Type[BaseProvider]) -> None:
        """
        Registers a provider class for a specific provider type.
        
        Args:
            provider_type: A string identifier for the provider (e.g., 'virtualbox').
            provider_class: A class that implements the BaseProvider contract.
            
        Raises:
            DuplicateProviderRegistrationError: If the provider_type is already registered.
            InvalidProviderImplementationError: If provider_class is not a subclass of BaseProvider.
        """
        if provider_type in self._providers:
            raise DuplicateProviderRegistrationError(
                f"Provider type '{provider_type}' is already registered."
            )
            
        if not (isinstance(provider_class, type) and issubclass(provider_class, BaseProvider)):
            raise InvalidProviderImplementationError(
                f"Provider class '{getattr(provider_class, '__name__', str(provider_class))}' must be a subclass of BaseProvider."
            )
            
        self._providers[provider_type] = provider_class
        
    def get(self, provider_type: str) -> Type[BaseProvider]:
        """
        Retrieves the provider class for a specific provider type.
        
        Args:
            provider_type: The string identifier for the provider.
            
        Returns:
            The class implementing BaseProvider for the given type.
            
        Raises:
            UnknownProviderError: If the provider_type is not registered.
        """
        if provider_type not in self._providers:
            raise UnknownProviderError(
                f"No provider registered for type '{provider_type}'."
            )
        return self._providers[provider_type]
