from typing import Callable, Awaitable, Dict, Optional
from app.providers.registry import ProviderRegistry
from app.providers.resolver import ProviderResolver
from app.state.detector import ResourceDetector
from app.state.verifier import ResourceVerifier
from app.execution.planner import ExecutionPlanner
from app.execution.orchestrator import ExecutionOrchestrator
from app.providers.local_file import LocalFileProvider
from app.providers.generic_application import GenericApplicationProvider
from app.providers.command import CommandProvider
from app.providers.browser import BrowserProvider
from app.providers.packaged_application import PackagedApplicationProvider

# Global Registry
provider_registry = ProviderRegistry()
provider_registry.register("local_file", LocalFileProvider)
provider_registry.register("generic_application", GenericApplicationProvider)
provider_registry.register("command", CommandProvider)
provider_registry.register("browser", BrowserProvider)
provider_registry.register("packaged_application", PackagedApplicationProvider)

provider_resolver = ProviderResolver(provider_registry)
resource_detector = ResourceDetector(provider_resolver)
resource_verifier = ResourceVerifier(resource_detector)
execution_planner = ExecutionPlanner()

def get_orchestrator(event_callback: Optional[Callable[[Dict], Awaitable[None]]] = None) -> ExecutionOrchestrator:
    return ExecutionOrchestrator(
        planner=execution_planner,
        resolver=provider_resolver,
        detector=resource_detector,
        verifier=resource_verifier,
        event_callback=event_callback
    )
