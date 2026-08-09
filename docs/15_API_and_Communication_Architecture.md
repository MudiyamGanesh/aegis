# Aegis 2.0 – API and Communication Architecture

## 1. Purpose

This document defines the communication architecture between the Aegis 2.0 Flutter desktop client and the Python orchestration backend.

The communication layer provides a clear boundary between presentation and system orchestration. Flutter is responsible for user interaction and visualization, while the Python backend is responsible for workspace management, state detection, reconciliation, execution, and verification.

The communication architecture is designed for local-first operation. The desktop application does not require a remote server or cloud service for normal workspace initialization.

## 2. Communication Architecture Overview

The primary communication model is:

```text
+---------------------------------------------------------+
|                    Aegis Desktop                        |
|                                                         |
|  +-------------------+        +----------------------+  |
|  |   Flutter Client  |        |   Python Backend    |  |
|  |                   |        |                     |  |
|  | Launcher           |       | Workspace Manager   |  |
|  | Workspace Builder  |       | State Engine        |  |
|  | Progress UI        |       | Reconciliation      |  |
|  | Settings           |       | Execution Engine    |  |
|  +---------+---------+       +----------+------------+  |
|            |                            |               |
|            |       Local API            |               |
|            +--------------------------->|               |
|            |                            |               |
|            |       WebSocket Events     |               |
|            |<---------------------------+               |
|                                                         |
+---------------------------------------------------------+
                         |
                         v
              Host Integration Layer
                         |
       +-----------------+------------------+
       |                 |                  |
       v                 v                  v
    Windows          VirtualBox           SSH
    Resources        Resources           Resources
```

The architecture uses two primary communication patterns:

- HTTP for request/response operations.
- WebSocket for continuous runtime events.

## 3. Communication Principles

The communication architecture follows these principles:

1. Flutter shall not directly control host resources.
2. Python shall not contain Flutter-specific presentation logic.
3. The API shall expose domain-level operations rather than operating-system commands.
4. Long-running workspace operations shall not block the Flutter interface.
5. Runtime progress shall be delivered through structured events.
6. The backend shall remain independently testable.
7. Communication failures shall not corrupt workspace execution state.
8. The local API shall not require cloud connectivity.
9. API contracts shall remain independent of internal Python implementation details.
10. Sensitive configuration values shall not be unnecessarily exposed to the Flutter client.

## 4. Local API Architecture

The Python backend shall expose a local API consumed by the Flutter application.

The conceptual boundary is:

```text
Flutter Client
      |
      | HTTP
      v
Local API
      |
      v
Application Layer
      |
      v
Aegis Core
```

The API acts as an application boundary rather than directly exposing internal classes.

For example, Flutter should not directly invoke an internal `VirtualBoxAction.execute()` method. Instead, Flutter requests that a workspace be initialized, and the backend determines which resources require action.

## 5. Localhost Binding

The Aegis API is intended to run only on the local machine during the initial architecture.

The preferred communication boundary is:

```text
Flutter
   |
   v
127.0.0.1
   |
   v
Python Backend
```

The backend should not expose its management API to the public network by default.

Local binding reduces unnecessary attack surface and preserves the local-first nature of the application.

The exact port-selection and conflict-resolution strategy shall be defined during implementation.

## 6. API Responsibilities

The API layer shall be responsible for:

- Receiving validated requests from Flutter.
- Validating request parameters.
- Calling the appropriate application services.
- Returning structured responses.
- Creating workspace runs.
- Exposing workspace state.
- Managing workspace lifecycle requests.
- Providing workspace definitions.
- Providing runtime status.
- Providing application settings where required.

The API shall not directly implement:

- VirtualBox commands.
- Windows process detection.
- SSH implementation.
- Application launching.
- Resource-specific state detection.

Those responsibilities belong to the appropriate backend layers.

## 7. API Resource Model

The API shall be organized around Aegis domain concepts.

Primary API concepts include:

```text
Workspace
Resource
Workspace Run
Execution Event
Application Settings
```

The API should therefore use domain-oriented operations such as:

```text
/workspaces
/workspaces/{workspace_id}
/workspaces/{workspace_id}/start
/workspaces/{workspace_id}/status
/workspaces/{workspace_id}/resources
/workspace-runs/{run_id}
/workspace-runs/{run_id}/events
```

These endpoints represent conceptual operations rather than direct mappings to Python classes.

The exact endpoint naming convention shall remain consistent throughout the implementation.

## 8. Workspace API

The workspace API provides access to workspace definitions and metadata.

Conceptual operations include:

```text
GET    /workspaces
GET    /workspaces/{workspace_id}
POST   /workspaces
PUT    /workspaces/{workspace_id}
DELETE /workspaces/{workspace_id}
```

The API shall return structured workspace information rather than raw YAML or internal Python objects.

A workspace response may contain:

```json
{
  "id": "devops",
  "name": "DevOps",
  "description": "Development and DevOps workspace",
  "resource_count": 5
}
```

The exact response schema shall be defined during implementation.

## 9. Workspace Initialization API

Workspace initialization is a long-running operation and shall not be treated as a blocking HTTP request.

The preferred model is:

```text
POST /workspaces/{workspace_id}/start
        |
        v
Create Workspace Run
        |
        v
Return Run ID
        |
        v
Background Execution
```

The initial response may contain:

```json
{
  "run_id": "run-12345",
  "status": "started"
}
```

The Python backend then performs:

```text
Detection
    |
Planning
    |
Execution
    |
Verification
```

The Flutter client receives runtime updates independently.

## 10. Workspace Run

A Workspace Run represents a specific initialization attempt.

The API shall expose runtime information using the run identifier.

Conceptual endpoint:

```text
GET /workspace-runs/{run_id}
```

A response may contain:

```json
{
  "run_id": "run-12345",
  "workspace_id": "devops",
  "status": "executing",
  "started_at": "2026-08-09T10:30:00Z"
}
```

The Workspace Run remains associated with the resources and events involved in that execution.

## 11. Real-Time Event Communication

WebSocket communication shall provide real-time execution updates to the Flutter client.

The conceptual connection is:

```text
Flutter
   |
   | WebSocket
   v
Python Backend
```

Events may include:

```text
workspace.started
workspace.detecting
resource.detecting
resource.ready
resource.starting
resource.waiting
resource.verifying
resource.skipped
resource.failed
workspace.ready
workspace.failed
```

The Flutter client shall use these events to update the progress interface.

## 12. Event Structure

Events should use a consistent structured representation.

A conceptual event is:

```json
{
  "event": "resource.starting",
  "timestamp": "2026-08-09T10:31:20Z",
  "workspace_run_id": "run-12345",
  "resource_id": "ubuntu-vm",
  "status": "starting",
  "message": "Starting Ubuntu virtual machine"
}
```

An event may optionally contain resource-specific metadata.

For example:

```json
{
  "event": "resource.waiting",
  "resource_id": "ubuntu-ssh",
  "status": "waiting",
  "message": "Waiting for SSH connectivity",
  "metadata": {
    "attempt": 4,
    "timeout_seconds": 240
  }
}
```

The event schema shall remain stable even if the internal implementation changes.

## 13. Event Lifecycle

A typical workspace execution may produce events in the following order:

```text
workspace.started
        |
        v
workspace.detecting
        |
        v
resource.detecting
        |
        +------> resource.ready
        |
        +------> resource.starting
                    |
                    v
               resource.waiting
                    |
                    v
               resource.verifying
                    |
                    v
               resource.ready
        |
        v
workspace.ready
```

A failure may produce:

```text
resource.starting
        |
        v
resource.failed
        |
        v
workspace.failed
```

The exact event sequence depends on resource type and dependencies.

## 14. Flutter Communication Responsibilities

Flutter shall be responsible for:

- Sending user commands.
- Receiving API responses.
- Maintaining UI state.
- Establishing WebSocket connections.
- Rendering execution events.
- Displaying resource status.
- Displaying workspace status.
- Handling connection loss in the UI.
- Requesting workspace information.
- Requesting workspace configuration changes.

Flutter shall not:

- Execute Windows commands.
- Start VirtualBox directly.
- Open applications directly.
- Inspect host processes directly.
- Determine SSH readiness directly.
- Modify workspace execution state independently.

The Flutter client represents backend state rather than becoming a second orchestration engine.

## 15. Python Backend Communication Responsibilities

The Python backend shall be responsible for:

- Processing API requests.
- Validating workspace operations.
- Creating Workspace Runs.
- Detecting resource states.
- Building execution plans.
- Executing resource operations.
- Verifying resulting states.
- Publishing execution events.
- Maintaining runtime state.
- Returning structured results.

The backend remains the authoritative source for workspace execution state.

## 16. Request Lifecycle

A typical workspace initialization request follows this sequence:

```text
Developer
    |
    v
Flutter
    |
    | POST /workspaces/devops/start
    v
FastAPI
    |
    v
Workspace Manager
    |
    v
Create Workspace Run
    |
    v
Return Run ID
    |
    v
Background Orchestration
    |
    +-- Detect
    +-- Reconcile
    +-- Plan
    +-- Execute
    +-- Verify
    |
    v
WebSocket Events
    |
    v
Flutter
    |
    v
Workspace Ready
```

This allows the UI to remain responsive even when a workspace requires several minutes to become ready.

## 17. Long-Running Operations

Workspace initialization shall be treated as an asynchronous operation.

The backend shall not hold an HTTP request open while waiting for operations such as:

- Virtual machine boot.
- Android emulator startup.
- Service startup.
- SSH availability.
- Network readiness.
- Application startup.

Instead, the architecture shall use:

```text
HTTP Request
     |
     v
Create Run
     |
     v
Return Immediately
     |
     v
Background Execution
     |
     v
WebSocket Updates
```

This architecture prevents long-running operations from blocking the API request lifecycle.

## 18. Cancellation

A workspace run may support cancellation.

A conceptual endpoint is:

```text
POST /workspace-runs/{run_id}/cancel
```

Cancellation shall be cooperative.

The backend should stop operations that can safely be stopped while allowing non-interruptible host operations to complete when required.

Cancellation shall not automatically terminate external resources unless the workspace configuration explicitly defines such behavior.

## 19. Workspace Status API

The API shall provide current workspace-run information.

A conceptual response may be:

```json
{
  "workspace_id": "devops",
  "run_id": "run-12345",
  "status": "ready",
  "resources": [
    {
      "id": "vscode",
      "status": "ready"
    },
    {
      "id": "ubuntu",
      "status": "ready"
    },
    {
      "id": "ssh",
      "status": "ready"
    }
  ]
}
```

This allows Flutter to reconstruct the current UI state even if it temporarily loses its WebSocket connection.

## 20. WebSocket Reconnection

The Flutter client may temporarily lose its WebSocket connection because of:

- Application suspension.
- Temporary backend restart.
- Network stack interruption.
- UI lifecycle changes.
- System resource constraints.

The client shall therefore support reconnection.

After reconnecting, Flutter should obtain the authoritative Workspace Run state through the status API before resuming event-driven UI updates.

The recovery model is:

```text
WebSocket Connection Lost
        |
        v
Reconnect
        |
        v
GET /workspace-runs/{run_id}
        |
        v
Synchronize Current State
        |
        v
Resume WebSocket Events
```

This prevents the UI from depending exclusively on events that may have been missed during disconnection.

## 21. Error Handling

API errors shall use structured responses.

Errors should distinguish between:

```text
Invalid Request
Workspace Not Found
Resource Not Found
Workspace Already Running
Workspace Run Not Found
Execution Failure
Resource Failure
Backend Failure
```

A conceptual error response is:

```json
{
  "error": {
    "code": "WORKSPACE_NOT_FOUND",
    "message": "Workspace 'android-dev' was not found."
  }
}
```

Internal stack traces and sensitive implementation details shall not be returned directly to the Flutter client.

Detailed diagnostic information shall remain available through backend logging.

## 22. Communication Failure vs Resource Failure

The architecture shall distinguish between communication failures and workspace resource failures.

For example:

```text
Flutter cannot connect to Python
        =
Communication Failure
```

whereas:

```text
Python cannot start Android Emulator
        =
Resource Failure
```

These failures require different recovery behavior.

A communication failure affects the application's ability to display or control state.

A resource failure affects the workspace itself.

## 23. Authentication and Authorization

The initial local application does not require a user authentication system.

The Python backend is intended to accept requests only from the local Aegis client.

The API shall therefore prioritize:

- Local binding.
- Restricted network exposure.
- Input validation.
- Safe command handling.
- Configuration protection.

Authentication may be introduced later if the communication architecture is extended beyond the local machine.

## 24. Security Boundary

The API represents a privileged boundary because the Python backend may execute host-level operations.

Potential operations include:

- Launching applications.
- Executing commands.
- Starting virtual machines.
- Accessing files.
- Opening URLs.
- Connecting through SSH.
- Managing services.

Therefore, API inputs must not be passed directly into operating-system commands without validation.

The architecture shall enforce:

```text
Flutter Input
     |
     v
API Validation
     |
     v
Application Validation
     |
     v
Resource Provider
     |
     v
Host Operation
```

Resource providers shall be responsible for validating resource-specific configuration before execution.

## 25. API and Domain Model Separation

The API model shall not expose internal Python implementation classes directly.

The conceptual relationship is:

```text
API Request
    |
    v
Application Service
    |
    v
Domain Model
    |
    v
Resource Provider
```

Similarly:

```text
Domain Event
    |
    v
Event Mapper
    |
    v
API Event
    |
    v
WebSocket
    |
    v
Flutter
```

This prevents changes in internal implementation from unnecessarily breaking the Flutter client.

## 26. Communication With Resource Providers

The API shall not communicate directly with resource providers.

The correct flow is:

```text
Flutter
   |
   v
API
   |
   v
Application Layer
   |
   v
Workspace Engine
   |
   v
Reconciliation Engine
   |
   v
Resource Provider
   |
   v
Host Environment
```

For example:

```text
Flutter:
"Initialize Android Workspace"

        ↓

Workspace Engine:
"Determine required resources"

        ↓

Reconciliation:
"Android Emulator is not ready"

        ↓

Android Emulator Provider:
"Start Pixel_8"

        ↓

Host:
"Emulator process started"

        ↓

Provider:
"Wait until ADB reports device"

        ↓

Event:
"Android Emulator Ready"

        ↓

Flutter:
✓ Android Emulator
```

## 27. API Versioning

The API shall be versioned when breaking changes become necessary.

The initial architecture may use a versioned prefix such as:

```text
/api/v1/
```

Example:

```text
/api/v1/workspaces
/api/v1/workspaces/{id}/start
/api/v1/workspace-runs/{id}
```

Versioning prevents future API changes from forcing simultaneous rewrites of all clients.

The initial implementation should avoid unnecessary API version complexity until the first stable contract is established.

## 28. Communication Contract

The API contract shall define:

```text
Request
    |
    +-- Endpoint
    +-- Method
    +-- Parameters
    +-- Request Body
    |
    v
Response
    |
    +-- Status
    +-- Data
    +-- Error
```

The WebSocket contract shall define:

```text
Event
    |
    +-- Event Type
    +-- Timestamp
    +-- Workspace Run
    +-- Resource
    +-- Status
    +-- Message
    +-- Optional Metadata
```

These contracts shall be documented and tested independently of the internal implementation.

## 29. Communication Architecture Summary

The complete communication model is:

```text
                         Developer
                             |
                             v
                     Flutter Desktop UI
                             |
                +------------+------------+
                |                         |
             HTTP API                 WebSocket
                |                         |
                v                         v
             FastAPI              Event Stream
                |                         ^
                +------------+------------+
                             |
                             v
                     Application Layer
                             |
                             v
                      Workspace Engine
                             |
                +------------+------------+
                |                         |
                v                         v
          State/Reconciliation       Execution
                |                         |
                +------------+------------+
                             |
                             v
                    Resource Providers
                             |
       +----------+----------+----------+----------+
       |          |          |          |          |
       v          v          v          v          v
    Windows    VirtualBox   Android    SSH      Filesystem
    Apps                    Emulator
```

The architecture maintains a strict separation between presentation, communication, orchestration, resource management, and host integration.

## 30. Architectural Invariants

The following communication rules shall remain valid throughout Aegis 2.0 development:

1. Flutter shall communicate with the Python backend through defined application interfaces.
2. Flutter shall not directly execute host-system operations.
3. The Python backend shall remain independent of Flutter-specific UI implementation.
4. Workspace initialization shall be asynchronous.
5. Long-running operations shall not block the primary HTTP request.
6. WebSocket events shall provide real-time execution updates.
7. The Workspace Run status API shall provide authoritative state recovery.
8. API inputs shall be validated before reaching host-system operations.
9. The local API shall not require cloud infrastructure.
10. Resource providers shall remain behind the orchestration layer.
11. API contracts shall be independent of internal Python classes.
12. Communication failures and resource failures shall remain distinguishable.

## 31. Final Communication Model

The Aegis 2.0 communication architecture is summarized as:

```text
             FLUTTER CLIENT
                   |
             User Interaction
                   |
          +--------+--------+
          |                 |
       HTTP API         WebSocket
          |                 |
          v                 |
    PYTHON BACKEND <--------+
          |
          v
    APPLICATION LAYER
          |
          v
    WORKSPACE ENGINE
          |
          v
    RECONCILIATION
          |
          v
    EXECUTION ENGINE
          |
          v
   RESOURCE PROVIDERS
          |
          v
   HOST ENVIRONMENT
```

The communication architecture ensures that Aegis remains a local desktop application while maintaining a clean boundary between its user interface and orchestration engine.

This boundary allows the Flutter interface, Python backend, workspace engine, and resource providers to evolve independently while preserving a consistent application contract.