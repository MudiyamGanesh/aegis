from fastapi import APIRouter, HTTPException
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

from app.domain.context import Context, ContextType, ContextIdentity, resolve_context_identity
from app.domain.runtime_state import ContextRuntimeState, ContextRuntimeStatus
from app.state.runtime_identity import RuntimeIdentityDetector
from app.storage.registry import app_registry

router = APIRouter(prefix="/context", tags=["context"])


class EvaluateRuntimeStateRequest(BaseModel):
    app_id: Optional[str] = None
    executable_path: Optional[str] = None
    display_name: Optional[str] = None
    context: Optional[Dict[str, Any]] = None


class ContextIdentityResponse(BaseModel):
    canonical_id: str
    context_type: str
    target: Optional[str] = None
    extra: Dict[str, Any] = Field(default_factory=dict)


@router.post("/identity", response_model=ContextIdentityResponse)
async def get_context_identity(context_data: Dict[str, Any]):
    """
    Computes and returns the stable canonical identity for a given Context bundle.
    """
    try:
        ctx = Context(**context_data)
        ident = ctx.identity
        return ContextIdentityResponse(
            canonical_id=ident.canonical_id,
            context_type=ident.context_type.value,
            target=ident.target,
            extra=ident.extra
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid Context configuration: {str(e)}")


@router.post("/runtime-state", response_model=ContextRuntimeState)
async def evaluate_runtime_state(req: EvaluateRuntimeStateRequest):
    """
    Evaluates whether the application's observed runtime state corresponds to the configured Context.
    Returns APP_NOT_RUNNING, CONTEXT_MATCH, DIFFERENT_CONTEXT, or CONTEXT_UNKNOWN.
    """
    app_target = None
    if req.app_id:
        app_target = app_registry.get(req.app_id)
        if not app_target:
            from app.discovery.application import discover_applications
            for d_app in discover_applications():
                if d_app.identity.id == req.app_id:
                    app_target = d_app
                    break

    if not app_target and req.executable_path:
        app_target = {
            "executable_path": req.executable_path,
            "display_name": req.display_name or ""
        }

    if not app_target:
        raise HTTPException(
            status_code=400,
            detail="Must provide valid 'app_id' or 'executable_path' to evaluate runtime state."
        )

    ctx = None
    if req.context:
        try:
            ctx = Context(**req.context)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid context payload: {str(e)}")

    detector = RuntimeIdentityDetector()
    result = detector.evaluate_runtime_state(app_target, ctx)
    return result
