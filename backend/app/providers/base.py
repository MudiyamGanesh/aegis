from abc import ABC, abstractmethod
from typing import Any
from app.domain.resource import Resource


class BaseProvider(ABC):
    """
    BaseProvider establishes the contract for all Aegis 2.0 resource providers.
    
    A provider is responsible for the lifecycle of a specific resource type 
    (e.g., a VirtualBox VM, a subprocess, an editor). 
    
    This contract enforces the architectural requirement that the core engine
    remains ignorant of resource-specific implementation details.
    """

    @abstractmethod
    async def validate(self, resource: Resource) -> None:
        """
        Validates the configuration of the given resource.
        
        Raises an exception if the configuration is invalid, incomplete, 
        or unsupported by this provider.
        """
        pass

    @abstractmethod
    async def detect(self, resource: Resource) -> Any:
        """
        Detects the current state of the resource in the local environment.
        
        Returns a representation of the current state, which the engine
        or provider can use to make reconciliation decisions.
        """
        pass

    @abstractmethod
    async def reconcile(self, resource: Resource, current_state: Any) -> bool:
        """
        Determines whether an action is necessary based on the current state
        and the desired state of the resource.
        
        Returns:
            True if execution is required to reach the desired state.
            False if the resource is already in the desired state (no action needed).
        """
        pass

    @abstractmethod
    async def execute(self, resource: Resource) -> None:
        """
        Executes the necessary actions to transition the resource to its desired state.
        
        Raises an exception if the execution fails.
        """
        pass

    @abstractmethod
    async def verify(self, resource: Resource) -> bool:
        """
        Verifies that the desired state has actually been achieved after execution.
        
        Returns:
            True if the verification is successful.
            False if the resource failed to reach the desired state.
        """
        pass

    @abstractmethod
    async def stop(self, resource: Resource) -> None:
        """
        Stops, terminates, or tears down the resource.
        
        This should be implemented where stopping a resource is supported and meaningful.
        Providers that do not support stopping should still implement this method
        but can safely return or raise a specific exception (e.g. NotImplementedError).
        """
        pass
