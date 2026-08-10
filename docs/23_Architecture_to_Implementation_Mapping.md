# Aegis 2.0 – Architecture to Implementation Mapping

## 1. Purpose

This document translates the approved Aegis 2.0 architecture defined in Documents 11–22 into a concrete implementation blueprint.

It establishes how the approved architecture maps to the future repository structure, Flutter desktop application, Python orchestration backend, domain model, workspace system, provider architecture, state and reconciliation system, execution engine, persistence layer, communication boundary, testing strategy, and implementation milestones.

This document is an implementation mapping document. It does not replace, redefine, or supersede the architectural decisions established in Documents 11–22.

The purpose of this document is to provide a controlled transition from architectural design to implementation while preventing implementation details from unintentionally changing the system architecture.

Aegis 2.0 remains a local-first developer workspace orchestration platform. The application is intended to allow developers to define their own workspaces and initialize the resources required by those workspaces instead of requiring Aegis to contain hardcoded workflows for specific developers.

---

## 2. Architectural Baseline

The following principles are treated as architectural invariants for implementation.

### 2.1 Local-First Desktop Application

Aegis is primarily a local Windows desktop application.

The normal workspace execution path does not require a cloud service or permanent Internet connectivity.

Internet access may be required by individual workspace resources, such as:

- GitHub
- GitLab
- Web applications
- Remote SSH hosts
- Package registries
- Cloud development environments

Aegis itself must remain functional for local workspace management and local resource orchestration without requiring a cloud backend.

### 2.2 Flutter Desktop Frontend

Flutter is the desktop presentation layer.

Flutter is responsible for:

- Application startup presentation
- Splash screen
- Workspace launcher
- Workspace selection
- Workspace builder
- Workspace configuration
- Execution progress
- Workspace readiness display
- Settings
- Diagnostics
- User interaction
- Window behavior

Flutter must not directly perform operating-system orchestration such as starting VirtualBox, inspecting processes, launching arbitrary commands, or manipulating developer resources.

Those responsibilities belong to the Python backend and provider system.

### 2.3 Python Orchestration Backend

Python is responsible for the local orchestration system.

The backend owns:

- Workspace loading
- Domain validation
- State detection
- Desired-state evaluation
- Reconciliation
- Dependency resolution
- Execution planning
- Resource execution
- Provider management
- Verification
- Persistence access
- Logging
- Runtime events

### 2.4 Workspace-Centric Design

Aegis does not primarily model applications.

It models developer workspaces.

A workspace may contain any combination of resources required by its developer.

Examples include:

- VS Code
- Visual Studio
- Android Studio
- Android Emulator
- Windows Terminal
- PowerShell
- Command Prompt
- VirtualBox
- SSH
- Browser
- Git repositories
- Folders
- Files
- Applications
- Arbitrary commands
- Local services

A workspace may contain resources that do not require Internet access.

A workspace may also contain resources that depend on network connectivity.

### 2.5 Provider-Based Resource Management

The core engine must not contain resource-specific implementation logic.

Resource-specific behavior belongs to providers.

Conceptually:

    Workspace
        |
        v
    Resource
        |
        v
    Provider
        |
        +--> Detect
        +--> Validate
        +--> Reconcile
        +--> Execute
        +--> Verify

This separation allows Aegis to support different developer environments without modifying the orchestration engine for every new resource type.

### 2.6 State-Aware Execution

Aegis must determine the current state of a resource before performing an operation whenever reliable state detection is available.

The general execution model is:

    Current State
        |
        v
    Desired State
        |
        v
    Compare
        |
        v
    Reconciliation Decision
        |
        +--> Already Ready
        |
        +--> Action Required
                  |
                  v
              Execute
                  |
                  v
              Verify
                  |
                  v
              Ready / Failed

Aegis must not blindly execute every action on every workspace launch.

### 2.7 Dependency-Aware Execution

Resources may depend on other resources.

For example:

    VirtualBox VM
        |
        v
    SSH Connectivity
        |
        v
    Remote Command

The execution engine must respect resource dependencies and must not attempt dependent operations before their prerequisites are satisfied.

### 2.8 Local Persistence

Workspace definitions remain developer-controlled and portable.

YAML is the primary workspace-definition representation.

SQLite is reserved for application-level local data such as:

- Application settings
- Window configuration
- Recent workspaces
- Local metadata
- Cache where justified

The database must not become the source of truth for developer workspace definitions unless a future architectural decision explicitly changes this boundary.

### 2.9 Website and Desktop Separation

Aegis desktop execution is separate from the website and distribution infrastructure.

Docker and Kubernetes are not part of the normal desktop runtime.

They may be used later for supporting infrastructure such as:

- Website deployment
- Download infrastructure
- Release services
- Backend services where genuinely required

They must not be introduced into the Aegis desktop runtime merely for architectural appearance.

### 2.10 No LLM Dependency

Aegis 2.0 does not require an AI or LLM service to perform workspace orchestration.

Workspace configuration, state detection, reconciliation, execution, and verification are deterministic application responsibilities.

---

## 3. System Components Map

| Architecture Component | Implementation Technology | Primary Responsibility |
|---|---|---|
| Desktop UI | Flutter | User interaction and presentation |
| UI State Management | Riverpod | Reactive UI state |
| Local Backend | Python | Workspace orchestration |
| API Layer | FastAPI | Local communication boundary |
| Domain Layer | Python + Pydantic | Domain representation and validation |
| Execution Engine | Python | Dependency-aware execution |
| Reconciliation Engine | Python | Desired-state reconciliation |
| Provider System | Python | Resource-specific integration |
| Workspace Storage | YAML | Developer-defined workspace configuration |
| Application Storage | SQLite | Local application data |
| Runtime Events | WebSocket | Real-time execution updates |
| Logging | Python logging | Diagnostics and operational records |

The exact technologies marked as implementation choices must be confirmed before their corresponding subsystem is implemented.

---

## 4. Proposed Repository Structure

The Aegis 2.0 repository is expected to establish a clear boundary between the Flutter desktop frontend and the Python orchestration backend.

The proposed structure is:

    Aegis/
    ├── backend/
    │   ├── app/
    │   │   ├── api/
    │   │   ├── core/
    │   │   ├── domain/
    │   │   ├── execution/
    │   │   ├── providers/
    │   │   ├── state/
    │   │   └── storage/
    │   ├── tests/
    │   ├── requirements.txt
    │   └── main.py
    │
    ├── frontend/
    │   ├── lib/
    │   │   ├── core/
    │   │   ├── models/
    │   │   ├── services/
    │   │   ├── state/
    │   │   └── ui/
    │   ├── test/
    │   └── pubspec.yaml
    │
    ├── workspaces/
    ├── docs/
    ├── scripts/
    └── tests/

The runtime database should not be treated as a committed repository artifact.

The actual user-specific Aegis configuration and database location must be determined during the implementation of the persistence layer.

### 4.1 Backend

`backend/` contains the Python orchestration system.

`backend/app/api/` contains the local communication interface.

`backend/app/core/` contains application-wide configuration, lifecycle management, logging, and shared infrastructure.

`backend/app/domain/` contains domain models and domain-level rules.

`backend/app/execution/` contains dependency resolution, planning, execution tracking, reconciliation, and execution lifecycle management.

`backend/app/providers/` contains resource provider implementations.

`backend/app/state/` contains reusable state-detection primitives where state detection is shared independently of a provider.

`backend/app/storage/` contains workspace loading and application persistence.

### 4.2 Frontend

`frontend/` contains the Flutter desktop application.

`frontend/lib/core/` contains application-wide constants, themes, routing, and shared UI infrastructure.

`frontend/lib/models/` contains Dart-side representations of backend data.

`frontend/lib/services/` contains communication clients and application services.

`frontend/lib/state/` contains Riverpod state providers and reactive state management.

`frontend/lib/ui/` contains application screens and reusable UI components.

### 4.3 Workspace Definitions

`workspaces/` represents development-time example or bundled workspace definitions.

Actual user-created workspace storage should be configurable and should not depend on the repository location.

### 4.4 Documentation

`docs/` remains the source of project architecture, specifications, decisions, and development documentation.

---

## 5. Flutter Application Mapping

Flutter represents the complete desktop presentation layer.

### 5.1 Application Shell

The application shell manages:

- Startup
- Global navigation
- Window lifecycle
- Global application state
- Backend connection lifecycle
- Error presentation

### 5.2 Splash Screen

The splash screen provides the initial Aegis startup experience.

The intended behavior includes:

- Minimal centered window
- Fast startup presentation
- Application initialization status
- Transition into the workspace launcher

The splash screen must not contain orchestration logic.

### 5.3 Workspace Launcher

The launcher displays available workspaces.

It should support:

- Workspace discovery
- Workspace selection
- Workspace creation
- Workspace editing
- Workspace deletion where permitted
- Workspace launch

### 5.4 Execution Interface

The execution interface displays the state of resources during initialization.

Conceptually:

    DevOps Workspace

    ✓ VS Code
    ✓ Project
    ✓ Terminal
    ⟳ Ubuntu VM
    ⟳ SSH
    ✓ GitHub

    Workspace Ready

The interface must represent backend state rather than independently guessing whether a resource is ready.

### 5.5 Workspace Builder

The Workspace Builder allows developers to create their own workspace definitions.

It must not assume that every developer requires:

- VirtualBox
- SSH
- Android Studio
- VS Code
- Internet access

Instead, developers select and configure the resources required by their own workspace.

### 5.6 Window Management

The UI architecture includes specialized desktop window behavior such as:

- Minimal startup window
- Centered splash
- Compact execution status
- Top-right execution presentation
- Always-on-top behavior where appropriate
- Minimize behavior
- Full-screen workspace builder

Window behavior must be implemented through the Flutter desktop window layer rather than backend orchestration code.

---

## 6. Python Backend Mapping

The Python backend owns all workspace orchestration.

### 6.1 API Layer

The API layer exposes controlled operations to Flutter.

Responsibilities include:

- Request validation
- Workspace queries
- Workspace creation
- Workspace modification
- Workspace execution
- Execution status
- Cancellation
- Error reporting

The API layer must not contain provider-specific orchestration logic.

### 6.2 Domain Layer

The domain layer represents concepts such as:

- Workspace
- Resource
- Resource configuration
- Desired state
- Current state
- Dependency
- Provider
- Execution
- Execution result
- Workspace status

The domain layer should remain independent of Flutter.

### 6.3 Execution Layer

The execution layer coordinates:

- Dependency resolution
- Execution planning
- Reconciliation
- Provider invocation
- Verification
- Retry
- Timeout
- Cancellation
- Runtime state tracking
- Event generation

### 6.4 Provider Layer

Providers contain resource-specific implementation.

The execution engine must not contain code such as:

    if resource.type == "virtualbox":
        ...

Instead, the engine should resolve the appropriate provider and invoke the provider contract.

### 6.5 State Layer

Reusable state detection belongs in the state layer where it is not inherently tied to a single provider.

Examples include:

- Process detection
- Window detection
- Port reachability
- SSH reachability
- VirtualBox VM state

Providers may use these primitives.

---

## 7. Flutter ↔ Python Communication Mapping

Aegis 2.0 requires a controlled local communication boundary between Flutter and Python.

The conceptual model is:

    Flutter Desktop
          |
          | Local API
          v
    Python Backend
          |
          v
    Orchestration Engine

REST-style communication is appropriate for stateless operations such as:

- Listing workspaces
- Reading workspace definitions
- Creating workspaces
- Updating workspaces
- Deleting workspaces where permitted
- Reading application metadata

WebSocket communication is appropriate for real-time execution events such as:

- Execution started
- Resource state changed
- Resource action started
- Resource action completed
- Resource verification completed
- Resource failed
- Workspace became ready
- Workspace execution failed
- Execution cancelled

### 7.1 Local Backend Lifecycle

The exact lifecycle mechanism must be finalized before production implementation.

The implementation must define:

- How the Python backend starts
- How Flutter discovers the backend
- How the backend chooses or receives its local endpoint
- How port conflicts are handled
- How the backend shuts down
- How Flutter detects backend failure
- How the backend is restarted if appropriate
- How local communication is protected from unintended external access

The backend must be treated as a local component of the desktop application rather than as a publicly exposed server.

### 7.2 Communication Contract

Requests and events must use explicit schemas.

Python-side schemas should be validated through Pydantic.

Flutter-side models should represent the same protocol contracts.

The communication protocol must not expose internal Python implementation details unnecessarily.

---

## 8. Domain Model Mapping

The primary domain concepts are:

### 8.1 Workspace

Represents a complete developer environment definition.

A workspace contains:

- Identity
- Metadata
- Resources
- Dependencies
- Configuration
- Desired states

### 8.2 Resource

Represents a concrete developer resource.

Examples:

- VS Code project
- Terminal
- VirtualBox VM
- Android Emulator
- Browser
- SSH connection
- Application
- Command
- Folder

### 8.3 Resource Configuration

Contains provider-specific configuration required to manage the resource.

Examples include:

- Executable path
- Project path
- VM name
- Host address
- Port
- URL
- Working directory
- Emulator identifier

### 8.4 Desired State

Represents the condition that Aegis should establish.

Examples:

- Application running
- Project open
- VM running
- SSH reachable
- Emulator booted
- Browser page open

### 8.5 Current State

Represents the state detected from the local environment.

Current state must be derived from actual system observation whenever a reliable detection mechanism exists.

### 8.6 Dependency

Represents an execution prerequisite.

Example:

    VM Running
        ↓
    SSH Reachable
        ↓
    Remote Command

### 8.7 Execution

Represents a single workspace initialization attempt.

It contains runtime information such as:

- Execution ID
- Workspace
- Start time
- End time
- Resource states
- Errors
- Final result

### 8.8 Provider

Represents the implementation capable of managing a resource type.

---

## 9. Workspace Definition Mapping

Workspace definitions are developer-controlled configuration.

A workspace definition should conceptually describe:

    Workspace
        |
        +── Metadata
        |
        +── Resources
        |     |
        |     +── Resource configuration
        |     +── Desired state
        |     +── Provider
        |
        +── Dependencies
        |
        +── Execution configuration

The workspace definition must be:

- Portable
- Validatable
- Versionable
- Human-readable
- Developer-controlled
- Independent of the Aegis source repository

### 9.1 Workspace Validation

Validation should identify:

- Invalid resource types
- Missing required configuration
- Duplicate resource identifiers
- Invalid dependencies
- Cyclic dependencies
- Invalid desired states
- Unsupported provider configuration

Invalid workspaces must fail validation before execution begins.

---

## 10. Provider Architecture Mapping

The provider architecture is the primary extensibility mechanism.

A provider should expose a consistent lifecycle contract.

Conceptually:

    BaseProvider
        |
        +── validate()
        +── detect()
        +── reconcile()
        +── execute()
        +── verify()
        +── stop()              [where supported]

The exact method names may be refined during provider foundation implementation, but the responsibilities must remain separated.

### 10.1 Provider Examples

Potential providers include:

- VS Code
- Visual Studio
- Windows Terminal
- PowerShell
- Browser
- VirtualBox
- SSH
- Android Studio
- Android Emulator
- Generic Application
- Generic Command
- Folder
- File

Not every provider must be implemented initially.

### 10.2 Provider Isolation

Providers must not contain workspace-specific assumptions.

For example, a VirtualBox provider must not contain logic such as:

    Start "Ubuntu 26.0.4"

unless that value comes from the workspace resource configuration.

The same provider should be capable of managing different VM configurations.

### 10.3 Provider Registry

A provider registry may map resource types to provider implementations.

Conceptually:

    "virtual_machine" → VirtualBoxProvider
    "vscode_project" → VSCodeProvider
    "terminal" → TerminalProvider
    "ssh" → SSHProvider

The registry should allow additional providers to be introduced without modifying the execution engine's core orchestration logic.

---

## 11. State and Reconciliation Mapping

State management is a central architectural responsibility of Aegis 2.0.

The following concepts must remain distinct:

    Desired State
    Current State
    Reconciliation
    Execution
    Verification

### 11.1 Current State

The current state is obtained through provider-specific or reusable detection mechanisms.

Examples:

    VS Code:
    Project already open

    VirtualBox:
    VM_RUNNING

    SSH:
    Port reachable

    Android Emulator:
    Device available

### 11.2 Desired State

The workspace declares the desired condition.

Example:

    desired_state:
        status: READY

### 11.3 Reconciliation

The reconciliation layer determines whether an action is necessary.

Example:

    Current State: READY
    Desired State: READY

    Result:
    No action required

Another example:

    Current State: POWERED_OFF
    Desired State: RUNNING

    Result:
    Start VM

### 11.4 Verification

After an operation, the system must verify that the desired state has actually been achieved.

A successful subprocess invocation is not automatically equivalent to a successful resource state.

For example:

    VBoxManage startvm
        ↓
    Command succeeded
        ↓
    VM may still be STARTING
        ↓
    Detect state
        ↓
    VM_RUNNING
        ↓
    Ready

This prevents the static-wait problem encountered during the v0.3 implementation.

---

## 12. Execution and Dependency Mapping

The execution engine converts a workspace definition into an executable plan.

Conceptually:

    Workspace
        ↓
    Validate
        ↓
    Resolve Providers
        ↓
    Resolve Dependencies
        ↓
    Detect Current State
        ↓
    Reconcile
        ↓
    Build Execution Plan
        ↓
    Execute
        ↓
    Verify
        ↓
    Report Result

### 12.1 Dependency Graph

Dependencies should form a directed acyclic graph.

Example:

    VS Code
        |
        +── Terminal

    VirtualBox VM
        |
        +── SSH
              |
              +── Remote Command

Independent resources may execute concurrently when doing so is safe.

Dependent resources must wait until their prerequisites reach the required state.

### 12.2 Required and Optional Resources

A workspace may define resources as:

- Required
- Optional

Failure of an optional resource must not necessarily invalidate the complete workspace.

Failure of a required resource may cause workspace initialization to fail.

### 12.3 Retry and Timeout

Retries and timeouts must be resource-aware.

Aegis must avoid fixed delays where state detection can provide a better readiness signal.

The preferred model is:

    Attempt
        ↓
    Detect
        ↓
    Ready?
      /   \
    Yes    No
           ↓
        Retry / Timeout

### 12.4 Cancellation

Workspace execution must support cancellation where practical.

Cancellation must propagate through:

- Execution engine
- Provider operations
- Runtime tracking
- Flutter UI

---

## 13. Runtime Events

The backend must produce structured runtime events.

Examples:

    WORKSPACE_STARTED
    RESOURCE_DETECTED
    RESOURCE_RECONCILIATION_STARTED
    RESOURCE_ACTION_STARTED
    RESOURCE_ACTION_COMPLETED
    RESOURCE_VERIFICATION_STARTED
    RESOURCE_READY
    RESOURCE_FAILED
    WORKSPACE_READY
    WORKSPACE_FAILED
    EXECUTION_CANCELLED

The Flutter application consumes these events to update the execution interface.

The UI must not infer execution state from arbitrary log messages.

---

## 14. Persistence Mapping

Persistence is divided into separate responsibilities.

### 14.1 Workspace Definitions

Workspace definitions remain file-based and portable.

YAML is the primary representation.

### 14.2 Application Settings

SQLite may store:

- Window position
- Window size
- Always-on-top preference
- Recent workspace
- UI preferences
- Application settings

### 14.3 Runtime State

Runtime execution state should generally remain in memory during execution.

Persistent storage should only be used where there is a clear requirement for historical information.

### 14.4 Logs

Logs should be stored separately from the application database.

Logs must not become the primary mechanism for communication between the backend and Flutter.

---

## 15. Flutter State Management

Flutter requires a reactive state management architecture.

Riverpod is the preferred direction for Aegis 2.0 because the application will eventually maintain several independent but related state domains.

Potential state providers include:

    WorkspaceListProvider
    WorkspaceDetailProvider
    WorkspaceBuilderProvider
    BackendConnectionProvider
    ExecutionStateProvider
    ApplicationSettingsProvider
    DiagnosticsProvider

The final Riverpod architecture must be established during the Flutter foundation phase.

Standard Provider should not be introduced simultaneously with Riverpod.

---

## 16. Technology Decisions Requiring Confirmation

The following decisions must be explicitly confirmed before the corresponding subsystem is implemented.

### 16.1 Flutter State Management

Current direction:

    Riverpod

Reason:

Aegis will require reactive state management for workspace discovery, execution events, backend connection state, builder state, settings, and diagnostics.

### 16.2 Backend API

Current direction:

    FastAPI

FastAPI is suitable for exposing the local backend communication boundary and WebSocket execution events.

The local backend lifecycle remains an implementation decision.

### 16.3 Dependency Graph

Two implementation approaches are possible:

    Option A:
    Lightweight internal DAG implementation

    Option B:
    networkx

The lightweight implementation should be preferred if Aegis only requires basic dependency validation, topological ordering, and cycle detection.

`networkx` should not be introduced solely for convenience if the required graph operations can be implemented cleanly without it.

The final decision should be made before execution-engine implementation.

### 16.4 SQLite Access

The implementation may use:

- Python `sqlite3`
- SQLAlchemy
- Another lightweight persistence layer

The decision should be based on the actual persistence requirements rather than introducing an ORM unnecessarily.

### 16.5 Python Packaging

The implementation must determine how the Python backend is distributed with the Flutter desktop application.

The final solution must allow a normal user to install and run Aegis without manually installing Python or configuring the development environment.

This decision is required before release packaging but does not block the earliest development prototype.

---

## 17. Local Backend Lifecycle

The local Python backend is a component of the Aegis desktop application.

The final desktop lifecycle should conceptually resemble:

    Aegis Application
        |
        +── Flutter Frontend
        |
        +── Python Backend
                |
                +── API
                +── Execution Engine
                +── Providers
                +── State Detection
                +── Persistence

The implementation must define:

1. Backend startup.
2. Backend readiness detection.
3. Local endpoint discovery.
4. Backend shutdown.
5. Backend failure detection.
6. Restart behavior.
7. Port conflict handling.
8. Local access restrictions.

The backend should not be exposed unnecessarily to other machines on the network.

---

## 18. Existing v0.3 → Aegis 2.0 Migration Mapping

The existing v0.3 implementation remains valuable as a reference and historical baseline.

Existing areas include:

    actions/
    core/
    engine/
    ui/
    workspaces/

They should not be deleted immediately.

### 18.1 actions/

v0.3 contains action-specific operating-system operations.

Aegis 2.0 should gradually migrate these responsibilities into providers.

Conceptually:

    v0.3 Action
        ↓
    Aegis 2.0 Provider

The existing implementations should be used as behavioral references where appropriate.

### 18.2 core/

Existing domain models and execution primitives should be reviewed and selectively migrated into the new backend domain architecture.

They must not be copied blindly.

### 18.3 engine/

Existing orchestration concepts provide useful implementation history.

They should be decomposed into:

- Execution
- Reconciliation
- State
- Provider management
- Workspace management

where required by the new architecture.

### 18.4 ui/

The v0.3 Tkinter interface is considered the historical UI implementation.

Aegis 2.0 replaces this desktop presentation layer with Flutter.

The existing UI should not be extended into the new frontend.

### 18.5 workspaces/

Existing YAML workspace definitions should remain useful as migration examples.

Their schema must eventually be adapted to the Aegis 2.0 workspace specification.

No migration should occur until the new schema is implemented and validated.

---

## 19. First Vertical Slice

The first implementation milestone must prove the complete Aegis 2.0 architecture with the smallest practical feature set.

It should not attempt to implement all providers.

The first vertical slice should demonstrate:

    Start Aegis
        ↓
    Flutter Splash
        ↓
    Flutter Workspace Launcher
        ↓
    Discover Demo Workspace
        ↓
    Select Demo Workspace
        ↓
    Flutter sends execution request
        ↓
    Python Backend receives request
        ↓
    Workspace loaded
        ↓
    Workspace validated
        ↓
    Provider resolved
        ↓
    Current State detected
        ↓
    Desired State compared
        ↓
    Reconciliation decision
        ↓
    Resource executed if required
        ↓
    Resource state verified
        ↓
    Runtime event generated
        ↓
    WebSocket event received by Flutter
        ↓
    Progress UI updated
        ↓
    Workspace Ready

The first provider should be intentionally simple.

A suitable first provider may be:

* Folder
* Generic application
* Simple local command

The first vertical slice must prioritize proving the architecture rather than demonstrating complex operating-system integration.

After this slice works, complex providers such as VirtualBox, SSH, Android Emulator, and IDE integration can be added incrementally.

---

## 20. Implementation Milestones

The Aegis 2.0 implementation should proceed incrementally.

### Milestone 1 — Architecture Mapping

Completed by this document.

Deliverable:

```
docs/23_Architecture_to_Implementation_Mapping.md
```

### Milestone 2 — Backend and Frontend Foundation

Establish:

* Backend package structure
* Flutter project structure
* Development configuration
* Basic application startup
* Backend startup mechanism
* Communication boundary

### Milestone 3 — Domain and Workspace Foundation

Implement:

* Workspace model
* Resource model
* Resource configuration
* Desired state
* Dependencies
* Validation
* YAML loading

### Milestone 4 — Provider Foundation

Implement:

* Base provider contract
* Provider registry
* Provider resolution
* Mock/test provider

### Milestone 5 — State and Reconciliation Foundation

Implement:

* Current-state detection
* Desired-state comparison
* Reconciliation decision
* Verification

### Milestone 6 — Execution Engine

Implement:

* Dependency resolution
* Execution plan
* Required/optional resources
* Retry
* Timeout
* Cancellation
* Execution events

### Milestone 7 — First Vertical Slice

Connect:

```
Flutter
  ↕
Backend API
  ↕
Workspace
  ↕
Provider
  ↕
State Detection
  ↕
Reconciliation
  ↕
Execution
  ↕
Verification
  ↕
Flutter Progress UI
```

### Milestone 8 — Workspace Builder

Implement the developer-facing workspace creation and configuration interface.

### Milestone 9 — Real Providers

Incrementally introduce providers such as:

* VS Code
* Windows Terminal
* Browser
* VirtualBox
* SSH
* Android Studio
* Android Emulator
* Generic application
* Generic command

### Milestone 10 — Persistence and Diagnostics

Implement:

* Application settings
* Recent workspaces
* Local metadata
* Diagnostics
* Structured logging
* Error reporting

### Milestone 11 — Testing and Reliability

Expand:

* Unit tests
* Provider tests
* State detection tests
* Reconciliation tests
* API tests
* Flutter tests
* Integration tests
* End-to-end tests

### Milestone 12 — Packaging and Distribution

Implement:

* Production Flutter build
* Python backend packaging
* Windows installer
* Application startup integration
* Release process
* Website integration

---

## 21. Testing Architecture Mapping

Testing must exist at multiple layers.

### 21.1 Domain Tests

Validate:

* Workspace schemas
* Resource schemas
* Dependency rules
* Desired-state definitions
* Invalid configurations

### 21.2 Provider Tests

Providers should be tested independently from the execution engine.

Tests should cover:

* Detection
* Validation
* Reconciliation
* Execution
* Verification
* Failure conditions

### 21.3 State Detection Tests

State detectors should test conditions such as:

* Resource absent
* Resource already ready
* Resource starting
* Resource stopping
* Resource unavailable
* Detection timeout

### 21.4 Reconciliation Tests

Tests must verify that Aegis:

* Does nothing when desired state already exists
* Performs required actions when state differs
* Verifies the resulting state
* Handles failed transitions
* Handles timeouts

### 21.5 Execution Tests

Use mock providers to verify:

* Dependency ordering
* Parallel execution
* Retry
* Timeout
* Required resource failure
* Optional resource failure
* Cancellation

### 21.6 API Tests

Validate:

* Workspace discovery
* Workspace creation
* Workspace retrieval
* Workspace execution
* Execution events
* Error responses

### 21.7 Flutter Tests

Test:

* Launcher
* Workspace selection
* Builder
* Progress UI
* Error states
* Workspace Ready state
* Backend connection failure

### 21.8 End-to-End Tests

End-to-end tests should eventually verify complete real workflows on Windows.

Windows-specific providers must be tested on an actual Windows environment because many provider behaviors cannot be accurately represented by generic CI environments.

---

## 22. Security and Credential Handling

Aegis must not store plaintext credentials inside workspace YAML.

Sensitive information should reference operating-system-managed credentials where possible.

Potential mechanisms include:

* Windows Credential Manager
* SSH key authentication
* OS-managed secrets

Provider subprocess execution must avoid unsafe shell construction.

User-provided arguments should be passed as structured argument lists rather than interpolated into shell commands.

The backend should not expose its local API unnecessarily to external network interfaces.

---

## 23. Architectural Consistency Check

The architecture documents were mapped together as a single system.

The implementation mapping preserves the following consistent direction:

* Flutter is the desktop presentation layer.
* Python is the local orchestration layer.
* Workspaces are developer-defined.
* YAML remains the primary workspace-definition representation.
* SQLite is limited to application-level local persistence.
* Providers encapsulate resource-specific behavior.
* State detection precedes reconciliation.
* Reconciliation precedes execution when state changes are required.
* Execution verifies resulting state.
* WebSockets provide real-time execution events.
* Docker and Kubernetes remain outside the normal desktop runtime.

No implementation change should silently override these architectural boundaries.

If a future implementation requirement conflicts with these principles, the conflict must be resolved explicitly through an architectural decision before implementation proceeds.

---

## 24. Open Implementation Decisions

The following decisions are intentionally separated from the approved architecture.

### 24.1 Flutter ↔ Python Backend Lifecycle

Required decision:

How should the Flutter desktop application start, discover, monitor, and stop the local Python backend?

The decision must cover:

* Startup
* Readiness
* Local endpoint
* Port management
* Shutdown
* Failure recovery
* Security

### 24.2 Riverpod Architecture

Current direction:

```
Riverpod
```

The exact provider/state organization should be finalized during Flutter foundation implementation.

### 24.3 Dependency Graph Implementation

Preferred direction:

```
Lightweight internal DAG implementation
```

Alternative:

```
networkx
```

A dependency should only be introduced if it provides meaningful value over a small internal implementation.

### 24.4 SQLite Access Layer

The implementation must choose between:

* Built-in sqlite3
* SQLAlchemy
* Another justified lightweight solution

The simplest solution satisfying the persistence requirements should be preferred.

### 24.5 Python Backend Packaging

The final distribution architecture must allow ordinary users to install Aegis without manually configuring Python.

This decision becomes mandatory before production packaging.

### 24.6 Workspace Storage Location

Development examples may remain under the repository `workspaces/` directory.

User-created workspaces should be stored in an application-managed user configuration/data directory.

The exact Windows path strategy must be finalized during persistence implementation.

---

## 25. Implementation Rules

The following rules apply to Aegis 2.0 implementation.

### Rule 1 — Do Not Hardcode Workspaces

Workspace-specific values must come from workspace definitions.

### Rule 2 — Do Not Put OS Orchestration in Flutter

Flutter must communicate desired operations to the backend.

### Rule 3 — Do Not Put Provider Logic in the Execution Engine

The execution engine invokes providers rather than implementing their resource-specific behavior.

### Rule 4 — Detect Before Acting

When reliable state detection exists, Aegis must determine current state before executing an operation.

### Rule 5 — Verify After Acting

Successful command execution is not sufficient proof of resource readiness.

### Rule 6 — Respect Dependencies

Dependent resources must not execute before their prerequisites are satisfied.

### Rule 7 — Keep the Core Generic

The orchestration engine must remain independent of individual developer tools.

### Rule 8 — Avoid Unnecessary Dependencies

A dependency must solve a real implementation problem.

### Rule 9 — Preserve Local-First Operation

Aegis must not introduce unnecessary cloud dependencies into local workspace execution.

### Rule 10 — Keep Desktop Runtime Separate from Infrastructure

Docker and Kubernetes must not be introduced into the desktop runtime unless explicitly required by a future architecture decision.

### Rule 11 — Avoid Broad Refactors

Implementation tasks should remain focused and independently verifiable.

### Rule 12 — Preserve Working Behavior Until Replacement Is Verified

Existing v0.3 behavior may be used as a reference until the corresponding Aegis 2.0 implementation is verified.

### Rule 13 — Do Not Modify Architecture Silently

If implementation reveals an architectural problem, stop and document the issue instead of silently changing the architecture.

### Rule 14 — Prefer Small Milestones

Each implementation milestone should produce a testable result.

### Rule 15 — Maintain Clean Git Boundaries

Implementation changes should be committed in logically scoped commits.

---

## 26. Definition of Done for Phase 1

Phase 1 is complete when:

* The approved architecture has been translated into implementation responsibilities.
* The proposed repository structure is defined.
* Flutter responsibilities are explicit.
* Python responsibilities are explicit.
* The Flutter/Python boundary is defined conceptually.
* The local backend lifecycle requirements are identified.
* Domain concepts are mapped.
* Workspace definitions are mapped.
* Provider responsibilities are mapped.
* State and reconciliation responsibilities are mapped.
* Execution responsibilities are mapped.
* Persistence responsibilities are mapped.
* Testing responsibilities are mapped.
* v0.3 components have a migration direction.
* The first vertical slice is explicitly defined.
* Architectural consistency has been checked.
* Open implementation decisions are explicitly identified.
* No production source code is modified as part of Phase 1.

---

## 27. Transition to Phase 2

Phase 2 begins only after the implementation mapping has been reviewed and the decisions required for the backend and frontend foundations have been confirmed.

Phase 2 should not attempt to implement the complete Aegis application.

The first implementation target is the foundation required to prove the architecture:

```
Flutter Desktop
    ↕
Local Python Backend
    ↕
API / Event Boundary
    ↕
Workspace Domain
    ↕
Provider Registry
    ↕
Test Provider
    ↕
State Detection
    ↕
Reconciliation
    ↕
Execution
    ↕
Verification
    ↕
Workspace Ready
```

Only after this vertical slice is functioning should additional providers and advanced Workspace Builder functionality be introduced.

---

## 28. Final Implementation Principle

Aegis 2.0 must be implemented as a platform for developer-defined workspaces, not as a larger collection of predefined automation scripts.

The implementation must therefore remain centered around:

```
Workspace
    ↓
Resources
    ↓
Desired State
    ↓
Current State
    ↓
Reconciliation
    ↓
Provider
    ↓
Execution
    ↓
Verification
    ↓
Workspace Ready
```

The value of Aegis is not that it knows how one particular developer works.

The value of Aegis is that a developer can define how their own workspace should look, and Aegis can reliably determine what is already ready, initialize what is missing, verify the resulting state, and present the complete workspace as ready.

This principle governs the implementation decisions that follow.
