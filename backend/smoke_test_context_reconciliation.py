import os
import sys
import time
import subprocess
import asyncio
from pathlib import Path
from uuid import uuid4

# Add backend directory to sys.path
backend_dir = Path(__file__).parent.resolve()
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.domain.resource import Resource
from app.domain.state import CurrentState, DesiredState
from app.domain.context import Context
from app.domain.runtime_state import ContextRuntimeStatus
from app.state.reconciler import StateReconciler, ReconciliationAction
from app.providers.generic_application import GenericApplicationProvider


async def run_smoke_test():
    print("=" * 70)
    print("REAL-MACHINE SMOKE TEST: CONTEXT-AWARE RECONCILIATION")
    print("=" * 70)

    # 1. Setup temporary context files
    test_dir = backend_dir / "scratch" / "smoke_contexts"
    test_dir.mkdir(parents=True, exist_ok=True)
    file_a = (test_dir / "context_alpha.txt").resolve()
    file_b = (test_dir / "context_beta.txt").resolve()

    file_a.write_text("Smoke test context Alpha payload", encoding="utf-8")
    file_b.write_text("Smoke test context Beta payload", encoding="utf-8")

    notepad_exe = r"C:\Windows\System32\notepad.exe"
    if not os.path.exists(notepad_exe):
        notepad_exe = "notepad.exe"

    # 2. Configure two distinct Context resources for the same application
    ctx_a = Context.from_path(str(file_a), is_folder=False)
    ctx_b = Context.from_path(str(file_b), is_folder=False)

    res_a = Resource(
        id=uuid4(),
        name="Notepad - Context Alpha",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": notepad_exe},
        context=ctx_a
    )

    res_b = Resource(
        id=uuid4(),
        name="Notepad - Context Beta",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": notepad_exe},
        context=ctx_b
    )

    print(f"Resource A Canonical ID: {ctx_a.canonical_id}")
    print(f"Resource B Canonical ID: {ctx_b.canonical_id}")
    assert ctx_a.canonical_id != ctx_b.canonical_id, "Context identities must not collapse!"
    print("  [OK] Distinct canonical identities verified.")

    provider = GenericApplicationProvider()

    # 3. Baseline: Before launching Notepad, both should report APP_NOT_RUNNING
    print("\n--- PHASE 1: Baseline (Application Not Running) ---")
    state_a_before = await provider.detect_context_state(res_a)
    dec_a_before = StateReconciler.decide(CurrentState.STOPPED, DesiredState.RUNNING, context_state=state_a_before, resource=res_a)
    print(f"Context A Status: {state_a_before.status.value}, Action: {dec_a_before.action.value}")
    assert state_a_before.status == ContextRuntimeStatus.APP_NOT_RUNNING
    assert dec_a_before.action == ReconciliationAction.ACTION_REQUIRED
    print("  [OK] APP_NOT_RUNNING requires action to launch.")

    # 4. Launch Notepad with Context A (file_a)
    print("\n--- PHASE 2: Live Process Execution (Context A Active) ---")
    print(f"Launching {notepad_exe} with {file_a.name}...")
    proc = subprocess.Popen([notepad_exe, str(file_a)])

    try:
        # Give Windows a moment to spawn the process and render window title
        await asyncio.sleep(2.0)

        # 5. Detect and Reconcile Context A
        raw_state_a = await provider.detect(res_a)
        state_a = await provider.detect_context_state(res_a)
        dec_a = StateReconciler.decide(CurrentState(raw_state_a), DesiredState.RUNNING, context_state=state_a, resource=res_a)

        print(f"Context A - Provider State: {raw_state_a}")
        print(f"Context A - Runtime Status: {state_a.status.value}")
        print(f"Context A - Reconcile Action: {dec_a.action.value} (Needs Action: {dec_a.needs_action})")
        print(f"Context A - Reason: {dec_a.reason}")

        assert state_a.status == ContextRuntimeStatus.CONTEXT_MATCH, f"Expected CONTEXT_MATCH for A, got {state_a.status}"
        assert dec_a.action == ReconciliationAction.NO_ACTION_REQUIRED, "Context A must be already satisfied!"
        assert dec_a.needs_action is False
        assert dec_a.is_satisfied is True
        print("  [OK] Context A confirmed satisfied with NO_ACTION_REQUIRED.")

        # 6. Detect and Reconcile Context B (which is NOT the open file)
        raw_state_b = await provider.detect(res_b)
        state_b = await provider.detect_context_state(res_b)
        dec_b = StateReconciler.decide(CurrentState(raw_state_b), DesiredState.RUNNING, context_state=state_b, resource=res_b)

        print(f"\nContext B - Provider State: {raw_state_b}")
        print(f"Context B - Runtime Status: {state_b.status.value}")
        print(f"Context B - Reconcile Action: {dec_b.action.value} (Needs Action: {dec_b.needs_action})")
        print(f"Context B - Reason: {dec_b.reason}")

        assert state_b.status == ContextRuntimeStatus.DIFFERENT_CONTEXT, f"Expected DIFFERENT_CONTEXT for B, got {state_b.status}"
        assert dec_b.action == ReconciliationAction.ACTION_REQUIRED, "Context B must require action to open!"
        assert dec_b.needs_action is True
        assert dec_b.is_satisfied is False
        print("  [OK] Context B confirmed not satisfied with ACTION_REQUIRED.")

        # 7. Verification: A and B are not treated as the same Context
        assert dec_a.action != dec_b.action, "Reconciliation actions for Context A and B must differ!"
        print("\n  [VERIFIED] Context A (active) and Context B (inactive) are NOT treated as the same Context.")

    finally:
        # 8. Clean up process
        print("\n--- PHASE 3: Clean Process Termination ---")
        try:
            proc.terminate()
            proc.wait(timeout=5)
            print("  [OK] Test Notepad process cleanly terminated.")
        except Exception as e:
            print(f"  [WARN] Process cleanup error: {e}")
            try:
                proc.kill()
            except Exception:
                pass

        # Clean up files
        try:
            file_a.unlink(missing_ok=True)
            file_b.unlink(missing_ok=True)
            test_dir.rmdir()
            print("  [OK] Temporary test files removed.")
        except Exception as e:
            print(f"  [WARN] File cleanup error: {e}")

    print("\n" + "=" * 70)
    print("REAL-MACHINE SMOKE TEST PASSED SUCCESSFULLY")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(run_smoke_test())
