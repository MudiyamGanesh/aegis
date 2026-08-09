# Aegis 2.0 – Execution and Dependency Model

## 1. Purpose

This document defines how Aegis 2.0 converts a validated workspace definition into an executable orchestration plan.

The execution model builds upon the state and reconciliation model defined in `17_State_and_Reconciliation_Model.md`. It determines the order in which resources are processed, resolves dependencies, manages parallel execution where safe, handles failures and retries, and reports execution progress to the Flutter client.

The execution engine shall remain independent of individual resource implementations. Resource-specific operations shall be delegated to resource providers, while the execution engine controls orchestration, ordering, lifecycle, and execution state.

---

## 2. Core Execution Principle

Aegis shall execute a workspace based on resource relationships and state rather than a simple fixed sequence of commands.

The fundamental model is:

```text
Workspace Definition
        |
        v
Validation
        |
        v
Dependency Graph
        |
        v
State Detection
        |
        v
Reconciliation
        |
        v
Execution Plan
        |
        v
Resource Execution
        |
        v
Verification
        |
        v
Workspace Ready
```

The execution plan represents what Aegis needs to do to transform the current environment into the desired workspace state.

---

## 3. Execution Responsibilities

The execution layer shall be responsible for:

- Building an executable plan.
- Respecting resource dependencies.
- Determining execution order.
- Scheduling independent resources.
- Coordinating sequential and parallel operations.
- Tracking resource execution state.
- Managing retries and timeouts.
- Handling required and optional resources.
- Publishing execution events.
- Verifying completed operations.
- Determining workspace completion.

The execution layer shall not directly implement:

- Windows process detection.
- VirtualBox command construction.
- SSH protocol handling.
- Android emulator management.
- Browser launching.
- Application-specific logic.

Those responsibilities belong to resource providers.

---

## 4. Execution Architecture

The conceptual execution architecture is:

```text
                 Workspace Definition
                         |
                         v
                    Validator
                         |
                         v
                Dependency Resolver
                         |
                         v
                 State Detection
                         |
                         v
                  Reconciliation
                         |
                         v
                  Execution Plan
                         |
                         v
                 Execution Engine
                         |
             +-----------+-----------+
             |           |           |
             v           v           v
         Provider A  Provider B  Provider C
             |           |           |
             +-----------+-----------+
                         |
                         v
                    Verification
                         |
                         v
                  Workspace State
```

---

## 5. Resource Graph

Workspace resources shall be represented internally as a directed graph.

Each resource is a node.

Each dependency is a directed edge.

For example:

```text
Ubuntu VM
    |
    v
SSH Host
    |
    v
Remote Project
```

This represents:

```text
SSH Host depends on Ubuntu VM.

Remote Project depends on SSH Host.
```

The graph allows Aegis to determine which resources can execute immediately and which must wait.

---

## 6. Dependency Direction

Dependencies shall be represented from prerequisite to dependent resource.

For example:

```yaml
- id: ssh
  depends_on:
    - ubuntu_vm
```

creates:

```text
ubuntu_vm ---> ssh
```

The dependency means:

```text
ubuntu_vm must reach its required state
before ssh can begin its dependent execution.
```

This direction shall remain consistent throughout the execution engine.

---

## 7. Dependency Validation

Before execution, Aegis shall validate the dependency graph.

Validation shall detect:

- Missing dependency references.
- Duplicate resource identifiers.
- Self-dependencies.
- Circular dependencies.
- Invalid dependency types.
- Dependency chains involving invalid resources.

Example:

```text
Workspace validation failed.

Resource:
ssh

Dependency:
ubuntu_vm

Error:
Referenced resource does not exist.
```

No execution shall begin until structural dependency errors are resolved.

---

## 8. Circular Dependency Detection

Circular dependencies shall be rejected.

Invalid example:

```text
Resource A
   |
   v
Resource B
   |
   v
Resource C
   |
   v
Resource A
```

This creates:

```text
A -> B -> C -> A
```

and no valid execution order exists.

Aegis shall detect the cycle during planning rather than discovering it after execution has started.

---

## 9. Topological Execution Order

For an acyclic dependency graph, Aegis may derive a topological execution order.

Example:

```text
A ---> C ---> E
|
v
B ---> D
```

A valid ordering could be:

```text
A
B
C
D
E
```

However, topological ordering alone does not require sequential execution.

Once `A` completes, both `B` and `C` may become eligible depending on their dependencies.

The execution scheduler determines whether they should run sequentially or concurrently.

---

## 10. Execution Readiness

A resource becomes eligible for execution when:

1. The resource definition is valid.
2. All required dependencies are satisfied.
3. Its current state has been detected.
4. Its reconciliation decision requires an operation.
5. No blocking failure exists.

Example:

```text
Ubuntu VM
   |
   v
READY
   |
   v
SSH becomes eligible
```

If the VM fails:

```text
Ubuntu VM
   |
   v
FAILED
   |
   v
SSH
   |
   v
BLOCKED
```

---

## 11. Resource Execution States

The execution engine shall distinguish between resource state and execution state.

Execution states may include:

```text
PENDING
READY_TO_EXECUTE
RUNNING
WAITING
VERIFYING
COMPLETED
SKIPPED
FAILED
BLOCKED
CANCELLED
```

These states describe the lifecycle of an execution attempt.

They are separate from resource states such as:

```text
READY
NOT_READY
UNKNOWN
```

---

## 12. State vs Execution State

The distinction is important.

Example:

```text
Resource State:
NOT_READY

Execution State:
READY_TO_EXECUTE
```

This means the resource is not currently ready, but Aegis has determined that an operation should be performed.

After starting:

```text
Resource State:
STARTING

Execution State:
RUNNING
```

After verification:

```text
Resource State:
READY

Execution State:
COMPLETED
```

---

## 13. Execution Plan

The execution plan is a runtime representation of the reconciliation decisions.

Example:

```text
Workspace: DevOps

1. VS Code Project
   Decision: SKIP

2. Terminal
   Decision: START

3. Ubuntu VM
   Decision: SKIP

4. Ubuntu SSH
   Decision: WAIT_AND_VERIFY

5. GitHub
   Decision: OPEN
```

The execution plan should contain enough information to determine:

- Resource identity.
- Provider.
- Dependencies.
- Desired state.
- Current state.
- Reconciliation decision.
- Timeout.
- Retry policy.
- Required/optional status.

---

## 14. Plan Construction

The planning process is:

```text
Validated Workspace
        |
        v
Build Resource Graph
        |
        v
Detect Current States
        |
        v
Reconcile Resources
        |
        v
Create Execution Nodes
        |
        v
Resolve Dependencies
        |
        v
Create Execution Plan
```

Resources already satisfying their desired state may appear in the plan as `SKIP` nodes.

This preserves visibility without unnecessarily executing them.

---

## 15. Execution Plan Example

A simplified internal plan may look like:

```text
Node: vscode
State: READY
Decision: SKIP
Dependencies: []

Node: project
State: NOT_READY
Decision: START
Dependencies: [vscode]

Node: ubuntu
State: RUNNING
Decision: SKIP
Dependencies: []

Node: ssh
State: NOT_READY
Decision: WAIT_AND_VERIFY
Dependencies: [ubuntu]

Node: github
State: UNKNOWN
Decision: START
Dependencies: []
```

The scheduler uses this plan to determine execution order.

---

## 16. Sequential Execution

Sequential execution is required when a resource depends on another resource.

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

The dependent operation shall not start until its prerequisite reaches the required state.

---

## 17. Parallel Execution

Independent resources may execute concurrently.

Example:

```text
Workspace
   |
   +----> VS Code
   |
   +----> Browser
   |
   +----> Terminal
   |
   +----> Android Emulator
```

If none of these resources depend on one another, the scheduler may process them concurrently.

Parallel execution can reduce workspace initialization time.

However, concurrency shall only be used where the provider operations are safe to perform simultaneously.

---

## 18. Concurrency Safety

The scheduler shall consider:

- Resource dependencies.
- Shared filesystem paths.
- Shared applications.
- Operating-system limitations.
- Provider thread safety.
- Resource conflicts.
- User-configured execution constraints.

For example, two resources that modify the same configuration file should not automatically execute concurrently.

A future workspace schema may support explicit execution groups or concurrency constraints.

---

## 19. Execution Groups

The architecture may support logical execution groups.

Example:

```yaml
execution:
  groups:
    - id: development_tools
      mode: parallel

    - id: infrastructure
      mode: sequential
```

The exact schema may evolve as implementation requirements become clearer.

Execution groups shall not replace dependency relationships.

Dependencies remain authoritative for correctness.

---

## 20. Provider Invocation

The execution engine invokes providers through a stable provider interface.

Conceptually:

```text
Execution Engine
       |
       v
Resource Provider
       |
       +-- detect()
       +-- start()
       +-- wait()
       +-- verify()
       +-- stop()
```

Not every provider must implement every operation.

The provider capability model shall determine which operations are supported.

---

## 21. Provider Capabilities

A provider may declare capabilities such as:

```text
detect
start
stop
restart
verify
wait
```

For example:

```text
Virtual Machine Provider
    detect
    start
    stop
    restart
    verify
    wait
```

A browser provider may support:

```text
detect
start
verify
```

but may not support:

```text
stop
```

The execution engine shall not request unsupported operations.

---

## 22. Execution Lifecycle

A typical resource execution lifecycle is:

```text
PENDING
   |
   v
READY_TO_EXECUTE
   |
   v
RUNNING
   |
   v
WAITING
   |
   v
VERIFYING
   |
   +------> COMPLETED
   |
   +------> FAILED
```

A resource may skip execution:

```text
PENDING
   |
   v
SKIPPED
```

A resource may become blocked:

```text
PENDING
   |
   v
BLOCKED
```

when a required dependency fails.

---

## 23. Verification

Execution completion shall not automatically imply resource readiness.

After an operation completes:

```text
Execute
   |
   v
Provider Operation Successful
   |
   v
Verify Desired State
   |
   +----> READY
   |
   +----> WAIT
   |
   +----> FAILED
```

This distinction prevents false-positive workspace readiness.

---

## 24. Example: Android Emulator

Starting an emulator may return before Android is ready.

The execution sequence should be:

```text
Start Emulator
      |
      v
Process Started
      |
      v
WAITING
      |
      v
Check ADB
      |
      +----> Device Offline
      |          |
      |          v
      |       WAIT AGAIN
      |
      +----> Device Ready
                 |
                 v
              VERIFY
                 |
                 v
               READY
```

The workspace should not be marked ready merely because the emulator process exists.

---

## 25. Example: Virtual Machine and SSH

A VM and SSH resource may form:

```text
Ubuntu VM
    |
    v
SSH
```

Execution:

```text
Detect VM
    |
    +----> Running
    |        |
    |        v
    |      Skip
    |
    +----> Powered Off
             |
             v
          Start VM
             |
             v
          Wait for VM
             |
             v
          Verify VM
             |
             v
          VM Ready
             |
             v
          Verify SSH
             |
             v
          SSH Ready
```

The SSH resource should not use an arbitrary fixed boot delay when actual connectivity can be polled.

---

## 26. Retry Model

Retries shall be used for transient failures.

Examples:

```text
Connection Refused
Temporary Process Startup Failure
Service Not Yet Available
Emulator Booting
VM Network Not Ready
```

A retry configuration may define:

```yaml
readiness:
  timeout: 240
  retry_interval: 5
  max_attempts: 48
```

The provider should stop retrying when the desired state is reached.

---

## 27. Retry vs Failure

Retries should not conceal permanent failures.

Example:

```text
SSH Connection Refused
```

may be transient during VM boot.

However:

```text
SSH Hostname Does Not Exist
```

may indicate invalid configuration.

Aegis should distinguish between:

```text
Transient Failure
```

and:

```text
Configuration Failure
```

whenever the provider can reliably determine the difference.

---

## 28. Timeout Model

Every potentially blocking operation shall have a bounded timeout.

Timeouts may exist at multiple levels:

```text
Provider Operation Timeout
Resource Readiness Timeout
Workspace Run Timeout
```

The most specific applicable timeout should control the operation.

A workspace-level timeout shall act as a safety boundary against indefinitely running orchestration.

---

## 29. Required and Optional Resources

The execution engine shall support required and optional resources.

Required resource:

```text
Failure
   |
   v
Dependent Resources Blocked
   |
   v
Workspace Not Ready
```

Optional resource:

```text
Failure
   |
   v
Continue Independent Resources
   |
   v
Workspace Partially Ready
```

The workspace configuration determines whether a resource is required.

---

## 30. Fail-Fast Behavior

A workspace may configure fail-fast behavior.

Example:

```yaml
settings:
  fail_fast: true
```

When enabled, a required resource failure may stop scheduling additional work.

Example:

```text
Resource A
   |
   v
FAILED
   |
   v
Stop New Execution
```

Already-running independent resources may be allowed to complete depending on the execution policy.

---

## 31. Continue-on-Failure Behavior

When fail-fast behavior is disabled:

```yaml
settings:
  fail_fast: false
```

Aegis may continue executing independent resources after a failure.

Example:

```text
VS Code       FAILED
Terminal      READY
GitHub        READY
Android       READY
```

The workspace remains not fully ready because the required VS Code resource failed.

This mode can provide better diagnostic visibility.

---

## 32. Blocked Resources

A resource becomes blocked when a required dependency cannot reach its required state.

Example:

```text
Ubuntu VM
    |
    v
FAILED
    |
    v
SSH
    |
    v
BLOCKED
```

A blocked resource should not be reported as failed due to its own provider operation because its operation never started.

The UI should distinguish:

```text
FAILED
```

from:

```text
BLOCKED
```

---

## 33. Cancellation

The execution engine shall support cooperative cancellation.

The conceptual flow is:

```text
Workspace Running
       |
       v
User Requests Cancel
       |
       v
Cancellation Signal
       |
       v
Scheduler Stops New Work
       |
       v
Running Providers Receive Cancellation
       |
       v
Workspace Run Cancelled
```

Providers should terminate operations only when it is safe to do so.

Aegis shall not assume that every operating-system operation can be safely interrupted.

---

## 34. User-Initiated Stop vs Resource Stop

Stopping a workspace does not necessarily mean stopping every resource.

For example, a developer may want:

```text
Close Aegis UI
```

without:

```text
Stop Ubuntu VM
Close VS Code
Close Android Emulator
```

Therefore, workspace shutdown behavior shall be explicitly defined.

A future workspace may specify which resources should be stopped when the workspace is closed.

---

## 35. Execution Event Model

The execution engine shall publish structured events.

Examples:

```text
workspace.started
resource.pending
resource.ready_to_execute
resource.started
resource.waiting
resource.verifying
resource.completed
resource.skipped
resource.failed
resource.blocked
workspace.ready
workspace.partially_ready
workspace.failed
workspace.cancelled
```

These events are consumed by the Flutter client through the communication layer.

---

## 36. Event Ordering

Events for a single resource should preserve logical ordering.

For example:

```text
resource.started
        |
        v
resource.waiting
        |
        v
resource.verifying
        |
        v
resource.completed
```

An event should not report `completed` before the resource has been verified.

Cross-resource events may occur concurrently.

The Flutter client should therefore use resource identifiers and timestamps rather than assuming a single global sequence.

---

## 37. Execution Progress

The backend should expose progress information suitable for the UI.

Example:

```text
Workspace: DevOps

Completed: 4 / 7 resources

[✓] Visual Studio Code
[✓] Aegis Project
[✓] Terminal
[✓] Ubuntu VM
[⟳] SSH Connectivity
[ ] GitHub
[ ] Android Emulator
```

The progress model should not assume that every resource takes the same amount of time.

Time-based progress percentages should not be presented unless they are meaningful.

---

## 38. Execution Timing

The backend should track:

```text
Workspace Start Time
Resource Start Time
Resource Completion Time
Elapsed Time
Wait Duration
Retry Count
```

This allows the UI to show information such as:

```text
SSH Connectivity
Waiting...
Attempt 7
Elapsed 32s
```

and final information such as:

```text
Workspace Ready
Completed in 8.4 seconds
```

---

## 39. Execution Logging

Execution events shall also be reflected in backend logs.

Example:

```text
2026-08-09 10:30:00 [INFO] Resource 'vscode' decision: SKIP
2026-08-09 10:30:00 [INFO] Resource 'ubuntu_vm' decision: START
2026-08-09 10:30:01 [INFO] Resource 'ubuntu_vm' state: STARTING
2026-08-09 10:30:40 [INFO] Resource 'ubuntu_vm' state: READY
2026-08-09 10:30:40 [INFO] Resource 'ubuntu_ssh' decision: VERIFY
2026-08-09 10:30:42 [INFO] Resource 'ubuntu_ssh' state: READY
```

Logs should remain useful for troubleshooting without becoming the source of truth for runtime state.

---

## 40. Workspace Completion

A workspace run is complete when all required resources have reached an acceptable terminal state.

Possible final workspace states are:

```text
READY
PARTIALLY_READY
FAILED
CANCELLED
```

The exact final state depends on:

- Required resources.
- Optional resources.
- Resource failures.
- Cancellation.
- Workspace policy.

---

## 41. Workspace Ready Condition

A workspace is fully ready when:

```text
All required resources
        |
        v
Desired states satisfied
        |
        v
All required verification completed
```

Optional resources may remain failed without preventing a fully ready workspace if the workspace policy allows it.

The backend shall explicitly calculate the final workspace state.

---

## 42. Execution Isolation

A resource failure should not corrupt the execution state of unrelated resources.

For example:

```text
VS Code
   |
   v
FAILED

GitHub
   |
   v
READY
```

The failure of VS Code should not automatically invalidate GitHub unless a dependency relationship exists.

This isolation is important for workspaces containing many independent resources.

---

## 43. Resource Ownership

Aegis should distinguish between:

```text
Resource already existed
```

and:

```text
Resource started by Aegis
```

This distinction may become important for future workspace shutdown behavior.

Example:

```text
Before Start:

VS Code = already running
Ubuntu VM = powered off

After Start:

VS Code = reused
Ubuntu VM = started by Aegis
```

Aegis should not assume ownership of resources that were already running before workspace initialization.

---

## 44. Ownership Metadata

A Workspace Run may internally record:

```text
resource_id
initial_state
operation_performed
final_state
ownership
```

Example:

```text
Resource: Ubuntu VM

Initial:
POWERED_OFF

Operation:
START

Final:
RUNNING

Ownership:
STARTED_BY_AEGIS
```

Another:

```text
Resource: VS Code

Initial:
RUNNING

Operation:
NONE

Final:
RUNNING

Ownership:
PRE_EXISTING
```

This information may later support controlled workspace shutdown.

---

## 45. Recovery After Backend Restart

If the Python backend terminates unexpectedly during execution, Aegis should not blindly repeat all operations when restarted.

The backend should re-detect the actual host state before resuming or restarting a workspace run.

The recovery model is:

```text
Backend Failure
      |
      v
Backend Restart
      |
      v
Detect Actual State
      |
      v
Reconcile Again
      |
      v
Continue Safely
```

This relies on the idempotent state-driven model.

---

## 46. Recovery After Application Restart

If the Flutter application closes while a workspace continues running, the backend may continue the Workspace Run independently.

When Flutter reconnects:

```text
Flutter Restart
      |
      v
Connect to Backend
      |
      v
Request Active Workspace Run
      |
      v
Synchronize State
      |
      v
Resume UI
```

The UI should not assume that a fresh application launch means a fresh workspace execution.

---

## 47. Execution Safety

The execution engine shall favor predictable and non-destructive behavior.

It should prefer:

```text
Detect
   |
   v
Reuse
   |
   v
Start Missing Resources
   |
   v
Verify
```

over:

```text
Terminate Everything
   |
   v
Recreate Everything
```

Aegis is intended to assist developers, not take ownership of their entire development environment.

---

## 48. Execution Plan and User Visibility

The execution plan should be visible to the user at an appropriate abstraction level.

The UI may display:

```text
Preparing DevOps Workspace

[✓] Visual Studio Code
[✓] Aegis Project
[⟳] Ubuntu VM
[ ] SSH Connectivity
[ ] GitHub
```

The user should not need to understand internal provider implementation details.

However, detailed diagnostics should remain available for troubleshooting.

---

## 49. Execution Model Example

A complete workspace execution may look like:

```text
Developer Selects Workspace
          |
          v
Load Workspace
          |
          v
Validate
          |
          v
Build Dependency Graph
          |
          v
Detect Current States
          |
          v
Reconcile
          |
          v
Build Execution Plan
          |
          v
+-------------------------------+
| Execution Scheduler           |
+-------------------------------+
          |
          +---- VS Code ------> SKIP
          |
          +---- Terminal -----> START ---> VERIFY
          |
          +---- Ubuntu VM ----> START ---> WAIT ---> VERIFY
          |                                  |
          |                                  v
          |                              VM READY
          |
          +---- SSH ----------> WAIT ---> VERIFY
          |
          +---- GitHub --------> START ---> VERIFY
          |
          v
Evaluate Workspace
          |
          v
Workspace READY
```

---

## 50. Architectural Invariants

The following execution rules shall remain valid throughout Aegis 2.0 development:

1. Execution shall be driven by the reconciliation plan.
2. Dependencies shall determine resource ordering.
3. Circular dependencies shall be rejected before execution.
4. Independent resources may execute concurrently when safe.
5. Required dependencies must reach acceptable states before dependent resources execute.
6. Resource state and execution state shall remain distinct concepts.
7. Successful commands shall not automatically imply resource readiness.
8. State-changing operations should be verified whenever practical.
9. Retries shall be bounded.
10. Long-running operations shall use explicit timeouts.
11. Permanent configuration failures shall not be hidden by indefinite retries.
12. Required and optional resources shall have different failure semantics.
13. Blocked resources shall be distinguished from failed resources.
14. Cancellation shall be cooperative.
15. Resource providers shall own resource-specific execution logic.
16. The execution engine shall remain resource-provider independent.
17. Workspace initialization should be idempotent whenever practical.
18. Existing resources should be reused rather than unnecessarily recreated.
19. Backend recovery shall re-detect actual host state before continuing execution.
20. Aegis shall avoid destructive recovery unless explicitly configured by the developer.

---

## 51. Final Execution Model

The Aegis 2.0 execution architecture is summarized as:

```text
                 WORKSPACE
                     |
                     v
                VALIDATION
                     |
                     v
             DEPENDENCY GRAPH
                     |
                     v
              STATE DETECTION
                     |
                     v
              RECONCILIATION
                     |
                     v
              EXECUTION PLAN
                     |
                     v
             EXECUTION SCHEDULER
                     |
          +----------+----------+
          |          |          |
          v          v          v
      Provider    Provider    Provider
          |          |          |
          +----------+----------+
                     |
                     v
                 VERIFICATION
                     |
                     v
              RESOURCE STATES
                     |
                     v
             WORKSPACE STATE
                     |
                     v
                 FLUTTER UI
```

The fundamental execution principle is:

```text
Aegis does not execute a fixed list of commands.

Aegis evaluates the desired workspace state,
determines the current environment state,
builds a dependency-aware reconciliation plan,
executes only the operations that are required,
verifies the resulting states,
and reports the final workspace condition.
```

This execution model provides the foundation required for Aegis to support diverse developer-created workspaces without embedding assumptions about a specific development environment.