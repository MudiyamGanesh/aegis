from app.domain.resource import Resource
from app.domain.state import CurrentState
from app.providers.resolver import ProviderResolver
from app.providers.registry import UnknownProviderError
import logging

logger = logging.getLogger(__name__)


class StateDetectionError(Exception):
    """Raised when the state detector encounters an error detecting a resource's state."""
    pass


class ResourceDetector:
    """
    Foundational layer for detecting the current state of a Resource.
    
    This layer resolves the appropriate provider and invokes its `detect` method,
    returning a normalized `CurrentState`. It performs no reconciliation or execution.
    """
    
    def __init__(self, resolver: ProviderResolver):
        self._resolver = resolver
        
    async def detect_state(self, resource: Resource) -> CurrentState:
        """
        Determines the current runtime state of the resource.
        
        Args:
            resource: The Resource to detect.
            
        Returns:
            The CurrentState representing the runtime condition of the resource.
            
        Raises:
            StateDetectionError: If detection fails or the provider is unknown/unavailable.
        """
        try:
            provider_class = self._resolver.resolve(resource)
            provider = provider_class()
        except UnknownProviderError as e:
            raise StateDetectionError(f"Cannot detect state for resource '{resource.name}': {str(e)}") from e
        except Exception as e:
            raise StateDetectionError(f"Unexpected error resolving provider for '{resource.name}': {str(e)}") from e
            
        try:
            raw_state = await provider.detect(resource)
            
            if isinstance(raw_state, CurrentState):
                return raw_state
                
            return CurrentState(raw_state)
            
        except ValueError as e:
            raise StateDetectionError(f"Provider returned invalid state '{raw_state}' for resource '{resource.name}'") from e
        except Exception as e:
            raise StateDetectionError(f"Provider detection failed for resource '{resource.name}': {str(e)}") from e

    async def detect_context_state(self, resource: Resource) -> Optional["ContextRuntimeState"]:
        """
        Determines the ContextRuntimeState for context-aware resources.
        Returns None if no Context is configured for the resource.
        """
        from app.domain.runtime_state import ContextRuntimeState

        context = resource.get_context()
        if not context and resource.config.get("project_path"):
            from app.domain.context import Context
            context = Context.from_legacy(resource.config)
            
        if not context:
            return None

        try:
            provider_class = self._resolver.resolve(resource)
            provider = provider_class()
            if hasattr(provider, "detect_context_state") and callable(getattr(provider, "detect_context_state")):
                return await provider.detect_context_state(resource)
        except Exception:
            pass

        # Fallback to direct RuntimeIdentityDetector evaluation if executable is known
        executable = resource.config.get("executable")
        if executable:
            from app.state.runtime_identity import RuntimeIdentityDetector
            detector = RuntimeIdentityDetector()
            return detector.evaluate_runtime_state(executable, context)

        return None

