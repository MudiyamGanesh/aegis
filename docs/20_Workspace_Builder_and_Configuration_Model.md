# Aegis 2.0 – Workspace Builder and Configuration Model

## 1. Purpose

This document defines how developers create, configure, validate, edit, and manage workspaces in Aegis 2.0.

The Workspace Builder is a core part of Aegis because the application is intended to support arbitrary developer environments rather than a fixed collection of predefined workflows.

A workspace may contain applications, projects, terminals, browsers, virtual machines, SSH hosts, Android emulators, services, files, directories, or other supported resource types.

The configuration system shall therefore be extensible and provider-driven rather than hard-coded around specific development tools.

---

## 2. Workspace Creation Principle

Aegis shall not assume that every developer uses the same development environment.

The developer defines:

```text
What should be available
        |
        v
How it should be configured
        |
        v
What state is required
        |
        v
What depends on what
        |
        v
How readiness should be verified
```

Aegis then converts this definition into an executable workspace model.

The intended workflow is:

```text
Developer
    |
    v
Workspace Builder
    |
    v
Workspace Definition
    |
    v
Validation
    |
    v
Saved Workspace
    |
    v
Execution Engine
```

---

## 3. Workspace Builder Goals

The Workspace Builder shall provide:

- Workspace creation.
- Workspace editing.
- Resource creation.
- Resource configuration.
- Desired-state configuration.
- Dependency configuration.
- Readiness configuration.
- Validation.
- Preview.
- Save.
- Import.
- Export.
- Workspace duplication where practical.

The builder should hide implementation complexity during normal configuration while providing advanced controls for experienced developers.

---

## 4. Workspace Identity

Every workspace shall have a stable identity.

A workspace should contain:

```yaml
id: devops
name: DevOps
description: Development and DevOps environment
```

The `id` should be stable and machine-readable.

The `name` is intended for display in the Flutter interface.

The `description` provides human-readable context.

---

## 5. Workspace Identifier Rules

Workspace identifiers should:

- Be unique.
- Remain stable after creation.
- Use lowercase characters where practical.
- Avoid spaces.
- Avoid operating-system-specific characters.
- Be suitable for file names and API identifiers.

Example:

```text
devops
android-development
python-dsa
networking-lab
```

Invalid examples:

```text
My Workspace!
Android/Development
Workspace:DevOps
```

The builder should validate identifiers before saving.

---

## 6. Workspace Metadata

A workspace may contain metadata such as:

```yaml
id: android-development
name: Android Development
description: Android application development environment
version: 1
```

Metadata may later support:

```text
Workspace migration
Workspace import/export
Configuration compatibility
Version management
```

The metadata model should remain lightweight.

---

## 7. Resource-Centric Configuration

A workspace consists primarily of resources.

Conceptually:

```text
Workspace
    |
    +---- Resource
    |
    +---- Resource
    |
    +---- Resource
    |
    +---- Resource
```

Each resource represents something that Aegis can detect, configure, launch, verify, or manage.

---

## 8. Resource Identity

Every resource shall have a unique identifier within its workspace.

Example:

```yaml
id: vscode
```

or:

```yaml
id: ubuntu_vm
```

Resource identifiers are used for:

- Dependency references.
- Execution events.
- Logs.
- UI state.
- API responses.
- Diagnostics.

Changing a resource identifier may therefore affect existing dependencies and stored execution information.

---

## 9. Resource Types

The architecture should support resource types such as:

```text
application
project
terminal
browser
virtual_machine
ssh_host
android_emulator
service
file
directory
command
```

Additional resource types may be introduced through the provider architecture.

The Workspace Builder should discover supported resource types from the backend capability model where practical.

---

## 10. Application Resource

An application resource represents a desktop application.

Example:

```yaml
type: application
id: vscode
name: Visual Studio Code
```

Configuration may include:

```yaml
executable: C:/Users/home/AppData/Local/Programs/Microsoft VS Code/Code.exe
arguments: []
```

The provider may detect the process, launch the application, and verify its running state.

---

## 11. Project Resource

A project resource represents a development project that should be opened using an application.

Example:

```yaml
type: project
id: aegis_project
name: Aegis Project

path: E:/wrkspc/Aegis
application: vscode
```

The project resource should be able to determine whether the requested project is already open.

This allows Aegis to distinguish:

```text
VS Code is running
```

from:

```text
The requested project is open in VS Code
```

---

## 12. Terminal Resource

A terminal resource represents a developer terminal environment.

Example:

```yaml
type: terminal
id: aegis_terminal
name: Aegis Terminal

working_directory: E:/wrkspc/Aegis
```

Additional configuration may include:

```yaml
profile: PowerShell
arguments: []
```

The provider should use the capabilities available on the target operating system.

The configuration model must not assume that every terminal implementation exposes reliable directory-level state detection.

---

## 13. Browser Resource

A browser resource represents a web destination that should be opened.

Example:

```yaml
type: browser
id: github
name: GitHub

url: https://github.com
```

A browser resource may support:

```text
Open URL
Verify browser process
Verify URL where platform capabilities permit
```

The architecture should not assume that browser tab-level URL detection is always available.

---

## 14. Virtual Machine Resource

A virtual machine resource represents a VM managed by a supported provider.

Example:

```yaml
type: virtual_machine
id: ubuntu_vm
name: Ubuntu Development VM

provider: virtualbox
machine: Ubuntu 26.0.4
desired_state: running
```

The provider may support:

```text
Detect
Start
Stop
Restart
Wait
Verify
```

The builder should expose only operations supported by the selected provider.

---

## 15. SSH Resource

An SSH resource represents a remote host that must be reachable.

Example:

```yaml
type: ssh_host
id: ubuntu_ssh
name: Ubuntu SSH

host: 10.25.96.234
port: 22
username: ram
```

A secure configuration should not store plaintext passwords or private keys directly inside the workspace definition.

Credential references should be used where authentication requires secrets.

---

## 16. Android Emulator Resource

The architecture shall support developers who require Android emulators.

Example:

```yaml
type: android_emulator
id: pixel_emulator
name: Pixel Emulator

avd: Pixel_8_API_35
desired_state: running
```

Readiness may involve:

```text
Emulator Process
      |
      v
ADB Device
      |
      v
Device Online
      |
      v
Android Ready
```

The process being active alone should not necessarily mean that the emulator is ready.

---

## 17. Service Resource

A service resource represents an operating-system or application service.

Example:

```yaml
type: service
id: docker_service
name: Docker Service

service: com.docker.service
desired_state: running
```

The provider may use platform-specific service management mechanisms.

The workspace model should remain platform-neutral wherever practical.

---

## 18. File and Directory Resources

Aegis may support file and directory resources for environments that require specific filesystem structures.

Example:

```yaml
type: directory
id: project_directory
path: E:/wrkspc/Aegis
desired_state: exists
```

File resources may support:

```text
Exists
Created
Updated
```

Destructive file operations should not be enabled implicitly.

---

## 19. Command Resource

A command resource represents a developer-defined command.

Example:

```yaml
type: command
id: install_dependencies
command: pip install -r requirements.txt
working_directory: E:/wrkspc/Aegis
```

Commands require stronger safety controls than passive resources because arbitrary commands can modify the system.

The builder should clearly identify command resources and their execution behavior.

---

## 20. Desired State

Every resource should define a desired state where meaningful.

Examples:

```text
Application       -> RUNNING
Project           -> OPEN
Terminal          -> OPEN
Browser           -> OPEN
Virtual Machine   -> RUNNING
SSH Host          -> REACHABLE
Android Emulator  -> READY
Service           -> RUNNING
Directory         -> EXISTS
```

The desired state is the target condition that reconciliation attempts to achieve.

---

## 21. Optional Resources

Resources may be marked optional.

Example:

```yaml
required: false
```

A failure of an optional resource should not necessarily prevent the workspace from becoming ready.

Example:

```text
✓ VS Code
✓ Terminal
✓ Ubuntu VM
✓ SSH
⚠ GitHub

Workspace:
PARTIALLY READY
```

The final behavior depends on workspace policy.

---

## 22. Resource Dependencies

Resources may depend on other resources.

Example:

```yaml
id: ubuntu_ssh
depends_on:
  - ubuntu_vm
```

This represents:

```text
Ubuntu VM
    |
    v
Ubuntu SSH
```

The dependency system is defined in greater detail in `18_Execution_and_Dependency_Model.md`.

The Workspace Builder shall provide a visual or structured method for configuring dependencies.

---

## 23. Dependency Builder

The builder may present dependencies as:

```text
Resource: Ubuntu SSH

Depends On:

[x] Ubuntu VM
[ ] Terminal
[ ] GitHub
```

The builder should automatically reject:

```text
Self-dependency
Circular dependency
Missing resource reference
Duplicate dependency
```

This prevents invalid workspace definitions from reaching the execution engine.

---

## 24. Readiness Configuration

Some resources become ready immediately after their operation completes.

Others require asynchronous verification.

The configuration model should therefore support readiness policies.

Example:

```yaml
readiness:
  enabled: true
  timeout: 240
  retry_interval: 5
```

A provider may define the actual verification mechanism.

---

## 25. Readiness Examples

Virtual machine:

```text
Start VM
   |
   v
Wait
   |
   v
VM Running
```

SSH:

```text
Start VM
   |
   v
Wait for Network
   |
   v
SSH Reachable
```

Android Emulator:

```text
Start Emulator
   |
   v
Wait
   |
   v
ADB Online
```

Browser:

```text
Open URL
   |
   v
Browser Window Available
```

The builder should expose readiness configuration according to provider capabilities.

---

## 26. Execution Policy

A workspace may contain execution-level settings.

Example:

```yaml
execution:
  fail_fast: true
```

Possible settings include:

```text
Fail Fast
Concurrency
Global Timeout
Default Retry Interval
```

Only stable and necessary settings should be exposed in the initial UI.

---

## 27. Resource Execution Policy

Individual resources may override workspace-level defaults.

Example:

```yaml
execution:
  timeout: 120
  retries: 3
```

This allows resources with different startup characteristics to have appropriate limits.

For example:

```text
VS Code:
10 seconds

Android Emulator:
180 seconds

Virtual Machine:
240 seconds
```

---

## 28. Credentials

Sensitive credentials shall not be stored directly in workspace definitions.

Unsafe:

```yaml
password: mypassword123
```

Preferred:

```yaml
credential_ref: ubuntu_dev_key
```

The actual credential may be stored using an appropriate local credential mechanism.

The backend should resolve credential references only when required.

---

## 29. Credential Security

The workspace configuration should be safe to:

```text
Commit to Git
Export
Back Up
Share
```

without exposing private credentials.

The builder should warn developers when they attempt to place sensitive values directly into configuration.

---

## 30. Environment Variables

Workspace resources may require environment variables.

Example:

```yaml
environment:
  JAVA_HOME: C:/Program Files/Java/jdk
```

Sensitive environment values should use secure references rather than plaintext storage.

The workspace configuration should distinguish:

```text
Normal Configuration
```

from:

```text
Secret Configuration
```

---

## 31. Path Configuration

Many desktop resources require filesystem paths.

The builder should support:

```text
File Picker
Directory Picker
Executable Picker
```

rather than requiring developers to manually type every path.

The selected path should be normalized before being stored.

Example:

```text
E:/wrkspc/Aegis
```

rather than relying on inconsistent slash formats.

---

## 32. Platform-Specific Configuration

Aegis 2.0 initially targets desktop environments with Windows as the primary implementation platform.

However, the workspace model should avoid unnecessary Windows-specific assumptions.

Example:

```yaml
platform:
  windows:
    executable: ...
```

Future platform-specific configuration may support:

```text
Windows
Linux
macOS
```

without requiring the workspace model itself to be redesigned.

---

## 33. Resource Provider Selection

The resource type identifies the general resource category.

The provider identifies how that resource is managed.

Example:

```yaml
type: virtual_machine
provider: virtualbox
```

Another future configuration could be:

```yaml
type: virtual_machine
provider: vmware
```

The Workspace Builder should display provider choices based on installed and supported providers.

---

## 34. Provider Capability Discovery

The backend may expose supported providers and capabilities to the Flutter client.

Example:

```text
Virtual Machine

Available Providers:
✓ VirtualBox
○ VMware
```

The UI should not display providers that the backend cannot use.

Provider discovery may therefore become part of application startup or workspace-builder initialization.

---

## 35. Workspace Validation

Validation should operate at multiple levels.

### Syntax Validation

Checks:

```text
Valid YAML
Correct data types
Required fields
```

### Structural Validation

Checks:

```text
Unique IDs
Valid resource types
Valid references
```

### Semantic Validation

Checks:

```text
Supported provider
Valid desired state
Valid dependencies
Valid readiness configuration
```

### Environment Validation

Checks:

```text
Executable exists
Directory exists
VM exists
Provider available
Required runtime installed
```

The final category may depend on the target workspace and should normally occur before execution rather than blocking workspace definition storage.

---

## 36. Validation Levels

The builder should distinguish between:

```text
Error
Warning
Information
```

Example:

```text
ERROR
Android Emulator
AVD name is required.

WARNING
GitHub
Browser URL cannot be verified at tab level on this platform.

INFO
Ubuntu VM
VirtualBox provider detected.
```

Errors should prevent saving an invalid workspace.

Warnings may allow saving when the configuration remains structurally valid.

---

## 37. Workspace Preview

Before saving, the developer should see a summary.

Example:

```text
Workspace: Android Development

Resources:
7

Applications:
2

Projects:
1

Emulators:
1

Terminals:
1

Dependencies:
3

Optional Resources:
1

Validation:
✓ No errors
⚠ 1 warning
```

This provides a final review before configuration is stored.

---

## 38. Generated Workspace Definition

The visual builder should generate a structured workspace definition.

Example:

```yaml
id: android-development
name: Android Development
description: Android application development environment

resources:

  - id: android_studio
    type: application
    name: Android Studio
    desired_state: running

  - id: android_project
    type: project
    name: Android Project
    path: E:/projects/mobile-app
    application: android_studio
    desired_state: open
    depends_on:
      - android_studio

  - id: pixel_emulator
    type: android_emulator
    name: Pixel Emulator
    avd: Pixel_8_API_35
    desired_state: ready
```

The exact schema may evolve as providers are implemented.

The Workspace Builder should operate on the domain model rather than directly constructing arbitrary YAML strings.

---

## 39. Workspace Model Conversion

The preferred architecture is:

```text
Flutter Builder
       |
       v
Workspace Model
       |
       +---- Validation
       |
       +---- Preview
       |
       +---- Serialization
       |
       v
Workspace Definition
```

When loading an existing workspace:

```text
Workspace Definition
       |
       v
Parser
       |
       v
Workspace Model
       |
       v
Flutter Builder
```

This avoids maintaining separate configuration logic for the visual builder and YAML parser.

---

## 40. Workspace Storage

Workspace definitions should be stored locally.

The initial architecture may use a directory structure such as:

```text
Aegis
└── workspaces
    ├── devops.yaml
    ├── dsa.yaml
    └── android-development.yaml
```

The application should treat these files as user-owned configuration.

The storage location should eventually be configurable.

---

## 41. Database Usage

Aegis does not require a large database for workspace configuration.

Workspace definitions should remain file-based because they are:

- Human-readable.
- Portable.
- Easy to back up.
- Easy to version using Git.
- Easy to export.
- Easy to inspect manually.

A lightweight local database may later be used for:

```text
Application settings
Execution history
Cached metadata
Workspace usage statistics
```

Such a database should not replace the primary workspace definition files unless future requirements justify it.

---

## 42. Workspace Import

The application should support importing workspace definitions.

Possible sources include:

```text
Local YAML File
Git Repository
Workspace Package
```

The imported workspace should pass validation before becoming available in the launcher.

The import process should not execute resources automatically.

---

## 43. Workspace Export

A workspace should be exportable as a portable configuration.

The export should contain:

```text
Workspace Definition
Required Metadata
Provider Configuration
```

It should not contain:

```text
Passwords
Private Keys
Access Tokens
Other Secrets
```

unless explicitly encrypted using a future secure export mechanism.

---

## 44. Workspace Duplication

Developers may want similar environments.

Example:

```text
Python Development
Python Development - Experimental
Python Development - Debug
```

A workspace duplication feature may copy the configuration while generating a new workspace identifier.

Resource IDs should remain internally consistent.

---

## 45. Workspace Versioning

Workspace definitions may contain a schema version.

Example:

```yaml
version: 1
```

This allows Aegis to evolve its configuration model without silently interpreting old configurations incorrectly.

Future schema migrations may transform:

```text
Old Workspace Schema
        |
        v
Migration
        |
        v
Current Workspace Schema
```

---

## 46. Configuration Compatibility

The backend should validate workspace schema versions before loading them.

Unsupported versions should produce a clear error.

Example:

```text
Workspace configuration version 5
is not supported by this Aegis version.

Supported version:
3
```

The application should not attempt unsafe best-effort parsing of incompatible configurations.

---

## 47. Workspace Editing Safety

Editing a workspace should not immediately execute changes.

Example:

```text
Developer changes:
Ubuntu VM -> Running

Current VM:
Powered Off
```

Saving the workspace should update configuration only.

The developer may then choose:

```text
Initialize Workspace
```

to apply the new desired state.

---

## 48. Workspace Builder Navigation

The builder may use a multi-section layout:

```text
Workspace
Resources
Dependencies
Readiness
Execution
Review
```

The developer should be able to move between sections without losing unsaved changes.

Unsaved changes should be tracked.

---

## 49. Unsaved Changes

If the developer attempts to leave the builder with unsaved modifications:

```text
Unsaved Changes

Save changes before leaving?

[Save]
[Discard]
[Cancel]
```

The application should not silently discard workspace configuration.

---

## 50. Configuration Reset

The builder may support resetting unsaved changes.

Reset should affect only the current editing session.

It should not alter the previously saved workspace until the developer confirms the operation.

---

## 51. Resource Ordering in the Builder

The visual order of resources should not automatically define execution order.

Execution order is determined by:

```text
Dependencies
Execution Policy
Scheduler
```

This distinction allows developers to rearrange resources visually without accidentally changing orchestration semantics.

---

## 52. Workspace Templates

Aegis may eventually provide templates for common environments.

Examples:

```text
Python Development
Java Development
Android Development
DevOps
Web Development
Networking Lab
```

Templates should be starting points rather than fixed workflows.

The developer should be able to modify them freely.

---

## 53. Template Safety

Templates should not silently assume installed software or infrastructure.

A template may define:

```text
Recommended VS Code resource
Recommended Python environment
Recommended Terminal
```

but environment validation should determine whether those resources actually exist.

Missing dependencies should be reported clearly.

---

## 54. Custom Resource Extensibility

The architecture should allow future providers and resource types without redesigning the Workspace Builder.

The intended model is:

```text
Resource Type
      |
      v
Provider
      |
      v
Capabilities
      |
      v
Builder Configuration Schema
      |
      v
Execution
```

A new provider should be able to declare the configuration fields required by the builder.

---

## 55. Workspace Configuration API

The backend should expose APIs for:

```text
List Workspaces
Get Workspace
Create Workspace
Update Workspace
Delete Workspace
Validate Workspace
Import Workspace
Export Workspace
```

The Flutter application should use these APIs rather than directly manipulating workspace files.

---

## 56. Builder and Backend Separation

The Flutter Workspace Builder should handle:

```text
Forms
Navigation
User Input
Visual Validation
Preview
```

The Python backend should handle:

```text
Schema Validation
Provider Validation
Persistence
Serialization
Environment Validation
```

This prevents configuration rules from becoming duplicated between frontend and backend.

---

## 57. Configuration Transaction Model

Saving a workspace should behave as a controlled configuration transaction.

Conceptually:

```text
Edit
  |
  v
Validate
  |
  v
Serialize
  |
  v
Write Temporary Configuration
  |
  v
Verify
  |
  v
Replace Existing Configuration
```

This reduces the risk of leaving a corrupted workspace definition after an interrupted write.

---

## 58. Configuration Backup

Before replacing an existing workspace definition, Aegis may optionally create a backup.

Example:

```text
devops.yaml
devops.yaml.bak
```

The backup strategy should remain lightweight and should not create unnecessary files during every execution.

---

## 59. Configuration Integrity

Aegis should detect malformed workspace files before execution.

Possible errors include:

```text
Invalid YAML
Missing workspace ID
Duplicate resource ID
Invalid provider
Circular dependency
Unsupported desired state
Missing required property
```

The UI should present these errors in developer-readable language.

---

## 60. Builder and Execution Separation

The Workspace Builder defines:

```text
Desired State
```

The Execution Engine determines:

```text
How to reach Desired State
```

For example, the builder may specify:

```text
Ubuntu VM
Desired State:
Running
```

The execution engine determines:

```text
VM already running?
    |
    +-- Yes -> Skip
    |
    +-- No -> Start -> Wait -> Verify
```

The developer should not need to manually define the complete execution sequence for common resources.

---

## 61. Builder and State Detection

The builder defines desired state, while state detectors determine actual state.

Example:

```text
Builder:

VS Code Project
Desired:
Open
```

State detector:

```text
Current:
Open
```

Reconciliation:

```text
SKIP
```

Another case:

```text
Current:
Closed
```

Reconciliation:

```text
OPEN
```

This separation keeps workspace configuration declarative.

---

## 62. Configuration Philosophy

The workspace definition should describe:

```text
WHAT should be ready
```

rather than:

```text
EXACTLY WHICH COMMANDS must be executed
```

For example:

Preferred:

```yaml
desired_state: running
```

rather than:

```yaml
command: VBoxManage startvm "Ubuntu 26.0.4"
```

Provider implementations should determine how the desired state is achieved.

This allows the same conceptual workspace model to support different tools and providers.

---

## 63. Advanced Command Escape Hatch

A command resource may still be available when no dedicated provider exists.

This provides an extensibility mechanism for developers.

Example:

```yaml
type: command
command: custom-development-tool --start
```

Command resources should remain explicit and should not be hidden inside ordinary resource definitions.

This preserves clarity and improves security review.

---

## 64. Builder Safety Rules

The Workspace Builder shall follow these rules:

1. Secrets should not be stored directly in workspace definitions.
2. Destructive operations should require explicit configuration.
3. Invalid dependencies should be rejected.
4. Unsupported providers should be rejected.
5. Unsupported desired states should be rejected.
6. Invalid paths should be reported.
7. Configuration changes should not automatically execute resources.
8. Workspace deletion should not delete external resources.
9. Imported workspaces must be validated.
10. Saved configurations should remain structurally valid.

---

## 65. Example: DevOps Workspace

A developer may define:

```text
Workspace:
DevOps

Resources:

1. Visual Studio Code
   Desired: Running

2. Aegis Project
   Desired: Open

3. Windows Terminal
   Desired: Open at Aegis directory

4. Ubuntu Virtual Machine
   Desired: Running

5. Ubuntu SSH
   Desired: Reachable

6. GitHub
   Desired: Open
```

The execution engine determines the appropriate operations based on current state.

---

## 66. Example: Android Development Workspace

Another developer may define:

```text
Workspace:
Android Development

Resources:

1. Android Studio
   Desired: Running

2. Android Project
   Desired: Open

3. Pixel Emulator
   Desired: Ready

4. Terminal
   Desired: Open at project directory
```

No VirtualBox or SSH resources are required.

The workspace architecture remains unchanged.

---

## 67. Example: Offline Learning Workspace

A developer may create a workspace that requires no network resources.

Example:

```text
Workspace:
Offline Python Learning

Resources:

1. VS Code
2. Python Project
3. Terminal
4. Local Documentation Folder
```

No:

```text
Cloud API
Database
Internet Connection
SSH
Virtual Machine
```

is required.

This demonstrates that network connectivity is not a mandatory Aegis dependency.

---

## 68. Example: Networking Laboratory Workspace

A networking-focused workspace may contain:

```text
Workspace:
Networking Lab

Resources:

1. VS Code
2. Wireshark
3. Ubuntu VM
4. SSH Host
5. Terminal
```

Dependencies may be:

```text
Ubuntu VM
    |
    v
SSH Host
```

Other resources may execute independently.

---

## 69. Example: Multi-Application Workspace

A developer may create:

```text
Workspace:
Full Stack Development

Resources:

1. VS Code
2. Project
3. Terminal
4. Browser
5. Database Service
6. Backend Service
7. Frontend Service
```

The execution graph may become:

```text
Database
    |
    +----> Backend
              |
              v
           Frontend

VS Code
   |
   v
Project

Browser
   |
   v
Frontend
```

Aegis should support such dependency relationships without requiring the developer to manually implement orchestration scripts.

---

## 70. Future Extensibility Boundary

The Workspace Builder should be designed so that future resources can be introduced without modifying the fundamental workspace concept.

Potential future resources include:

```text
Docker Container
Kubernetes Context
Cloud Development Environment
Database
Local Server
IDE Workspace
VPN Connection
Serial Device
Network Interface
Development Service
```

These are architectural extension points rather than immediate implementation requirements.

---

## 71. UI Builder Summary

The intended visual builder flow is:

```text
Create Workspace
       |
       v
Workspace Information
       |
       v
Add Resource
       |
       v
Configure Resource
       |
       v
Set Desired State
       |
       v
Set Dependencies
       |
       v
Configure Readiness
       |
       v
Validate
       |
       v
Preview
       |
       v
Save
```

The developer should be able to create a meaningful workspace without writing code.

---

## 72. Configuration Model Invariants

The following rules shall remain stable throughout Aegis 2.0 development:

1. A workspace is a declarative description of a developer environment.
2. Every workspace has a stable identifier.
3. Every resource has a unique identifier within its workspace.
4. Resources define desired states rather than fixed execution scripts whenever practical.
5. Resource dependencies define execution relationships.
6. Provider capabilities determine which operations are supported.
7. Secrets shall not be stored as plaintext workspace configuration.
8. Workspace configuration shall remain primarily local and file-based.
9. Workspace definitions should be portable where practical.
10. Validation shall occur before execution.
11. Invalid dependency graphs shall be rejected.
12. Saving configuration shall not automatically execute it.
13. Workspace deletion shall not implicitly delete external resources.
14. The visual builder and YAML configuration shall use the same underlying domain model.
15. The backend shall remain authoritative for schema and semantic validation.
16. The execution engine shall determine how desired states are achieved.
17. The Workspace Builder shall not become an execution engine.
18. New resource providers should be addable without redesigning the workspace model.
19. Aegis shall support workspaces that require no network connectivity.
20. Aegis shall support workspaces with widely different resource combinations.

---

## 73. Final Configuration Model

The complete configuration relationship is:

```text
                    WORKSPACE
                        |
          +-------------+-------------+
          |             |             |
       Metadata      Resources     Policies
                        |
             +----------+----------+
             |          |          |
          Resource   Resource   Resource
             |          |          |
             v          v          v
        Desired     Desired     Desired
          State       State       State
             |          |          |
             +----------+----------+
                        |
                   Dependencies
                        |
                        v
                  Readiness Rules
                        |
                        v
                  Validation
                        |
                        v
                Workspace Model
                        |
                        v
                 Execution Engine
```

The central configuration principle is:

```text
The developer defines the workspace.

The workspace defines the desired environment.

The providers define how individual resources are controlled.

The execution engine determines what must actually happen.

The state system determines whether the environment is ready.
```

This model allows Aegis 2.0 to evolve from a predefined workspace launcher into a general-purpose developer workspace orchestration platform.