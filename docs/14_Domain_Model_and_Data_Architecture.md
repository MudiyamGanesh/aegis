# Aegis 2.0 – Domain Model and Data Architecture

## 1. Purpose

This document defines the core domain model and data architecture of Aegis 2.0.

Aegis 2.0 is a developer-configurable workspace orchestration platform. A workspace represents the environment required by a developer for a particular task, project, learning activity, or development workflow.

The domain model is therefore designed around workspaces, resources, desired states, current states, dependencies, actions, and verification rather than around a fixed collection of applications.

The model shall remain independent of any specific development workflow. A workspace may contain a single resource or many resources and may require applications, terminals, browsers, Android emulators, virtual machines, SSH hosts, services, filesystems, or other supported resources.

---

## 2. Domain Model Overview

The core Aegis domain model is:

```text
Workspace
    |
    +-- Resources
    |     |
    |     +-- Resource Type
    |     +-- Configuration
    |     +-- Desired State
    |     +-- Current State
    |     +-- Dependencies
    |     +-- Readiness Conditions
    |
    +-- Workspace Configuration
    |
    +-- Workspace Settings
    |
    +-- Execution History
```

The orchestration lifecycle is:

```text
Workspace Definition
        |
        v
Desired State
        |
        v
Current State Detection
        |
        v
State Reconciliation
        |
        v
Execution Plan
        |
        v
Actions
        |
        v
Verification
        |
        v
Workspace State
```

The model deliberately separates what a developer wants from what is currently present on the machine.

---

## 3. Workspace

A Workspace is the primary domain object in Aegis.

A workspace represents a complete developer environment required for a particular activity.

Examples include:

```text
DevOps Workspace
Android Development Workspace
DSA Learning Workspace
Python Learning Workspace
Web Development Workspace
College Project Workspace
Offline Learning Workspace
```

A workspace is not required to contain any particular resource type.

A workspace may contain:

```text
0..N Resources
0..N Dependencies
0..N Configuration Values
```

A conceptual workspace model is:

```text
Workspace
├── id
├── name
├── description
├── resources
├── settings
└── metadata
```

The workspace definition shall describe the desired environment rather than prescribe a rigid execution sequence.

---

## 4. Resource

A Resource represents something that Aegis can detect, configure, start, stop, open, or verify.

Resources are the primary operational objects inside a workspace.

Examples include:

```text
Visual Studio Code
Android Studio
Android Emulator
Windows Terminal
PowerShell
Chrome
Firefox
A Project Directory
Ubuntu Virtual Machine
SSH Host
Docker Service
Local Application
File
Directory
Development Service
```

A resource is conceptually represented as:

```text
Resource
├── id
├── name
├── type
├── configuration
├── desired_state
├── dependencies
└── readiness_conditions
```

The resource model shall not assume that every resource behaves like an executable application.

---

## 5. Resource Types

Aegis shall support resource types through an extensible resource-provider architecture.

Initial resource categories may include:

```text
Application
Project
Terminal
Browser
Android Emulator
Virtual Machine
SSH Host
Service
File
Directory
Custom Resource
```

These categories are examples of supported resource types and shall not form a permanent limit on the platform.

The architecture shall allow additional resource providers to be introduced without rewriting the core workspace engine.

The relationship is:

```text
                    Resource
                        |
                        v
                 Resource Type
                        |
                        v
                Resource Provider
                        |
          +-------------+-------------+
          |             |             |
        Detect        Act          Verify
```

For example:

```text
Virtual Machine
       |
       v
VirtualBox Provider
       |
       +-- Detect VM state
       +-- Start VM
       +-- Stop VM
       +-- Verify readiness
```

Another resource may use a completely different provider:

```text
Android Emulator
       |
       v
Android Emulator Provider
       |
       +-- Detect emulator
       +-- Start emulator
       +-- Verify device state
```

The core orchestration model remains the same.

---

## 6. Resource Configuration

Each resource contains configuration appropriate to its resource type.

Configuration shall be data-driven rather than hardcoded into the workspace engine.

For example, a VS Code resource may contain:

```yaml
type: application
name: Aegis Project
application: vscode
project_path: E:/wrkspc/Aegis
desired_state: ready
```

An Android Emulator resource may contain:

```yaml
type: android_emulator
name: Pixel 8
avd_name: Pixel_8
desired_state: running
```

A VirtualBox resource may contain:

```yaml
type: virtual_machine
name: Ubuntu 26.0.4
provider: virtualbox
machine_name: Ubuntu 26.0.4
desired_state: running
```

An SSH resource may contain:

```yaml
type: ssh_host
name: Ubuntu Development Host
host: 10.25.96.234
port: 22
user: ram
desired_state: reachable
```

The exact configuration schema shall be defined by the workspace definition specification.

---

## 7. Desired State

Desired State represents the condition that a developer expects a resource to reach when the workspace is initialized.

Examples include:

```text
Application
    desired_state: running

Project
    desired_state: open

Terminal
    desired_state: available

Browser
    desired_state: page_open

Android Emulator
    desired_state: running_and_ready

Virtual Machine
    desired_state: running

SSH Host
    desired_state: reachable

Service
    desired_state: running
```

The desired state is defined by the workspace configuration.

Aegis shall not assume that every resource must be running.

For example, a developer may define a resource that must remain stopped, or a file that only needs to exist.

---

## 8. Current State

Current State represents the condition detected on the host environment.

Current state shall be determined through resource-specific state detection mechanisms.

Examples include:

```text
VS Code:
    Project Open

VirtualBox:
    VM Running

Android Emulator:
    Device Ready

SSH:
    Connection Reachable

Terminal:
    State Unknown

Browser:
    Target Page Detected
```

Current state shall not be inferred solely from the fact that an action was previously executed.

The general rule is:

```text
Previous Action
      !=
Confirmed Current State
```

Aegis shall verify the actual environment whenever reliable state detection is available.

---

## 9. State Model

Aegis shall support resource-specific states rather than forcing all resources into a single binary state.

A generic state model may include:

```text
UNKNOWN
NOT_READY
STARTING
RUNNING
READY
STOPPING
STOPPED
FAILED
```

Individual resource providers may define more specific states.

For example, a VirtualBox provider may expose:

```text
VM_NOT_FOUND
VM_POWERED_OFF
VM_STARTING
VM_RUNNING
VM_STOPPING
VM_ERROR
```

An Android Emulator provider may expose:

```text
EMULATOR_NOT_FOUND
EMULATOR_STARTING
EMULATOR_BOOTING
EMULATOR_READY
EMULATOR_OFFLINE
```

The workspace engine shall operate on the provider's normalized state information while allowing resource-specific state details to remain available.

---

## 10. State Detection

State Detection determines the current condition of a resource.

Each resource provider shall define how its state can be detected.

Examples:

```text
VS Code
    -> Window / process inspection

Windows Application
    -> Process / window inspection

VirtualBox VM
    -> VBoxManage

Android Emulator
    -> ADB / emulator state

SSH Host
    -> SSH connectivity

Filesystem
    -> Filesystem APIs

Service
    -> Windows service state

Browser
    -> Window or browser-specific detection
```

State detection must be separated from resource execution.

The conceptual interface is:

```text
Resource Provider
       |
       +-- detect()
       |
       v
Current State
```

Detection shall not modify the resource unless explicitly required by the provider's design.

---

## 11. Reconciliation

Reconciliation determines what must be done to move a resource from its current state toward its desired state.

The process is:

```text
Desired State
      |
      |
      v
Compare
      ^
      |
Current State
      |
      v
Reconciliation Decision
```

Possible outcomes include:

```text
Already Ready
Action Required
Waiting Required
Verification Required
State Unknown
Cannot Reconcile
```

For example:

```text
Desired:
VS Code project open

Current:
VS Code project already open

Result:
No action
```

Another:

```text
Desired:
Ubuntu VM running

Current:
Ubuntu VM powered off

Result:
Start VM
```

Another:

```text
Desired:
SSH reachable

Current:
SSH unavailable
VM already running

Result:
Wait / retry SSH detection
```

Reconciliation is one of the primary mechanisms that makes workspace initialization idempotent.

---

## 12. Action

An Action represents an operation that can change or interact with a resource.

Examples include:

```text
Launch Application
Open Project
Open Folder
Open URL
Start Virtual Machine
Stop Virtual Machine
Start Emulator
Open Terminal
Run Command
Connect Through SSH
Start Service
Create Directory
```

An action is not the same as a resource.

The distinction is:

```text
Resource
    = What the developer wants

Action
    = What Aegis can do

State
    = What currently exists
```

For example:

```text
Resource:
Ubuntu VM

Current State:
Powered Off

Desired State:
Running

Action:
Start VM
```

The action shall be selected as a consequence of reconciliation rather than being blindly executed because it appears in a fixed sequence.

---

## 13. Resource Provider

A Resource Provider contains the implementation required to manage a particular resource type.

A provider may expose operations such as:

```text
detect()
plan()
start()
stop()
verify()
```

A conceptual provider model is:

```text
Resource Provider
│
├── Detection
├── Reconciliation Support
├── Action Execution
└── Verification
```

Examples include:

```text
VS Code Provider
Android Studio Provider
Android Emulator Provider
Terminal Provider
Browser Provider
VirtualBox Provider
SSH Provider
Filesystem Provider
Windows Service Provider
```

The provider architecture allows Aegis to grow without modifying the core orchestration model for every new resource type.

---

## 14. Dependency

A Dependency defines a relationship in which one resource requires another resource or condition to be ready before it can proceed.

For example:

```text
Ubuntu VM
    |
    v
SSH Host
```

The SSH resource depends on the Ubuntu VM reaching an appropriate state.

Another example:

```text
Android Studio
    |
    v
Android Emulator
```

A workspace may require the emulator to be running before a project-specific development operation can begin.

Dependencies may form a directed graph:

```text
Resource A
    |
    v
Resource B
    |
    v
Resource C
```

The execution planner shall use dependency relationships when determining execution order.

The architecture shall detect invalid dependency cycles before execution.

---

## 15. Readiness Condition

A resource being started does not necessarily mean that it is ready.

A Readiness Condition defines the condition that must be satisfied before a resource is considered ready for dependent operations.

For example:

```text
Virtual Machine
    |
    +-- VM power state = RUNNING
    |
    +-- Network available
    |
    +-- SSH reachable
```

An Android Emulator may require:

```text
Emulator process running
        |
        v
ADB device detected
        |
        v
Device state = device
```

A resource may therefore have multiple readiness conditions.

The general model is:

```text
Resource Started
      |
      v
Readiness Conditions
      |
      +-- Condition 1
      +-- Condition 2
      +-- Condition 3
      |
      v
Resource Ready
```

---

## 16. Execution Plan

An Execution Plan represents the operations required to reconcile a workspace with its desired state.

The plan is generated after resource detection and dependency analysis.

The conceptual process is:

```text
Workspace
    |
    v
Detect Resources
    |
    v
Compare States
    |
    v
Resolve Dependencies
    |
    v
Build Execution Plan
```

The plan may contain:

```text
Skip
Start
Open
Wait
Verify
Retry
Fail
```

An example plan may be:

```text
1. Verify VS Code project
2. Open project if required
3. Verify Android Emulator
4. Start emulator if required
5. Wait for emulator readiness
6. Verify development project
7. Mark workspace ready
```

If a resource is already ready, the plan should omit unnecessary operations.

---

## 17. Workspace Run

A Workspace Run represents one attempt to initialize or otherwise operate on a workspace.

A conceptual Workspace Run contains:

```text
WorkspaceRun
├── id
├── workspace_id
├── started_at
├── completed_at
├── status
├── resource_results
└── events
```

A Workspace Run may have states such as:

```text
CREATED
DETECTING
PLANNING
EXECUTING
VERIFYING
READY
PARTIALLY_READY
FAILED
CANCELLED
```

Example:

```text
Workspace Run
    |
    +-- VS Code        READY
    +-- Terminal       READY
    +-- Ubuntu VM      READY
    +-- SSH            READY
    +-- GitHub         READY
    |
    +-- Workspace      READY
```

Workspace Runs provide the runtime model required by the Flutter progress interface.

---

## 18. Execution Event

Execution Events communicate meaningful runtime state changes from the Python backend to the Flutter interface.

Examples include:

```text
workspace.started
resource.detecting
resource.ready
resource.starting
resource.waiting
resource.verifying
resource.failed
resource.skipped
workspace.ready
workspace.failed
```

An event may conceptually contain:

```text
ExecutionEvent
├── id
├── timestamp
├── workspace_run_id
├── resource_id
├── event_type
├── status
├── message
└── metadata
```

The Flutter interface shall consume these events rather than interpreting backend log files.

For example:

```text
Python Backend

resource.starting
        |
        v
Flutter

⟳ Starting Android Emulator...


Python Backend

resource.ready
        |
        v
Flutter

✓ Android Emulator
```

---

## 19. Workspace Lifecycle

The workspace lifecycle is defined as:

```text
IDLE
  |
  v
DETECTING
  |
  v
PLANNING
  |
  v
EXECUTING
  |
  v
VERIFYING
  |
  +----------+
  |          |
  v          v
READY      FAILED
```

A workspace may also reach:

```text
PARTIALLY_READY
CANCELLED
```

when appropriate.

The lifecycle shall be independent of the number or type of resources in the workspace.

For example, a workspace containing only a VS Code project follows the same high-level lifecycle as a workspace containing a VM, SSH host, Android emulator, terminal, and browser.

---

## 20. Domain Relationships

The principal domain relationships are:

```text
Workspace
    |
    +------ contains ------> Resource
                              |
                              +-- has --> Desired State
                              |
                              +-- has --> Current State
                              |
                              +-- has --> Configuration
                              |
                              +-- has --> Dependencies
                              |
                              +-- has --> Readiness Conditions
                              |
                              +-- managed by --> Resource Provider
```

The execution relationships are:

```text
Resource
    |
    v
Current State + Desired State
    |
    v
Reconciliation
    |
    v
Action
    |
    v
Verification
    |
    v
Updated Current State
```

The runtime relationships are:

```text
Workspace
    |
    v
Workspace Run
    |
    +-- Resource Result
    |
    +-- Execution Events
    |
    v
Final Workspace State
```

---

## 21. Example: DevOps Workspace

A DevOps workspace can be represented as one possible configuration rather than as a mandatory Aegis workflow.

```text
DevOps Workspace
│
├── VS Code Project
│   ├── Desired: Project Open
│   └── Path: E:/wrkspc/Aegis
│
├── Windows Terminal
│   ├── Desired: Available
│   └── Directory: E:/wrkspc/Aegis
│
├── Ubuntu VM
│   ├── Desired: Running
│   └── Provider: VirtualBox
│
├── SSH Host
│   ├── Desired: Reachable
│   └── Depends on: Ubuntu VM
│
└── GitHub
    ├── Desired: Page Open
    └── URL: https://github.com
```

The execution engine may determine:

```text
VS Code Project
    -> Already Ready
    -> Skip

Terminal
    -> Not Ready
    -> Open Terminal

Ubuntu VM
    -> Powered Off
    -> Start VM
    -> Wait
    -> Verify Running

SSH
    -> Depends on VM
    -> Wait for SSH
    -> Verify Reachability

GitHub
    -> Page Not Open
    -> Open Browser
    -> Verify
```

The resulting workspace state is:

```text
Workspace
    |
    +-- VS Code       READY
    +-- Terminal      READY
    +-- Ubuntu VM     READY
    +-- SSH           READY
    +-- GitHub        READY
    |
    v
WORKSPACE READY
```

This example demonstrates one possible workspace configuration. Aegis shall not assume that other developers require the same resources.

---

## 22. Example: Android Development Workspace

A different developer may configure an Android workspace.

```text
Android Workspace
│
├── Android Studio
│   └── Desired: Project Open
│
├── Android Project
│   └── Desired: Available
│
├── Android Emulator
│   ├── AVD: Pixel_8
│   └── Desired: Running and Ready
│
└── Terminal
    └── Desired: Available
```

The dependency graph may be:

```text
Android Studio
      |
      v
Android Project

Android Emulator
      |
      v
Emulator Ready

Android Project
      |
      +------ depends on ------> Android Emulator
```

No VM, SSH connection, or internet resource is required unless the developer explicitly adds one.

---

## 23. Example: Offline Learning Workspace

Aegis shall also support minimal workspaces.

For example:

```text
Python Learning
│
├── VS Code
│   └── Project Open
│
├── Python Environment
│   └── Available
│
└── Terminal
    └── Available
```

Such a workspace may have no:

```text
VM
SSH
Browser
Cloud Service
Internet Dependency
```

The orchestration engine shall not attempt to initialize resources that are not part of the workspace.

---

## 24. Persistence Architecture

Aegis uses two primary categories of persistent data.

```text
                    Aegis Data
                        |
             +----------+----------+
             |                     |
             v                     v
     Workspace Definitions    Application Data
             |                     |
             v                     v
        YAML / JSON              SQLite
```

Workspace definitions represent developer-created workspace configurations.

Application data represents information maintained by the Aegis application itself.

---

## 25. Workspace Definition Storage

Workspace definitions should remain portable and version-controllable.

A workspace definition may contain:

```text
Workspace Identity
Resource Definitions
Dependencies
Desired States
Readiness Conditions
Workspace-Level Settings
```

These definitions may be stored as YAML or JSON files.

The format shall support:

- Human readability.
- Version control.
- Portability.
- Manual editing.
- Import and export.
- Workspace sharing.

A workspace definition should not require a database connection to be usable.

---

## 26. SQLite Persistence

SQLite is intended for application-level persistent data rather than replacing workspace configuration files.

Potential SQLite data includes:

```text
Application Settings
User Preferences
Workspace Metadata
Last Selected Workspace
Startup Preferences
UI Preferences
Local Application State
```

Aegis should avoid duplicating the complete workspace definition in SQLite unless a future requirement specifically justifies it.

The workspace definition remains the source of truth for workspace configuration.

---

## 27. Source of Truth

The architecture defines the following source-of-truth boundaries:

```text
Workspace Configuration
        |
        v
YAML / JSON

Application Preferences
        |
        v
SQLite

Current Host State
        |
        v
Resource Providers

Execution Runtime State
        |
        v
Workspace Run
```

The system shall not treat cached execution results as authoritative current resource state.

Current state must be detected from the actual environment whenever reliable detection is available.

---

## 28. Extensibility Model

The domain model is intentionally provider-oriented.

The core engine should not contain resource-specific implementation details such as:

```text
VBoxManage commands
ADB commands
VS Code executable paths
Windows Terminal commands
SSH connection implementation
```

Instead, those responsibilities belong to resource providers.

The intended architecture is:

```text
                    Aegis Core
                        |
          +-------------+-------------+
          |             |             |
          v             v             v
       Workspace      State       Execution
        Model         Model         Model
          |
          v
    Resource Abstraction
          |
    +-----+-----+-----+-----+-----+
    |     |     |     |     |     |
    v     v     v     v     v     v
  VSCode  VM  ADB  SSH  Terminal  Browser
 Provider Provider Provider Provider Provider Provider
```

This allows new resource types to be added without redesigning the workspace model.

---

## 29. Architectural Invariants

The following invariants shall be maintained throughout Aegis 2.0 development.

1. A workspace shall not assume a fixed set of resource types.

2. A resource shall define its own configuration and desired state.

3. Current resource state shall be detected rather than assumed whenever reliable detection is possible.

4. An already-ready resource shall not be unnecessarily initialized.

5. Resource dependencies shall be explicit.

6. Resource-specific implementation shall remain inside resource providers.

7. The workspace engine shall remain independent of the Flutter UI.

8. Workspace definitions shall remain portable and version-controllable.

9. Application persistence shall remain separate from workspace definitions.

10. The absence of a resource shall not be treated as a failure when that resource is not part of the workspace.

11. A workspace may operate without a VM, SSH connection, browser, internet connection, or any other optional resource.

12. New resource types shall be addable without redesigning the core domain model.

---

## 30. Domain Model Summary

The Aegis 2.0 domain model can be summarized as:

```text
                         WORKSPACE
                             |
                    contains 0..N
                             |
                             v
                          RESOURCE
                             |
          +------------------+------------------+
          |                  |                  |
          v                  v                  v
   CONFIGURATION       DESIRED STATE      DEPENDENCIES
                             |
                             |
                    compare with
                             |
                             v
                       CURRENT STATE
                             |
                             v
                       RECONCILIATION
                             |
                             v
                          ACTION
                             |
                             v
                       VERIFICATION
                             |
                             v
                       RESOURCE READY
                             |
                             v
                     WORKSPACE READY
```

The fundamental Aegis 2.0 principle is:

```text
Aegis does not define the developer's workspace.

The developer defines the workspace.

Aegis determines how to make that workspace ready.
```

The core engine therefore provides a generic orchestration model while resource providers provide the implementation required to manage specific developer resources.

This separation allows Aegis to support different development workflows without turning the core application into a collection of hardcoded application-launching rules.