import asyncio
from enum import Enum
from dataclasses import dataclass
import time
from typing import Dict, Callable, Awaitable, Optional
from uuid import UUID

from app.domain.workspace import Workspace
from app.domain.resource import Resource
from app.execution.planner import ExecutionPlanner
from app.providers.resolver import ProviderResolver
from app.state.detector import ResourceDetector
from app.state.reconciler import StateReconciler
from app.state.verifier import ResourceVerifier
from app.execution.retry import RetryEvaluator


class ResourceExecutionStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class ResourceExecutionResult:
    resource_id: UUID
    resource_name: str
    status: ResourceExecutionStatus
    required: bool
    message: str
    elapsed_seconds: float


class WorkspaceExecutionStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"


@dataclass(frozen=True)
class WorkspaceExecutionResult:
    workspace_name: str
    status: WorkspaceExecutionStatus
    resource_results: Dict[UUID, ResourceExecutionResult]


class ExecutionOrchestrator:
    """
    Coordinates the end-to-end execution of a Workspace.
    
    Consumes the ExecutionPlanner to order resources, and orchestrates the
    provider, detector, reconciler, and verifier for each resource.
    """
    
    def __init__(
        self,
        planner: ExecutionPlanner,
        resolver: ProviderResolver,
        detector: ResourceDetector,
        verifier: ResourceVerifier,
        sleep_fn: Callable[[float], Awaitable[None]] = asyncio.sleep,
        time_fn: Callable[[], float] = time.monotonic,
        event_callback: Optional[Callable[[Dict], Awaitable[None]]] = None
    ):
        self._planner = planner
        self._resolver = resolver
        self._detector = detector
        self._verifier = verifier
        self._sleep_fn = sleep_fn
        self._time_fn = time_fn
        self._event_callback = event_callback

    async def _emit_event(self, event_type: str, data: Dict):
        if self._event_callback:
            await self._event_callback({
                "type": event_type,
                "timestamp": self._time_fn(),
                "data": data
            })

    async def orchestrate(self, workspace: Workspace) -> WorkspaceExecutionResult:
        """
        Executes a validated workspace.
        
        Args:
            workspace: The Workspace to execute.
            
        Returns:
            A WorkspaceExecutionResult summarizing the status of all resources.
        """
        plan = self._planner.plan(workspace)
        results: Dict[UUID, ResourceExecutionResult] = {}
        workspace_failed = False
        failed_resource_ids: set[UUID] = set()
        prereqs_by_resource: Dict[UUID, set[UUID]] = {}
        for dep in getattr(workspace, "dependencies", []):
            prereqs_by_resource.setdefault(dep.dependent_id, set()).add(dep.prerequisite_id)

        await self._emit_event("WORKSPACE_STARTING", {"workspace_name": workspace.name})

        for step in plan.steps:
            resource = step.resource
            failed_prereqs = prereqs_by_resource.get(resource.id, set()) & failed_resource_ids

            if failed_prereqs:
                skip_msg = "Skipped due to failed prerequisite dependency."
                results[resource.id] = ResourceExecutionResult(
                    resource_id=resource.id,
                    resource_name=resource.name,
                    status=ResourceExecutionStatus.SKIPPED,
                    required=resource.required,
                    message=skip_msg,
                    elapsed_seconds=0.0
                )
                await self._emit_event("RESOURCE_SKIPPED", {
                    "resource_id": str(resource.id),
                    "resource_name": resource.name,
                    "reason": skip_msg
                })
                failed_resource_ids.add(resource.id)
                if resource.required:
                    workspace_failed = True
                continue

            result = await self._orchestrate_resource(resource)
            results[resource.id] = result

            if result.status == ResourceExecutionStatus.FAILED:
                failed_resource_ids.add(resource.id)
                if resource.required:
                    workspace_failed = True

        final_status = WorkspaceExecutionStatus.FAILED if workspace_failed else WorkspaceExecutionStatus.SUCCESS
        
        await self._emit_event(
            "WORKSPACE_FAILED" if workspace_failed else "WORKSPACE_READY",
            {"workspace_name": workspace.name, "status": final_status.value}
        )
        
        return WorkspaceExecutionResult(
            workspace_name=workspace.name,
            status=final_status,
            resource_results=results
        )

    async def _orchestrate_resource(self, resource: Resource) -> ResourceExecutionResult:
        start_time = self._time_fn()
        attempt_count = 0
        
        try:
            # 1. Resolve provider
            provider_class = self._resolver.resolve(resource)
            provider = provider_class()
            
            # 2. Validate
            await provider.validate(resource)
            await self._emit_event("RESOURCE_STARTING", {"resource_id": str(resource.id), "resource_name": resource.name})
            
            # 3. Detect current state
            await self._emit_event("RESOURCE_DETECTING", {"resource_id": str(resource.id), "resource_name": resource.name})
            current_state = await self._detector.detect_state(resource)
            context_state = await self._detector.detect_context_state(resource)
            
            # 4. Produce reconciliation decision
            recon = StateReconciler.decide(
                current=current_state,
                desired=resource.desired_state,
                context_state=context_state,
                resource=resource
            )
            
            # 5. Execute provider action ONCE if required and safe
            if recon.needs_action:
                if recon.can_execute:
                    await self._emit_event("RESOURCE_EXECUTING", {"resource_id": str(resource.id), "resource_name": resource.name})
                    await provider.execute(resource)
                else:
                    reason = recon.reason or "Context runtime identity is unverified/unknown; execution blocked for safety."
                    await self._emit_event("RESOURCE_EXECUTION_BLOCKED", {
                        "resource_id": str(resource.id),
                        "resource_name": resource.name,
                        "reason": reason
                    })
                    await self._emit_event("RESOURCE_FAILED", {
                        "resource_id": str(resource.id),
                        "resource_name": resource.name,
                        "reason": reason
                    })
                    return ResourceExecutionResult(
                        resource_id=resource.id,
                        resource_name=resource.name,
                        status=ResourceExecutionStatus.FAILED,
                        required=resource.required,
                        message=f"Execution blocked: {reason}",
                        elapsed_seconds=self._time_fn() - start_time
                    )
            else:
                await self._emit_event("RESOURCE_SKIPPED_EXECUTION", {
                    "resource_id": str(resource.id),
                    "resource_name": resource.name,
                    "reason": recon.reason or "Already satisfied"
                })
            
            # 6. Verification polling loop
            while True:
                await self._emit_event("RESOURCE_VERIFYING", {"resource_id": str(resource.id), "resource_name": resource.name})
                ver_res = await self._verifier.verify(resource)
                if ver_res.is_verified:
                    await self._emit_event("RESOURCE_READY", {"resource_id": str(resource.id), "resource_name": resource.name})
                    return ResourceExecutionResult(
                        resource_id=resource.id,
                        resource_name=resource.name,
                        status=ResourceExecutionStatus.SUCCESS,
                        required=resource.required,
                        message="Execution succeeded and verified.",
                        elapsed_seconds=self._time_fn() - start_time
                    )
                    
                # 8. Attempt retry logic if verification failed
                attempt_count += 1
                elapsed = self._time_fn() - start_time
                decision = RetryEvaluator.evaluate(attempt_count, elapsed, resource.retry_policy)
                
                if not decision.can_retry:
                    await self._emit_event("RESOURCE_FAILED", {"resource_id": str(resource.id), "resource_name": resource.name, "reason": decision.message})
                    return ResourceExecutionResult(
                        resource_id=resource.id,
                        resource_name=resource.name,
                        status=ResourceExecutionStatus.FAILED,
                        required=resource.required,
                        message=f"Verification failed. {decision.message}",
                        elapsed_seconds=self._time_fn() - start_time
                    )
                    
                # Small wait before retrying verification
                await self._sleep_fn(1.0)
                
        except Exception as e:
            await self._emit_event("RESOURCE_FAILED", {"resource_id": str(resource.id), "resource_name": resource.name, "reason": str(e)})
            return ResourceExecutionResult(
                resource_id=resource.id,
                resource_name=resource.name,
                status=ResourceExecutionStatus.FAILED,
                required=resource.required,
                message=f"Execution error: {str(e)}",
                elapsed_seconds=self._time_fn() - start_time
            )
