# Aegis 2.0 – Technology Stack and Decisions

## 1. Purpose

This document defines the technology choices for Aegis 2.0 and records the reasoning behind those decisions.

Aegis 2.0 is designed as a local-first developer workspace orchestration application. The technology stack therefore prioritizes reliable local system integration, a responsive desktop interface, maintainable architecture, testability, and incremental development.

Technologies that are not required by the current product requirements shall not be introduced solely for demonstration purposes.

---

## 2. Technology Stack Overview

The initial Aegis 2.0 technology stack is defined as follows:

| Layer | Technology | Primary Responsibility |
|---|---|---|
| Desktop UI | Flutter / Dart | User interface and window management |
| Orchestration Backend | Python | Workspace orchestration and host-system control |
| Local Application API | FastAPI | Communication between Flutter and Python |
| Real-Time Events | WebSocket | Workspace execution and progress updates |
| Local Persistence | SQLite | Application settings and persistent metadata |
| Workspace Definitions | YAML / JSON | Portable workspace configuration |
| Host Integration | Windows APIs, subprocess, PowerShell | Windows resource interaction |
| Virtualization | VirtualBox | Virtual machine management |
| Remote Connectivity | SSH / Paramiko | Remote host and VM connectivity |
| Source Control | Git | Version control |
| Repository Hosting | GitHub | Source hosting, collaboration, releases, and project history |

The stack is intentionally divided between the desktop application and the website/distribution infrastructure.

---

## 3. Desktop User Interface

### 3.1 Decision

Flutter with Dart is selected as the primary desktop UI framework for Aegis 2.0.

### 3.2 Rationale

The Aegis interface requires more than a conventional application window. It must support multiple UI states and controlled window behavior.

Required UI capabilities include:

- Compact startup window.
- Centered launcher.
- Always-on-top behavior.
- Workspace selection.
- Top-right workspace initialization panel.
- Resource-specific progress indicators.
- Success and failure states.
- Minimize and restore behavior.
- Full-screen workspace creation interface.
- Workspace configuration screens.
- Application settings.
- Responsive visual components.

Flutter provides a unified UI framework capable of supporting these requirements while maintaining a structured widget-based architecture.

### 3.3 UI Responsibility

Flutter is responsible for:

- Rendering the application interface.
- Receiving user input.
- Displaying workspace state.
- Displaying execution progress.
- Displaying resource status.
- Managing UI navigation.
- Managing desktop window presentation.

Flutter shall not contain the core host-system orchestration logic.

---

## 4. Python Orchestration Backend

### 4.1 Decision

Python is selected as the primary Aegis orchestration backend.

### 4.2 Rationale

The existing Aegis implementation is already based on Python, and Python is well suited to the system-level operations required by Aegis.

The backend needs to interact with:

- Windows processes.
- Windows APIs.
- Filesystem resources.
- PowerShell.
- Subprocesses.
- VirtualBox.
- SSH.
- Network resources.
- Development applications.
- Host-system state.

Python also provides a mature ecosystem for automation, testing, networking, system administration, and application development.

### 4.3 Backend Responsibility

The Python backend is responsible for:

- Workspace management.
- Workspace loading.
- Workspace validation.
- State detection.
- State reconciliation.
- Dependency resolution.
- Execution planning.
- Action execution.
- Resource verification.
- Error handling.
- Logging.
- Runtime events.

The backend shall remain independent of the Flutter presentation layer.

---

## 5. Local Application API

### 5.1 Decision

A local API will be used as the primary communication boundary between the Flutter client and the Python backend.

FastAPI is selected as the initial API framework.

### 5.2 Rationale

A defined API boundary prevents the Flutter application from becoming tightly coupled to Python implementation details.

The API provides a clear contract between:

```text
Flutter Client
      |
      | Local API
      v
Python Backend
```

This separation also makes the backend independently testable and allows the UI to evolve without rewriting the orchestration engine.

### 5.3 Local-Only Operation

The initial API is intended to operate locally on the developer's machine.

The API shall not require a remote server or cloud infrastructure for normal Aegis operation.

The initial architecture is therefore:

```text
Windows Host
|
+-- Flutter Application
|
+-- Python Backend
|     |
|     +-- Local API
|     +-- Workspace Engine
|     +-- State Engine
|     +-- Execution Engine
|
+-- Host Resources
```

---

## 6. Real-Time Communication

### 6.1 Decision

WebSocket communication will be used for real-time workspace execution events.

### 6.2 Rationale

Workspace initialization is not an instantaneous request-response operation.

A workspace may require:

- Application startup.
- VM startup.
- Guest OS boot.
- Network initialization.
- SSH readiness.
- Service startup.
- State verification.

The Flutter interface therefore needs continuous execution updates.

The communication model is:

```text
Flutter
   |
   | Start Workspace
   v
Python Backend
   |
   +-- Detecting
   +-- Starting
   +-- Waiting
   +-- Verifying
   +-- Ready
   |
   | WebSocket Events
   v
Flutter
```

Example events may include:

```text
workspace.started
resource.detecting
resource.starting
resource.waiting
resource.ready
resource.failed
workspace.completed
workspace.failed
```

The exact event schema will be defined during the API architecture phase.

---

## 7. Local Persistence

### 7.1 Decision

SQLite is selected as the initial local persistence technology.

### 7.2 Rationale

Aegis requires only a small amount of persistent application data.

Potential persisted information includes:

- Application settings.
- User preferences.
- Workspace metadata.
- Last selected workspace.
- Startup configuration.
- UI preferences.
- Optional workspace management metadata.

Aegis does not require a database server for these operations.

SQLite provides:

- Local storage.
- No external database service.
- Low operational overhead.
- Transaction support.
- Structured queries.
- Easy backup and portability.
- Suitable performance for a desktop application.

### 7.3 Database Boundary

SQLite shall not automatically become the storage location for every Aegis object.

The architecture distinguishes between:

```text
Workspace Definition
        |
        v
YAML / JSON
        |
        +-- Portable
        +-- Version-controlled
        +-- Developer-editable


Application State
        |
        v
SQLite
        |
        +-- Preferences
        +-- Metadata
        +-- Runtime-independent configuration
```

The database schema shall be introduced only for data that benefits from structured persistence.

---

## 8. Workspace Definition Format

### 8.1 Decision

Workspace definitions will initially use YAML or JSON.

### 8.2 Rationale

Aegis is intended to allow developers to create and maintain their own workspaces.

Workspace definitions should therefore be:

- Human-readable.
- Portable.
- Version-controllable.
- Easy to edit.
- Independent of the application database.
- Suitable for Git-based workflows.

A workspace may conceptually be represented as:

```yaml
workspace:
  name: DevOps

resources:
  - type: vscode
    project: E:/wrkspc/Aegis

  - type: terminal
    directory: E:/wrkspc/Aegis

  - type: virtual_machine
    name: Ubuntu 26.0.4
    desired_state: running

  - type: ssh
    host: 10.25.96.234
    port: 22
    user: ram

  - type: browser
    url: https://github.com
```

The exact workspace schema will be defined separately.

---

## 9. Host Integration

### 9.1 Decision

The Aegis backend will use native Windows capabilities and established system interfaces for host integration.

These include:

- Windows APIs.
- `ctypes`.
- `subprocess`.
- PowerShell.
- Native command-line utilities.
- Filesystem APIs.
- VirtualBox CLI.
- SSH libraries.

### 9.2 Rationale

Aegis must control and inspect resources that exist on the host operating system.

Examples include:

```text
Windows
|
+-- Processes
+-- Windows
+-- Applications
+-- Filesystem
+-- Terminal
+-- VirtualBox
+-- Network
+-- Services
```

These resources cannot be treated as remote application services because they are part of the developer's workstation.

Platform-specific code shall remain isolated inside host-integration components.

---

## 10. VirtualBox Integration

### 10.1 Decision

VirtualBox will remain an external host resource controlled by the Python backend.

### 10.2 Rationale

Aegis may need to:

- Detect VM state.
- Start a VM.
- Wait for guest readiness.
- Verify network availability.
- Verify SSH connectivity.

The existing Aegis implementation already established VirtualBox integration through `VBoxManage`.

Aegis 2.0 shall extend this integration through state-aware orchestration rather than treating VM startup as a fixed-duration action.

The intended model is:

```text
Detect VM
    |
    +-- Already Running
    |       |
    |       v
    |   Verify Readiness
    |
    +-- Powered Off
            |
            v
        Start VM
            |
            v
        Detect State
            |
            v
        Verify Readiness
```

---

## 11. SSH Integration

### 11.1 Decision

SSH will remain part of the host integration and resource verification layer.

Paramiko may be used where programmatic SSH connectivity is required.

### 11.2 Rationale

Aegis may need to determine whether a remote host or virtual machine is actually accessible rather than assuming that a successful VM start means the guest environment is ready.

The readiness sequence may therefore be:

```text
VM Running
    |
    v
Network Available
    |
    v
SSH Reachable
    |
    v
Resource Ready
```

SSH verification shall remain independent of the VM power-state detector.

---

## 12. Git

### 12.1 Decision

Git is the primary version-control system for Aegis development.

### 12.2 Responsibilities

Git will be used for:

- Source-code version control.
- Architecture history.
- Documentation history.
- Feature branches.
- Release tags.
- Rollback.
- Development milestones.

The project will continue using structured commit history and version tags.

---

## 13. GitHub

### 13.1 Decision

GitHub is the primary repository and project-hosting platform.

### 13.2 Responsibilities

GitHub will provide:

- Source-code hosting.
- Git repository management.
- Releases.
- Issue tracking.
- Documentation access.
- Project history.
- Portfolio visibility.
- Collaboration capabilities.

The Aegis repository is intended to become the primary public representation of the completed project.

The repository may remain private during active development and may be made public when the project reaches an appropriate release state.

---

## 14. Aegis Website

### 14.1 Decision

The Aegis website is considered a separate system from the Aegis desktop application.

Its primary purpose is expected to include:

- Project introduction.
- Documentation.
- Installation instructions.
- Application download.
- Release information.
- Source repository access.
- Project information.

The website shall not be treated as a required runtime dependency of the desktop application.

### 14.2 Desktop Independence

The intended relationship is:

```text
Aegis Website
      |
      +-- Documentation
      +-- Download
      +-- Releases
      +-- GitHub
      |
      v
Aegis Desktop Application
      |
      v
Local Workspace Orchestration
```

After installation, normal Aegis workspace initialization shall not depend on the website being available.

---

## 15. Cloud Services

### 15.1 Decision

Cloud database services such as Supabase or Firebase are not part of the initial Aegis desktop architecture.

### 15.2 Rationale

The core Aegis application is local-first and does not require:

- Cloud synchronization.
- Remote workspace execution.
- User authentication.
- Online workspace storage.
- Cloud-hosted application state.

Introducing a cloud database at this stage would add infrastructure without solving a current product requirement.

### 15.3 Future Consideration

A cloud backend may be evaluated later if the Aegis ecosystem requires features such as:

- User accounts.
- Workspace sharing.
- Community workspace repositories.
- Cloud synchronization.
- Remote configuration.
- Download analytics.
- User feedback systems.

Such functionality shall be treated as a future architectural expansion rather than a dependency of Aegis 2.0 core operation.

---

## 16. Docker

### 16.1 Decision

Docker is not required inside the Aegis desktop application's initial runtime architecture.

### 16.2 Rationale

The Aegis backend requires direct access to the Windows host.

Containerizing the host-control engine would introduce unnecessary complications when interacting with:

- Windows desktop windows.
- Local applications.
- VirtualBox.
- Host processes.
- Windows Terminal.
- Local filesystem resources.

Docker may instead be used for website or infrastructure components where containerization provides a concrete operational benefit.

---

## 17. Kubernetes

### 17.1 Decision

Kubernetes is not part of the initial Aegis desktop architecture.

### 17.2 Rationale

Aegis 2.0 is a local desktop application and does not initially contain a distributed service architecture that requires Kubernetes.

Kubernetes may become relevant to future website or backend infrastructure if the system eventually develops multiple independently deployed services that justify container orchestration.

Kubernetes shall not be introduced solely to demonstrate knowledge of Kubernetes.

---

## 18. Explicitly Excluded Technologies

The following technologies are explicitly excluded from the initial Aegis 2.0 core architecture:

- External AI APIs.
- LLM services.
- Voice-assistant services.
- Cloud databases.
- Remote orchestration services.
- Docker-based execution of the local host-control engine.
- Kubernetes-based deployment of the desktop application.

This list may change only when a new product or architectural requirement justifies the change.

---

## 19. Technology Decision Summary

The current decisions are summarized below.

| Technology | Decision | Role |
|---|---|---|
| Flutter | Selected | Desktop UI |
| Dart | Selected | Flutter application language |
| Python | Selected | Orchestration backend |
| FastAPI | Selected | Local application API |
| WebSocket | Selected | Real-time execution events |
| SQLite | Selected | Local persistent application data |
| YAML / JSON | Selected | Workspace definitions |
| Windows APIs | Selected | Host integration |
| PowerShell | Selected | Windows automation |
| VirtualBox | Selected | Virtual machine integration |
| Paramiko / SSH | Selected | SSH connectivity |
| Git | Selected | Version control |
| GitHub | Selected | Repository and releases |
| Website | Separate system | Distribution and documentation |
| Supabase | Deferred | No current desktop requirement |
| Firebase | Deferred | No current desktop requirement |
| Docker | Deferred for desktop | Potential website/infrastructure use |
| Kubernetes | Deferred | Potential future infrastructure use |
| AI / LLM | Excluded | Not required by product vision |

---

## 20. Architectural Decision Principle

Technology selection in Aegis 2.0 follows a requirement-driven approach.

A technology shall be introduced when it provides a clear solution to an identified problem.

The project shall avoid introducing infrastructure merely because it is popular, because it appears in modern application stacks, or because it increases the apparent complexity of the project.

The intended architecture is therefore:

```text
                    AEGIS 2.0
                        |
        +---------------+---------------+
        |                               |
        v                               v
   Flutter Client                Python Backend
        |                               |
        |                         Local API
        |                               |
        |                    +----------+----------+
        |                    |                     |
        |                    v                     v
        |             Workspace Engine      State Engine
        |                    |                     |
        |                    +----------+----------+
        |                               |
        |                               v
        |                       Host Integration
        |                               |
        |              +----------------+----------------+
        |              |                |               |
        |              v                v               v
        |           Windows          VirtualBox        SSH
        |              |                |               |
        |              +----------------+---------------+
        |                               |
        +-------- Real-Time Events -----+
                        |
                        v
                 Developer Interface

Persistence:
    SQLite  → application metadata and settings
    YAML/JSON → workspace definitions

Development:
    Git → version control
    GitHub → repository and releases

Distribution:
    Website → documentation and application distribution
```

This technology stack forms the baseline for subsequent Aegis 2.0 architecture decisions. Future technologies shall be evaluated against the requirements established in this document rather than introduced independently.