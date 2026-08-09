# Aegis 2.0 – State and Reconciliation Model

## 1. Purpose

This document defines how Aegis 2.0 determines the current state of developer resources and reconciles that state with the desired workspace configuration.

The state and reconciliation model is the core mechanism that allows Aegis to behave as a workspace orchestrator rather than a simple application launcher.

Aegis shall not blindly execute every configured action whenever a workspace is started. Instead, it shall first determine what is already available, compare the observed state with the desired state, and perform only the operations required to reach the desired state.

This model must support different resource types, including applications, projects, terminals, browsers, Android emulators, virtual machines, SSH hosts, services, files, directories, and future resource providers.

---

## 2. Core Principle

The fundamental principle is:

```text
Desired State
      |
      v
Current State Detection
      |
      v
State Comparison
      |
      v
Reconciliation Decision
      |
      v
Required Action
      |
      v
State Verification
      |
      v
Resource Ready
```

Aegis therefore treats workspace initialization as a state reconciliation process.

The objective is not:

```text
"Execute all configured actions."
```

The objective is:

```text
"Make the actual environment match the developer's desired workspace state."
```

---

## 3. Desired State and Current State

Every resource has two important state representations.

### Desired State

The desired state comes from the workspace definition.

Example:

```yaml
desired_state: running
```

### Current State

The current state is determined by the appropriate resource provider.

For example:

```text
VirtualBox Provider
        |
        v
VM_RUNNING
```

The two states are then compared.

```text
Desired State: running
Current State: running

        |
        v

READY
```

Or:

```text
Desired State: running
Current State: powered_off

        |
        v

REQUIRES_ACTION
```

---

## 4. State Model

Aegis shall use a normalized lifecycle state model at the orchestration layer.

The initial normalized states are:

```text
UNKNOWN
NOT_READY
STARTING
WAITING
READY
FAILED
SKIPPED
STOPPED
```

Resource providers may use more detailed internal states.

For example, VirtualBox may report:

```text
VM_POWERED_OFF
VM_RUNNING
VM_STARTING
VM_PAUSED
VM_NOT_FOUND
```

The provider maps those states into the normalized Aegis state model.

---

## 5. State Normalization

Resource-specific state must not leak unnecessarily into the orchestration layer.

Example:

```text
VirtualBox:
VM_POWERED_OFF
        |
        v
NOT_READY
```

Another provider may report:

```text
Android Emulator:
offline
        |
        v
NOT_READY
```

Another may report:

```text
SSH:
connection refused
        |
        v
NOT_READY
```

The orchestration engine therefore operates on normalized states while resource providers retain resource-specific knowledge.

---

## 6. Resource State Lifecycle

A typical resource lifecycle is:

```text
UNKNOWN
   |
   v
DETECTING
   |
   +------> READY
   |
   +------> NOT_READY
               |
               v
           STARTING
               |
               v
            WAITING
               |
               v
          VERIFYING
               |
          +----+----+
          |         |
          v         v
        READY     FAILED
```

A resource may also be skipped:

```text
Current State
      |
      v
Already Satisfies Desired State
      |
      v
SKIPPED
      |
      v
READY
```

`SKIPPED` indicates that no state-changing operation was necessary.

---

## 7. Detection Phase

Before executing a resource operation, Aegis shall determine its current state whenever the provider supports reliable detection.

The detection process is:

```text
Resource
   |
   v
Resource Provider
   |
   v
State Detector
   |
   v
Observed State
```

For example:

```text
VS Code Project
      |
      v
Window Detection
      |
      v
Project Window Found
      |
      v
READY
```

Another example:

```text
Ubuntu VM
      |
      v
VBoxManage
      |
      v
VM_RUNNING
      |
      v
READY
```

---

## 8. Detection Reliability

Not every resource can be detected with the same level of precision.

Aegis shall distinguish between:

```text
DETECTED
NOT_DETECTED
UNKNOWN
```

A reliable detector may return:

```text
READY
```

An unavailable detector should not falsely claim that the resource is ready.

For example, if Windows Terminal does not expose reliable tab-directory information, Aegis should not assume that a terminal is already open at a particular directory.

Instead, the provider may return:

```text
UNKNOWN
```

and apply a safe fallback strategy.

---

## 9. Detection Result

A state detector should conceptually return a structured result.

Example:

```json
{
  "state": "ready",
  "confidence": "high",
  "message": "Aegis project is already open in Visual Studio Code"
}
```

Another result may be:

```json
{
  "state": "unknown",
  "confidence": "low",
  "message": "Windows Terminal tab directory could not be determined reliably"
}
```

The exact internal representation shall be implemented in the backend domain model.

---

## 10. Confidence

The state model may include a confidence level:

```text
HIGH
MEDIUM
LOW
```

High-confidence detection is preferred for state-aware execution.

Examples:

```text
VirtualBox VM state
        -> HIGH

SSH TCP connectivity
        -> HIGH

VS Code project window
        -> HIGH

Windows Terminal tab directory
        -> LOW / UNKNOWN
```

Low-confidence detection shall not be used to make destructive decisions.

---

## 11. Reconciliation

Reconciliation compares the desired state with the observed state and determines what should happen next.

The conceptual process is:

```text
Desired State
      |
      +------------------+
      |                  |
      v                  v
Current State       Resource Rules
      |                  |
      +--------+---------+
               |
               v
        Reconciliation
               |
       +-------+-------+
       |       |       |
       v       v       v
     SKIP    START   FAIL
```

The reconciliation engine should be deterministic.

Given the same desired state, observed state, and resource configuration, it should produce the same decision.

---

## 12. Reconciliation Decisions

The initial reconciliation decisions are:

```text
READY
START
WAIT
VERIFY
SKIP
FAIL
```

Examples:

```text
Desired: running
Current: running
Decision: SKIP
```

```text
Desired: running
Current: stopped
Decision: START
```

```text
Desired: reachable
Current: connecting
Decision: WAIT
```

```text
Desired: ready
Current: unknown
Decision: VERIFY or SAFE_FALLBACK
```

```text
Desired: running
Current: unavailable
Decision: FAIL
```

---

## 13. Idempotency

Workspace initialization should be idempotent wherever the underlying resource permits it.

Starting a workspace multiple times should not unnecessarily create duplicate applications, processes, terminals, VMs, or other resources.

The intended behavior is:

```text
First Start
    |
    v
Resources Not Ready
    |
    v
Start Required Resources
```

A subsequent start should perform:

```text
Second Start
    |
    v
Detect Existing Resources
    |
    v
Skip Already Ready Resources
```

The result should remain:

```text
Workspace Ready
```

This property is essential for a workspace launcher that may be used repeatedly throughout the day.

---

## 14. Example: VS Code

Consider the following resource:

```yaml
- id: aegis_project
  type: project
  desired_state: open

  configuration:
    editor: vscode
    path: E:/wrkspc/Aegis
```

If the project is already open:

```text
Detect
  |
  v
Aegis Project Open
  |
  v
READY
  |
  v
SKIP
```

No new VS Code instance should be launched unnecessarily.

If another project is open:

```text
Detect
  |
  v
Aegis Project Not Open
  |
  v
START
  |
  v
Open Aegis Project
  |
  v
VERIFY
  |
  v
READY
```

The resource provider is responsible for determining how project state is detected.

---

## 15. Example: Virtual Machine

Consider:

```yaml
- id: ubuntu_vm
  type: virtual_machine
  desired_state: running

  configuration:
    provider: virtualbox
    machine_name: Ubuntu 26.0.4
```

If the VM is already running:

```text
Detect VM
    |
    v
VM_RUNNING
    |
    v
READY
    |
    v
SKIP
```

If the VM is powered off:

```text
Detect VM
    |
    v
VM_POWERED_OFF
    |
    v
START
    |
    v
VirtualBox Start
    |
    v
WAIT
    |
    v
VM_RUNNING
    |
    v
READY
```

Aegis should not wait for an arbitrary fixed duration when the provider can observe actual readiness.

---

## 16. Readiness vs Process Existence

A process being present does not necessarily mean that a resource is ready.

For example:

```text
Android Emulator Process
        |
        v
Process Exists
```

does not necessarily mean:

```text
Android Device Ready
```

Similarly:

```text
VirtualBox Process
        |
        v
VM Window Exists
```

does not necessarily mean:

```text
Ubuntu SSH Ready
```

Therefore, readiness conditions shall be defined according to the actual resource requirement.

---

## 17. Multi-Stage Readiness

Some resources require multiple readiness stages.

For example, an Ubuntu development VM may require:

```text
VM Process
    |
    v
VM Running
    |
    v
Operating System Booted
    |
    v
Network Available
    |
    v
SSH Available
    |
    v
Workspace Ready
```

Aegis shall support such chains through resource dependencies and readiness conditions.

The VM itself may become ready at:

```text
VM_RUNNING
```

while the SSH resource becomes ready later:

```text
SSH_REACHABLE
```

This distinction prevents the engine from incorrectly treating the entire environment as ready when only one layer is available.

---

## 18. Resource Dependencies and State

Dependencies influence reconciliation order.

Example:

```text
Ubuntu VM
    |
    v
SSH Host
```

If the VM is not running:

```text
VM:
NOT_READY

SSH:
WAITING_FOR_DEPENDENCY
```

Aegis should start the VM before attempting SSH verification.

After the VM becomes ready:

```text
VM:
READY

SSH:
DETECTING
```

This produces a deterministic dependency-aware execution flow.

---

## 19. Dependency State

A resource may have one of the following dependency conditions:

```text
DEPENDENCIES_READY
DEPENDENCIES_NOT_READY
DEPENDENCY_FAILED
```

A resource shall not normally begin execution while a required dependency is failed.

For example:

```text
Android Studio
       |
       v
Android Project
       |
       v
Application Test
```

If Android Studio cannot start, the dependent project should not continue as though the editor were available.

---

## 20. Parallel Reconciliation

Independent resources may be reconciled in parallel when there is no dependency relationship.

Example:

```text
Workspace
   |
   +----> VS Code
   |
   +----> GitHub
   |
   +----> Terminal
   |
   +----> Android Emulator
```

These resources may potentially be processed concurrently.

However, concurrency shall only be introduced when it does not create race conditions or interfere with resource providers.

Dependencies must always take precedence over parallel execution.

---

## 21. Sequential Execution

Some workspace operations must remain sequential.

Example:

```text
Start VM
   |
   v
Wait for VM
   |
   v
Verify SSH
   |
   v
Open Remote Project
```

The dependency graph determines whether operations can safely execute concurrently.

The execution engine shall therefore operate on a dependency graph rather than assuming that all resources are independent.

---

## 22. Reconciliation Loop

A resource that requires asynchronous startup may use a reconciliation loop.

The general model is:

```text
Detect
  |
  v
Not Ready
  |
  v
Start
  |
  v
Wait
  |
  v
Detect Again
  |
  +----> Ready
  |
  +----> Not Ready
             |
             v
          Wait Again
```

The loop continues until:

```text
READY
```

or:

```text
TIMEOUT
```

or:

```text
FAILED
```

---

## 23. Adaptive Polling

Aegis should prefer state-based polling over fixed delays.

Poor approach:

```text
Start VM
   |
   v
Wait exactly 180 seconds
   |
   v
Try SSH
```

Preferred approach:

```text
Start VM
   |
   v
Check State
   |
   v
Wait 5 seconds
   |
   v
Check State
   |
   v
Wait 5 seconds
   |
   v
SSH Ready
```

This allows fast machines to continue immediately while slower machines receive additional time.

---

## 24. Timeout Handling

Every asynchronous readiness operation should have a bounded timeout.

Example:

```yaml
readiness:
  timeout: 240
  retry_interval: 5
```

If the resource does not reach its desired state within the configured timeout:

```text
WAITING
   |
   v
TIMEOUT
   |
   v
FAILED
```

The failure should include useful diagnostic information.

Example:

```text
Resource 'ubuntu_ssh' failed to become ready.

Host:
10.25.96.234:22

Attempts:
48

Elapsed:
240 seconds

Last observed state:
Connection refused
```

---

## 25. Safe Fallbacks

When exact state detection is impossible, the resource provider may use a safe fallback.

For example:

```text
Terminal directory state:
UNKNOWN
        |
        v
Launch terminal at requested directory
```

The fallback should be:

- Non-destructive.
- Predictable.
- Documented.
- Resource-specific.
- Compatible with repeated workspace initialization.

A fallback must not claim that the resource was already ready when its state could not be verified.

---

## 26. Unknown State

`UNKNOWN` is an important state.

It means that Aegis cannot reliably determine whether the resource satisfies the desired state.

It does not mean:

```text
NOT_READY
```

and it does not mean:

```text
READY
```

The reconciliation engine shall apply resource-specific policies to unknown states.

Possible policies include:

```text
SAFE_FALLBACK
VERIFY
RETRY
FAIL
```

The policy should be selected according to the consequences of taking the action.

---

## 27. Destructive Operations

State uncertainty must never trigger destructive operations automatically.

For example, if Aegis cannot determine whether a developer's terminal exists, it should not terminate all terminals and recreate one.

Similarly, if an application state cannot be determined, Aegis should not kill the process merely to guarantee a clean launch.

The preferred strategy is:

```text
Unknown
   |
   v
Non-Destructive Recovery
```

rather than:

```text
Unknown
   |
   v
Force Reset
```

---

## 28. Verification After Action

Every state-changing operation should be followed by verification whenever practical.

Example:

```text
Launch VS Code
      |
      v
Wait
      |
      v
Detect VS Code Project
      |
      v
READY
```

Another example:

```text
Start Android Emulator
      |
      v
Wait
      |
      v
Check ADB
      |
      v
Device Ready
```

An action returning successfully does not necessarily mean that the resource has reached its desired state.

---

## 29. Action Success vs Resource Readiness

These concepts must remain separate.

Example:

```text
VBoxManage startvm
        |
        v
Command Successful
```

does not necessarily mean:

```text
Ubuntu Ready
```

Similarly:

```text
Code.exe launched
        |
        v
Process Started
```

does not necessarily mean:

```text
Project Open
```

The action result indicates that an operation was performed successfully.

The readiness result indicates that the desired resource state was achieved.

---

## 30. Workspace Readiness

A workspace is considered ready only when all required resources have reached their required states.

Example:

```text
Workspace
   |
   +---- VS Code        READY
   |
   +---- Terminal       READY
   |
   +---- Ubuntu VM      READY
   |
   +---- SSH            READY
   |
   +---- GitHub         READY
   |
   v
WORKSPACE READY
```

If a required resource fails:

```text
Workspace
   |
   +---- VS Code        READY
   |
   +---- Ubuntu VM      READY
   |
   +---- SSH            FAILED
   |
   v
WORKSPACE NOT READY
```

Optional resource failures may produce a partial-ready state according to workspace policy.

---

## 31. Partial Readiness

A workspace may contain optional resources.

Example:

```text
VS Code       READY
Terminal      READY
GitHub        FAILED
```

If GitHub is optional, the workspace may become:

```text
PARTIALLY_READY
```

The UI should communicate the distinction clearly.

A workspace should not be displayed as fully ready when a required resource has failed.

---

## 32. Workspace Reconciliation

The workspace-level reconciliation process is:

```text
Load Workspace
      |
      v
Validate Definition
      |
      v
Build Dependency Graph
      |
      v
Detect Resource States
      |
      v
Compare With Desired States
      |
      v
Build Reconciliation Plan
      |
      v
Execute Required Operations
      |
      v
Verify Resource States
      |
      v
Evaluate Workspace State
```

This process replaces the simpler model of executing a fixed list of actions.

---

## 33. Reconciliation Plan

The reconciliation engine should produce a plan before execution.

Example:

```text
Workspace: DevOps

1. VS Code
   Current: READY
   Desired: RUNNING
   Decision: SKIP

2. Aegis Project
   Current: NOT_READY
   Desired: OPEN
   Decision: OPEN

3. Terminal
   Current: UNKNOWN
   Desired: AVAILABLE
   Decision: SAFE_FALLBACK

4. Ubuntu VM
   Current: RUNNING
   Desired: RUNNING
   Decision: SKIP

5. Ubuntu SSH
   Current: NOT_READY
   Desired: REACHABLE
   Decision: WAIT_AND_VERIFY

6. GitHub
   Current: UNKNOWN
   Desired: OPEN
   Decision: OPEN
```

The plan provides a clear explanation of why each operation is performed.

---

## 34. State Transition Events

State transitions shall be observable by the UI.

Examples include:

```text
resource.detecting
resource.ready
resource.starting
resource.waiting
resource.verifying
resource.failed
resource.skipped
```

A typical resource event sequence is:

```text
DETECTING
    |
    v
STARTING
    |
    v
WAITING
    |
    v
VERIFYING
    |
    v
READY
```

The Flutter interface can use these events to display progress indicators, icons, timers, and status messages.

---

## 35. State History

A Workspace Run may maintain an execution history for each resource.

Example:

```text
Resource: Ubuntu SSH

10:30:00  DETECTING
10:30:00  NOT_READY
10:30:00  WAITING
10:30:05  WAITING
10:30:10  WAITING
10:30:15  READY
```

State history should primarily exist for the lifetime of the Workspace Run unless persistent history is explicitly introduced later.

Persistent history shall not be required for normal workspace operation.

---

## 36. Reconciliation and User Intent

Aegis must preserve the developer's control over the environment.

The workspace definition expresses desired workspace state, but Aegis should not continuously modify the machine after initialization unless an explicit monitoring mode is enabled.

For example:

```text
Workspace Started
      |
      v
Resources Ready
      |
      v
Aegis Stops Reconciliation
```

If the developer later closes VS Code manually, Aegis should not automatically reopen it unless the developer has enabled a persistent workspace-monitoring feature.

This distinction separates:

```text
Workspace Initialization
```

from:

```text
Continuous Environment Enforcement
```

---

## 37. Manual Changes

Developers may manually modify resource state after workspace initialization.

Examples:

```text
Close VS Code
Stop VM
Close Browser
Disconnect SSH
Stop Emulator
```

These changes are not automatically considered errors.

They become relevant only when another workspace initialization or explicit reconciliation operation is requested.

This prevents Aegis from fighting the developer's normal workflow.

---

## 38. State Detection During Workspace Startup

When the developer selects a workspace, the system should first perform detection.

The intended sequence is:

```text
Workspace Selected
       |
       v
Load Definition
       |
       v
Validate
       |
       v
Detect Current State
       |
       v
Reconcile
       |
       v
Execute Required Operations
       |
       v
Verify
       |
       v
Workspace Ready
```

The detection phase should happen before unnecessary resources are launched.

---

## 39. State Detection and Performance

State detection should be lightweight enough to avoid making workspace initialization unnecessarily slow.

For example:

```text
Process Check
    -> milliseconds

Window Check
    -> milliseconds

VirtualBox State Check
    -> milliseconds

SSH Check
    -> network-dependent
```

The system should avoid expensive detection operations unless the resource requires them.

Detection should also be performed only for resources included in the selected workspace.

---

## 40. Provider Responsibilities

Each resource provider is responsible for:

1. Detecting the resource's current state.
2. Mapping provider-specific states to normalized states.
3. Determining whether the desired state can be achieved.
4. Executing resource-specific operations.
5. Reporting progress.
6. Verifying resulting state.
7. Reporting meaningful errors.
8. Defining safe fallback behavior when exact detection is unavailable.

The orchestration engine should not contain provider-specific operating-system logic.

---

## 41. Reconciliation Engine Responsibilities

The reconciliation engine is responsible for:

1. Receiving desired resource states.
2. Receiving observed resource states.
3. Evaluating dependencies.
4. Determining required actions.
5. Building an execution plan.
6. Respecting resource ordering.
7. Supporting parallel execution where safe.
8. Managing retries and timeouts.
9. Tracking state transitions.
10. Determining workspace readiness.

The reconciliation engine should not directly execute operating-system commands.

---

## 42. Example: Complete DevOps Reconciliation

A DevOps workspace may produce:

```text
Workspace Selected
        |
        v
Detect Resources
        |
        +---- VS Code Project ------ READY
        |
        +---- Terminal ------------- UNKNOWN
        |
        +---- Ubuntu VM ------------ RUNNING
        |
        +---- Ubuntu SSH ----------- NOT_READY
        |
        +---- GitHub --------------- UNKNOWN
        |
        v
Build Reconciliation Plan
        |
        +---- VS Code Project ------ SKIP
        |
        +---- Terminal ------------- SAFE FALLBACK
        |
        +---- Ubuntu VM ------------ SKIP
        |
        +---- Ubuntu SSH ----------- WAIT / VERIFY
        |
        +---- GitHub --------------- OPEN
        |
        v
Execute
        |
        v
Verify
        |
        v
Workspace Ready
```

This model ensures that already-ready resources are not unnecessarily recreated.

---

## 43. Failure and Recovery

If a resource fails, the reconciliation engine shall determine whether recovery is possible.

Example:

```text
Start VM
   |
   v
VM Running
   |
   v
SSH Failed
   |
   v
Retry SSH
   |
   +----> READY
   |
   +----> TIMEOUT
```

If the failure is recoverable:

```text
FAILED
   |
   v
RECOVERY
   |
   v
RETRY
```

If the failure is permanent:

```text
FAILED
   |
   v
Workspace Not Ready
```

Recovery behavior shall be resource-specific and must not blindly retry permanent configuration errors.

---

## 44. State Model and User Interface

The state model directly drives the Flutter progress interface.

Example:

```text
[✓] Visual Studio Code
[✓] Aegis Project
[⟳] Ubuntu VM
[⟳] SSH Connectivity
[ ] GitHub
```

The UI should distinguish:

```text
READY
STARTING
WAITING
VERIFYING
FAILED
SKIPPED
```

The backend remains authoritative for these states.

Flutter only renders the state received from the backend.

---

## 45. State Model and Logging

State transitions shall also be recorded in backend logs.

Example:

```text
2026-08-09 10:30:00 [INFO] Resource 'ubuntu_vm' state: RUNNING
2026-08-09 10:30:00 [INFO] Resource 'ubuntu_vm' decision: SKIP
2026-08-09 10:30:00 [INFO] Resource 'ubuntu_ssh' state: NOT_READY
2026-08-09 10:30:00 [INFO] Resource 'ubuntu_ssh' decision: WAIT
2026-08-09 10:30:15 [INFO] Resource 'ubuntu_ssh' state: READY
```

Logs should provide enough information to understand why an operation occurred without exposing sensitive credentials.

---

## 46. State and Persistence

Current resource state should primarily be detected from the actual host environment rather than trusted from previously stored application state.

For example, Aegis should not assume:

```text
Last Run:
Ubuntu VM = RUNNING
```

means:

```text
Current:
Ubuntu VM = RUNNING
```

The current host environment is authoritative.

Stored state may be used for:

```text
History
Analytics
UI restoration
Diagnostics
```

but not as the sole source of truth for resource readiness.

---

## 47. State Source of Truth

The hierarchy of authority is:

```text
Actual Host Environment
          |
          v
Resource Provider
          |
          v
Normalized Resource State
          |
          v
Reconciliation Engine
          |
          v
Workspace Run State
          |
          v
Flutter UI
```

The Flutter UI shall never be treated as the source of truth for resource state.

---

## 48. Architectural Invariants

The following rules shall remain valid throughout Aegis 2.0 development:

1. Desired state comes from the workspace definition.
2. Current state comes from resource providers.
3. Resource providers normalize provider-specific states.
4. Reconciliation compares desired and observed states.
5. Workspace initialization shall be idempotent whenever practical.
6. Already-ready resources shall not be unnecessarily recreated.
7. Readiness shall be verified rather than inferred solely from action success.
8. Long-running resources shall use adaptive readiness checks where possible.
9. Timeouts shall prevent indefinite waiting.
10. Unknown state shall not be treated as ready.
11. Unknown state shall not automatically trigger destructive recovery.
12. Dependencies shall determine safe execution order.
13. Independent resources may be processed concurrently when safe.
14. Manual developer changes shall not automatically trigger continuous enforcement.
15. The actual host environment remains the authoritative source of current state.
16. Flutter shall display backend state rather than independently determining resource state.

---

## 49. Final State and Reconciliation Model

The complete Aegis 2.0 state model is summarized as:

```text
                  WORKSPACE DEFINITION
                         |
                         v
                   DESIRED STATE
                         |
                         |
                         v
                  STATE DETECTION
                         |
                         v
                   CURRENT STATE
                         |
                         v
                   RECONCILIATION
                         |
              +----------+----------+
              |          |          |
              v          v          v
             SKIP       START      WAIT
              |          |          |
              |          v          |
              |       VERIFY        |
              |          |          |
              +----------+----------+
                         |
                         v
                  RESOURCE READY
                         |
                         v
                WORKSPACE READINESS
                         |
                         v
                  FLUTTER UI STATE
```

The fundamental Aegis 2.0 state principle is:

```text
Aegis does not ask:

"What actions should be executed?"

Aegis asks:

"What state does the developer want?"

Then:

"What state exists now?"

Then:

"What is the safest and smallest set of operations required to reach the desired state?"
```

This state-driven approach allows Aegis to initialize diverse developer environments without assuming that every resource must be started from scratch.