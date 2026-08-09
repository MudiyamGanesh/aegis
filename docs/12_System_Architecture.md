# Aegis 2.0 – System Architecture

## 1. Architectural Goals

The architecture of Aegis 2.0 is designed to support a developer-focused workspace orchestration platform rather than a conventional application launcher. The system separates user interaction, workspace management, state detection, execution, verification, persistence, and host-system integration into distinct architectural responsibilities.

The primary architectural goals are defined below.

### 1.1 Workspace-Centric Architecture

Aegis shall treat a workspace as the primary unit of operation.

A workspace represents a desired development environment composed of resources, configurations, dependencies, and required states.

The architecture shall avoid hardcoding individual developer workflows into the orchestration engine. Workspace-specific behavior shall be represented through workspace definitions and resource configuration.

### 1.2 Desired-State Orchestration

The system shall determine the difference between the current environment and the desired workspace state before executing operations.

The general model is:

```text
Workspace Definition
        |
        v
Desired State
        |
        v
Current Environment State
        |
        v
State Reconciliation
        |
        v
Required Operations
        |
        v
Execution
        |
        v
Verification
```

Resources that already satisfy their required state shall not be unnecessarily initialized again.

### 1.3 Separation of Responsibilities

The architecture shall maintain a clear separation between:

- User interface.
- Application communication.
- Workspace management.
- State detection.
- Execution planning.
- Action execution.
- Verification.
- Persistence.
- Host-system integration.

Each component shall have a defined responsibility and shall communicate through explicit interfaces.

### 1.4 UI-Independent Orchestration

The orchestration engine shall operate independently of the Flutter user interface.

The Flutter application shall present workspace state and collect user input, but it shall not contain the core logic responsible for controlling applications, virtual machines, terminals, services, or other host resources.

Workspace execution shall continue when the Aegis interface is minimized.

### 1.5 Reliable State Detection

Aegis shall prefer actual resource-state detection over assumptions based solely on previous actions.

For example, launching VirtualBox shall not automatically imply that the required virtual machine is ready. The system shall independently determine whether the VM is running and whether required readiness conditions such as SSH connectivity have been satisfied.

When reliable state detection is unavailable, the system shall use explicitly defined fallback behavior rather than fragile assumptions.

### 1.6 Resource Dependency Management

The architecture shall support dependencies between workspace resources.

For example:

```text
Ubuntu VM
    |
    v
Ubuntu Boot
    |
    v
SSH Availability
    |
    v
Remote Development Operations
```

A dependent resource shall not be considered ready until its required dependencies have reached their required states.

### 1.7 Observable Execution

Workspace initialization shall expose meaningful execution state to the user interface.

The system shall distinguish between states such as:

- Pending.
- Detecting.
- Ready.
- Starting.
- Waiting.
- Running.
- Failed.
- Skipped.
- Verified.

The UI shall display these states without owning the execution logic.

### 1.8 Safe Failure Handling

A failure in one resource shall not unnecessarily corrupt the entire workspace state.

The execution engine shall distinguish between required and optional resources and shall provide sufficient information for the UI to communicate the failure.

The architecture shall support controlled recovery and retry behavior where appropriate.

### 1.9 Extensibility

The architecture shall allow new resource types and actions to be added without requiring major modifications to the existing orchestration system.

Potential resource categories include:

- Applications.
- Projects.
- Terminals.
- Browsers.
- Virtual machines.
- Remote hosts.
- Services.
- Containers.
- Development tools.
- Network resources.

### 1.10 Platform-Aware System Integration

Aegis initially targets Windows as the host operating system.

The architecture shall isolate Windows-specific functionality behind dedicated system-integration components so that operating-system-specific implementation details do not propagate into the core workspace model.

---

## 2. Architectural Constraints

Aegis 2.0 is subject to several constraints derived from the product vision and the practical requirements of a local developer workstation.

### 2.1 Local-First Operation

Aegis shall primarily operate on the developer's local machine.

Core workspace initialization shall not depend on an external cloud service or remote orchestration platform.

Internet connectivity may be required by individual workspace resources, such as GitHub or other web services, but Aegis itself shall remain functional as a local application.

### 2.2 No AI or LLM Dependency

Aegis shall not depend on external AI APIs, LLM services, or conversational AI systems for its core functionality.

Workspace initialization shall be deterministic and based on explicit workspace definitions, state detectors, dependency rules, and execution logic.

### 2.3 Windows Desktop Integration

The initial implementation shall target Windows desktop environments.

The system must be capable of interacting with resources such as:

- Windows applications.
- Windows Terminal.
- Visual Studio Code.
- Windows filesystem.
- VirtualBox.
- SSH.
- Browser applications.
- Windows processes.
- Windows desktop windows.

Platform-specific operations shall be isolated from the core orchestration model.

### 2.4 Flutter-Based Desktop Interface

Aegis 2.0 shall use Flutter as the primary desktop user-interface technology.

The interface shall support multiple application states, including:

- Startup.
- Workspace selection.
- Workspace initialization.
- Workspace ready.
- Workspace failure.
- Minimized/background operation.
- Workspace creation.
- Workspace configuration.
- Application settings.

The UI shall support compact desktop windows as well as full-screen workspace configuration interfaces.

### 2.5 Persistent Application Process

Aegis shall be capable of starting with Windows and remaining available as a desktop application.

The startup sequence shall launch the Aegis application without automatically initializing a workspace unless the user explicitly enables an appropriate startup configuration.

The intended default behavior is:

```text
Windows Login
      |
      v
Aegis Startup
      |
      v
Compact Launcher
      |
      v
User Selects Workspace
```

### 2.6 Window Management Requirements

The Aegis interface shall support controlled window behavior.

The launcher shall initially appear as a compact window centered on the screen and remain above normal application windows while active.

After a workspace is selected, the initialization interface shall be capable of moving to a compact top-right position while displaying resource-level execution progress.

The user shall be able to minimize Aegis while workspace execution continues independently.

The workspace creation interface shall support a larger, full-screen configuration mode.

### 2.7 UI and Engine Independence

The Flutter interface shall not directly execute operating-system commands.

The UI shall communicate with the application layer through a defined application interface.

The orchestration engine shall remain executable independently of the visual presentation layer for testing, diagnostics, and future interface alternatives.

### 2.8 Resource State Cannot Always Be Determined Reliably

Some operating-system resources do not expose reliable APIs for determining their exact state.

For example, Windows Terminal does not provide a general public interface for reliably determining the working directory of every active terminal tab.

Aegis shall therefore distinguish between:

```text
Known State
Unknown State
```

Unknown state shall not be treated as confirmed readiness.

Fallback behavior shall be explicitly defined for resource types where reliable state detection is unavailable.

### 2.9 Host-Controlled Operations

The Aegis orchestration engine requires direct access to the host operating system.

Therefore, the core host-control engine shall initially execute as a local host process rather than being placed inside a container.

Docker and Kubernetes shall only be introduced where they provide a justified architectural or operational benefit.

### 2.10 Backward Compatibility with the Stable Baseline

Aegis 2.0 is being developed from the stable Aegis 0.3 baseline.

The existing implementation provides historical reference material and validated concepts, but it shall not constrain the new architecture when architectural redesign is justified.

The stable baseline is identified as:

```text
v0.3.0-stable
```

New architectural decisions shall be documented rather than silently modifying the historical design.

---

## 3. Architectural Principles

The following principles govern the design and implementation of Aegis 2.0.

### 3.1 Workspace Before Application

Aegis shall reason about complete workspaces rather than isolated applications.

The primary operation is:

```text
Initialize Workspace
```

rather than:

```text
Launch Application
```

Applications, terminals, virtual machines, browsers, and services are resources within a workspace.

### 3.2 Desired State Before Execution

The system shall determine the desired state and inspect the current state before creating an execution plan.

The execution engine shall not blindly execute every configured action on every initialization request.

### 3.3 Detect Before Act

Aegis shall prefer:

```text
Detect
  |
  v
Compare
  |
  v
Act
  |
  v
Verify
```

over:

```text
Act
  |
  v
Assume Success
```

This principle directly addresses unnecessary application launches, unnecessary VM starts, and unnecessary waiting.

### 3.4 Explicit Dependencies

Resource dependencies shall be represented explicitly.

For example:

```text
VM Running
    |
    v
Guest OS Ready
    |
    v
SSH Available
    |
    v
Remote Action
```

Execution order shall be derived from resource dependencies rather than arbitrary action ordering where possible.

### 3.5 Idempotent Initialization

Initializing an already-ready workspace should have minimal side effects.

Repeated initialization should converge toward the same desired state rather than repeatedly creating duplicate resources or restarting resources unnecessarily.

### 3.6 UI Represents State

The Flutter interface shall represent the state reported by the orchestration engine.

The UI shall not independently infer whether a workspace resource is ready.

### 3.7 Configuration Over Hardcoding

Workspace-specific information shall be represented through configuration and persistent workspace definitions.

The orchestration engine shall remain generic.

### 3.8 Isolation of Platform Dependencies

Windows-specific APIs and commands shall be isolated behind dedicated integration components.

The core workspace model should not depend directly on Windows API implementation details.

### 3.9 Observable Operations

Every significant workspace operation should produce structured execution information suitable for:

- UI updates.
- Logging.
- Debugging.
- Testing.
- Failure analysis.

### 3.10 Testability

Core components shall be designed so that state detection, planning, execution, and verification can be tested independently.

System-level integration tests shall be separated from unit-level logic where direct host interaction is required.

### 3.11 Incremental Evolution

Aegis shall be developed as a sequence of validated architectural increments.

New infrastructure technologies shall be introduced only when their requirements are established.

### 3.12 No Unnecessary Infrastructure

The architecture shall avoid introducing distributed systems, cloud services, containers, or orchestration platforms before they provide a concrete benefit.

The local Aegis application remains the primary system.

---

## 4. System Context

Aegis operates as a local developer workstation application that coordinates resources across the host operating system and associated development environments.

The primary actors and external systems are:

```text
                    Developer
                        |
                        v
                +---------------+
                |     Aegis     |
                | Desktop App   |
                +-------+-------+
                        |
          +-------------+-------------+
          |             |             |
          v             v             v
      Windows       Development    Virtualization
       Host          Software         Layer
          |             |             |
          |             |             +-- VirtualBox
          |             |
          |             +-- VS Code
          |             +-- Terminal
          |             +-- Browser
          |
          +-- Filesystem
          +-- Processes
          +-- Windows APIs
          +-- Services
          |
          v
       Network
          |
          +-- GitHub
          +-- SSH Hosts
          +-- Other Resources
```

### 4.1 Developer

The developer is the primary user of Aegis.

The developer can:

- Launch Aegis.
- Select an existing workspace.
- Monitor workspace initialization.
- Minimize and restore Aegis.
- Create a new workspace.
- Configure workspace resources.
- Modify workspace settings.
- Review initialization results.

### 4.2 Aegis Desktop Application

The Aegis desktop application provides the user-facing interface and coordinates communication with the orchestration backend.

The application contains two major logical responsibilities:

```text
Presentation
    |
    +-- Flutter UI
    +-- Window Management
    +-- User Interaction
    +-- Workspace Visualization

Application / Orchestration
    |
    +-- Workspace Management
    +-- State Detection
    +-- Planning
    +-- Execution
    +-- Verification
```

These responsibilities shall remain separated even though they operate as part of the same local application.

### 4.3 Windows Host

The Windows host is the primary execution environment.

Aegis interacts with the host to inspect and control:

- Running processes.
- Desktop windows.
- Filesystem resources.
- Installed applications.
- Windows Terminal.
- PowerShell.
- System services.
- Network connectivity.

### 4.4 Development Applications

Aegis may manage development applications such as:

- Visual Studio Code.
- Windows Terminal.
- PowerShell.
- Web browsers.
- Git tools.
- Docker-related tools.
- Other developer-configured applications.

Aegis does not assume that every workspace uses the same applications.

### 4.5 Virtualization Environment

VirtualBox represents an external virtualization environment that Aegis may control.

A workspace may require a virtual machine to reach a specific state such as:

```text
Powered Off
Starting
Running
```

Additional readiness conditions may exist beyond the VM power state.

For example:

```text
VM Running
    |
    v
Guest OS Ready
    |
    v
Network Ready
    |
    v
SSH Available
```

### 4.6 Network Resources

A workspace may depend on external network resources.

Examples include:

- GitHub.
- Remote SSH hosts.
- Package repositories.
- Development APIs.
- Web applications.

Aegis shall distinguish between local resource state and network-dependent resource availability.

### 4.7 External Services

External services are not controlled by the Aegis engine unless an explicit integration is implemented.

For example, opening GitHub in a browser is different from managing GitHub itself.

Aegis may initialize the developer's local access to the service without assuming administrative control over the external service.

### 4.8 System Context Boundary

The core Aegis boundary is:

```text
+---------------------------------------------------------+
|                        AEGIS                            |
|                                                         |
|  Flutter UI                                             |
|  Application Layer                                     |
|  Workspace Engine                                      |
|  State Engine                                          |
|  Execution Engine                                      |
|  Verification Engine                                   |
|  Persistence                                           |
|                                                         |
+-------------------------+-------------------------------+
                          |
                          | Host Integration
                          |
+-------------------------v-------------------------------+
|                  External Environment                   |
|                                                         |
| Windows | Applications | VirtualBox | SSH | Browser    |
| Filesystem | Processes | Services | Network Resources  |
|                                                         |
+---------------------------------------------------------+
```

Aegis controls the interaction boundary with the local development environment while remaining separate from the internal implementation of the external applications and services it manages.