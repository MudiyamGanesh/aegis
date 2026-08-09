# Aegis 2.0 – Workspace Definition Specification

## 1. Purpose

This document defines the structure, semantics, and validation rules for Aegis 2.0 workspace definitions.

A workspace definition describes the environment that a developer wants Aegis to prepare. It defines resources, resource-specific configuration, desired states, dependencies, readiness conditions, and workspace-level settings.

The workspace definition format is designed to be human-readable, portable, version-controllable, and extensible.

A workspace definition shall not assume a particular development workflow. Developers may define workspaces for DevOps, Android development, software development, DSA learning, offline learning, testing, research, or other activities.

---

## 2. Workspace Definition Principles

The workspace definition format follows these principles:

1. A workspace is developer-defined.
2. Resources are optional and user-selected.
3. No resource type is mandatory.
4. Resource configuration is provider-specific.
5. Desired state is explicitly defined.
6. Dependencies are explicitly defined.
7. Readiness conditions may be defined when required.
8. Workspace definitions shall remain portable.
9. Workspace definitions shall be suitable for Git version control.
10. The format shall support future resource providers.
11. A workspace definition shall not contain executable Python code.
12. Invalid workspace definitions shall be rejected before execution.

---

## 3. Definition Format

The initial workspace definition format shall use YAML.

YAML is selected because it provides:

- Human-readable syntax.
- Clear hierarchical structure.
- Native support for lists and mappings.
- Easy manual editing.
- Good compatibility with Python.
- Convenient representation of resource configuration.
- Straightforward version control and diffing.

A workspace definition is stored as a YAML file.

Example:

```text
workspaces/
├── devops.yaml
├── android.yaml
├── dsa.yaml
└── python-learning.yaml
```

The YAML format represents configuration only. Runtime state shall not be stored directly in workspace definition files.

---

## 4. Top-Level Structure

A workspace definition follows this conceptual structure:

```yaml
schema_version: "1.0"

workspace:
  id: devops
  name: DevOps
  description: Development and DevOps workspace

settings:
  ...

resources:
  ...

dependencies:
  ...
```

The top-level sections are:

```text
schema_version
workspace
settings
resources
dependencies
```

Additional sections may be introduced through future schema versions.

---

## 5. Schema Version

Every workspace definition shall specify its schema version.

Example:

```yaml
schema_version: "1.0"
```

The schema version identifies the structure and semantics of the workspace definition.

The schema version is independent of the Aegis application version.

For example:

```text
Aegis Version:
2.0.0

Workspace Schema:
1.0
```

Aegis shall validate the schema version before processing the workspace.

Unsupported schema versions shall result in a clear validation error.

---

## 6. Workspace Metadata

The `workspace` section defines the identity and descriptive information of the workspace.

Example:

```yaml
workspace:
  id: devops
  name: DevOps
  description: Development and DevOps workspace
```

The fields are:

| Field | Required | Description |
|---|---|---|
| `id` | Yes | Unique identifier for the workspace |
| `name` | Yes | Human-readable workspace name |
| `description` | No | Description displayed in the Aegis interface |

The workspace identifier should remain stable after creation because it may be referenced by application state, execution history, or dependencies.

---

## 7. Workspace Identifier

The workspace `id` shall uniquely identify a workspace within the local Aegis installation.

Recommended identifiers use lowercase letters, numbers, and hyphens.

Valid examples:

```text
devops
android-development
python-learning
dsa-practice
college-project
```

The following style should be avoided:

```text
My DevOps Workspace!!!
```

The human-readable name should be used for presentation instead.

Example:

```yaml
workspace:
  id: android-development
  name: Android Development
```

---

## 8. Workspace Settings

The optional `settings` section defines workspace-level behavior.

Example:

```yaml
settings:
  auto_close_on_exit: false
  show_progress: true
  fail_fast: true
```

Workspace settings shall affect orchestration behavior at the workspace level rather than configuring individual resources.

Potential settings include:

```text
Execution behavior
UI behavior
Failure handling
Timeout behavior
Startup behavior
```

Only supported settings shall be accepted by the schema validator.

Unknown settings should produce a validation warning or error according to the schema policy.

---

## 9. Resource Collection

Resources are defined inside the `resources` section.

Example:

```yaml
resources:
  - id: vscode
    type: application
    name: Visual Studio Code

  - id: terminal
    type: terminal
    name: Project Terminal

  - id: ubuntu
    type: virtual_machine
    name: Ubuntu VM
```

Every resource requires a unique identifier within the workspace.

The resource identifier is used when defining dependencies and referencing execution results.

---

## 10. Resource Structure

A resource follows this conceptual structure:

```yaml
- id: resource-id
  type: resource_type
  name: Resource Name

  desired_state: ready

  configuration:
    ...

  readiness:
    ...

  depends_on:
    ...
```

The primary resource fields are:

```text
id
type
name
desired_state
configuration
readiness
depends_on
```

Not every resource requires every field.

---

## 11. Resource Identifier

The resource `id` uniquely identifies a resource within its workspace.

Example:

```yaml
id: android_emulator
```

The identifier should be stable and descriptive.

Recommended:

```text
vscode
aegis_project
android_studio
android_emulator
project_terminal
ubuntu_vm
ubuntu_ssh
github
```

The resource identifier shall be unique within the workspace.

---

## 12. Resource Type

The `type` field identifies the general category of the resource.

Example:

```yaml
type: application
```

Initial resource types may include:

```text
application
project
terminal
browser
android_emulator
virtual_machine
ssh_host
service
file
directory
```

The architecture shall permit additional resource types to be introduced through resource providers.

The workspace format shall not require modification of the overall workspace structure when a new resource provider is introduced.

---

## 13. Resource Name

The `name` field provides a human-readable resource name.

Example:

```yaml
name: Android Emulator
```

The name is primarily used by the Flutter interface and execution events.

It does not need to be unique, although unique names are recommended for clarity.

The resource `id` remains the authoritative identifier.

---

## 14. Desired State

The `desired_state` field defines the state that the developer expects from the resource.

Example:

```yaml
desired_state: ready
```

The exact valid values depend on the resource provider.

Examples include:

```text
running
open
ready
available
reachable
stopped
```

A resource provider may support more specific states.

For example:

```yaml
desired_state: running
```

for a VirtualBox VM.

Another resource may use:

```yaml
desired_state: reachable
```

for an SSH host.

The workspace definition shall not assume that all resources use the same state vocabulary.

---

## 15. Resource Configuration

The `configuration` section contains provider-specific settings.

Example:

```yaml
configuration:
  executable: C:/Program Files/Microsoft VS Code/Code.exe
  project_path: E:/wrkspc/Aegis
```

Another resource may use:

```yaml
configuration:
  machine_name: Ubuntu 26.0.4
  provider: virtualbox
```

Another may use:

```yaml
configuration:
  avd_name: Pixel_8
```

The core workspace parser shall preserve provider-specific configuration without attempting to interpret every field.

The responsible resource provider shall validate and interpret its configuration.

---

## 16. Application Resource

An application resource represents a locally installed application.

Example:

```yaml
- id: vscode
  type: application
  name: Visual Studio Code
  desired_state: running

  configuration:
    executable: C:/Users/home/AppData/Local/Programs/Microsoft VS Code/Code.exe
```

The provider may detect whether the application is already running before attempting to launch it.

The configuration may optionally include:

```text
executable
arguments
working_directory
process_name
window_title
```

The exact supported fields depend on the application provider.

---

## 17. Project Resource

A project resource represents a development project that should be opened or made available.

Example:

```yaml
- id: aegis_project
  type: project
  name: Aegis Project
  desired_state: open

  configuration:
    editor: vscode
    path: E:/wrkspc/Aegis
```

The project provider may verify that the specified project is already open before performing an action.

This prevents unnecessary application launches.

---

## 18. Terminal Resource

A terminal resource represents a shell or terminal environment.

Example:

```yaml
- id: project_terminal
  type: terminal
  name: Project Terminal
  desired_state: available

  configuration:
    directory: E:/wrkspc/Aegis
    profile: PowerShell
```

The terminal provider may support:

```text
working directory
terminal profile
shell
startup command
```

Terminal state detection may have platform-specific limitations. The provider shall therefore expose an appropriate state confidence or verification result when exact state detection is not possible.

---

## 19. Browser Resource

A browser resource represents a browser application or browser target.

Example:

```yaml
- id: github
  type: browser
  name: GitHub
  desired_state: open

  configuration:
    url: https://github.com
```

Another developer may define:

```yaml
- id: documentation
  type: browser
  name: Python Documentation
  desired_state: open

  configuration:
    url: https://docs.python.org/3/
```

Internet access shall never be assumed by Aegis.

A browser resource exists only when explicitly included in the workspace.

---

## 20. Android Studio Resource

An Android Studio resource may be represented as:

```yaml
- id: android_studio
  type: application
  name: Android Studio
  desired_state: running

  configuration:
    executable: C:/Program Files/Android/Android Studio/bin/studio64.exe
```

A separate project resource may define the project to be opened:

```yaml
- id: android_project
  type: project
  name: Mobile Application
  desired_state: open

  configuration:
    editor: android_studio
    path: E:/projects/MobileApplication
```

The two resources may be connected through dependencies when required.

---

## 21. Android Emulator Resource

An Android Emulator resource may be represented as:

```yaml
- id: pixel_8
  type: android_emulator
  name: Pixel 8 Emulator
  desired_state: ready

  configuration:
    avd_name: Pixel_8
```

The provider may perform:

```text
Detect Emulator
    |
    v
Start Emulator if required
    |
    v
Wait for Boot
    |
    v
Verify ADB Device State
    |
    v
Ready
```

The workspace definition does not need to describe the internal boot procedure.

The provider owns that implementation.

---

## 22. Virtual Machine Resource

A Virtual Machine resource may be represented as:

```yaml
- id: ubuntu_vm
  type: virtual_machine
  name: Ubuntu Development VM
  desired_state: running

  configuration:
    provider: virtualbox
    machine_name: Ubuntu 26.0.4
```

The resource provider determines how the VM state is detected and how it is started.

A VM resource does not automatically imply an SSH resource.

If SSH is required, it shall be explicitly defined.

---

## 23. SSH Resource

An SSH resource may be represented as:

```yaml
- id: ubuntu_ssh
  type: ssh_host
  name: Ubuntu SSH
  desired_state: reachable

  configuration:
    host: 10.25.96.234
    port: 22
    username: ram
```

Authentication configuration shall not be stored directly in a publicly shared workspace definition.

Sensitive credentials should be referenced through secure local configuration.

For example:

```yaml
configuration:
  host: 10.25.96.234
  port: 22
  username: ram
  credential_reference: ubuntu_dev_key
```

The exact credential-management mechanism shall be defined by the security architecture.

---

## 24. Service Resource

A service resource represents a local operating-system or development service.

Example:

```yaml
- id: mongodb
  type: service
  name: MongoDB
  desired_state: running

  configuration:
    service_name: MongoDB
```

Another developer may define:

```yaml
- id: docker
  type: service
  name: Docker
  desired_state: running

  configuration:
    service_name: com.docker.service
```

A service shall be managed through a provider appropriate to the host operating system.

---

## 25. File and Directory Resources

A file or directory resource represents a filesystem condition.

Example:

```yaml
- id: project_directory
  type: directory
  name: Project Directory
  desired_state: exists

  configuration:
    path: E:/projects/MyProject
```

A file resource may be:

```yaml
- id: configuration_file
  type: file
  name: Application Configuration
  desired_state: exists

  configuration:
    path: E:/projects/MyProject/config.json
```

Filesystem resources may be used as dependencies for applications or projects.

---

## 26. Dependencies

Resources may depend on other resources.

Dependencies are expressed using `depends_on`.

Example:

```yaml
- id: ubuntu_ssh
  type: ssh_host
  name: Ubuntu SSH
  desired_state: reachable

  depends_on:
    - ubuntu_vm

  configuration:
    host: 10.25.96.234
    port: 22
    username: ram
```

This means Aegis must consider the state of `ubuntu_vm` before attempting to reconcile `ubuntu_ssh`.

Dependencies shall form a directed acyclic graph.

Circular dependencies shall be rejected during validation.

---

## 27. Dependency Example

A complete dependency chain may be:

```text
Ubuntu VM
    |
    v
SSH Host
    |
    v
Remote Development Environment
```

An Android workspace may contain:

```text
Android Studio
       |
       v
Android Project

Android Emulator
       |
       v
Application Testing
```

The workspace definition shall explicitly declare only the dependencies that are meaningful for that workspace.

---

## 28. Readiness Conditions

The optional `readiness` section defines conditions that must be satisfied before a resource is considered ready.

Example:

```yaml
readiness:
  timeout: 120
  retry_interval: 5
```

A provider may support additional conditions.

For example:

```yaml
readiness:
  conditions:
    - type: process_running
      process: emulator.exe

    - type: adb_device_ready
      device: emulator-5554
```

Readiness configuration shall remain provider-specific.

The core engine shall treat readiness as a lifecycle concept without implementing provider-specific checks.

---

## 29. Timeout Configuration

Resources may define operation or readiness timeouts.

Example:

```yaml
readiness:
  timeout: 240
  retry_interval: 5
```

The timeout represents the maximum amount of time that Aegis should wait for the resource to reach its required state.

The provider may terminate the readiness process after the timeout is exceeded.

Timeouts shall be bounded to prevent indefinitely blocked workspace runs.

---

## 30. Retry Configuration

Resources may define retry behavior.

Example:

```yaml
readiness:
  timeout: 240
  retry_interval: 5
  max_attempts: 48
```

The provider shall determine whether retries are meaningful for the specific resource.

Retry behavior should be used for transient conditions such as:

```text
VM boot
SSH startup
Service startup
Android emulator boot
Network availability
```

Retries should not normally be used to conceal permanent configuration errors.

---

## 31. Optional Resources

A resource may be marked as optional.

Example:

```yaml
- id: github
  type: browser
  name: GitHub
  desired_state: open

  settings:
    required: false

  configuration:
    url: https://github.com
```

If an optional resource fails, the workspace may continue depending on workspace failure policy.

Required resources should prevent the workspace from being reported as fully ready when they cannot reach their desired state.

---

## 32. Required Resources

Resources are required by default unless explicitly marked optional.

Example:

```yaml
settings:
  required: true
```

A required resource failure may cause:

```text
Resource Failure
      |
      v
Workspace Not Ready
```

An optional resource failure may produce:

```text
Resource Failure
      |
      v
Workspace Partially Ready
```

The exact failure policy is controlled by the workspace and execution configuration.

---

## 33. Complete Example: DevOps Workspace

The following example demonstrates a workspace containing multiple resource types:

```yaml
schema_version: "1.0"

workspace:
  id: devops
  name: DevOps
  description: Development and DevOps workspace

settings:
  fail_fast: true
  show_progress: true

resources:

  - id: vscode
    type: application
    name: Visual Studio Code
    desired_state: running

    configuration:
      executable: C:/Users/home/AppData/Local/Programs/Microsoft VS Code/Code.exe

  - id: aegis_project
    type: project
    name: Aegis Project
    desired_state: open

    depends_on:
      - vscode

    configuration:
      editor: vscode
      path: E:/wrkspc/Aegis

  - id: terminal
    type: terminal
    name: Aegis Terminal
    desired_state: available

    configuration:
      directory: E:/wrkspc/Aegis
      profile: PowerShell

  - id: ubuntu_vm
    type: virtual_machine
    name: Ubuntu Development VM
    desired_state: running

    configuration:
      provider: virtualbox
      machine_name: Ubuntu 26.0.4

  - id: ubuntu_ssh
    type: ssh_host
    name: Ubuntu SSH
    desired_state: reachable

    depends_on:
      - ubuntu_vm

    configuration:
      host: 10.25.96.234
      port: 22
      username: ram

    readiness:
      timeout: 240
      retry_interval: 5

  - id: github
    type: browser
    name: GitHub
    desired_state: open

    configuration:
      url: https://github.com
```

This is one possible workspace configuration. Aegis shall not treat this configuration as a required template for other developers.

---

## 34. Complete Example: Android Development Workspace

An Android developer may define:

```yaml
schema_version: "1.0"

workspace:
  id: android-development
  name: Android Development
  description: Android application development environment

settings:
  fail_fast: true
  show_progress: true

resources:

  - id: android_studio
    type: application
    name: Android Studio
    desired_state: running

    configuration:
      executable: C:/Program Files/Android/Android Studio/bin/studio64.exe

  - id: mobile_project
    type: project
    name: Mobile Application
    desired_state: open

    depends_on:
      - android_studio

    configuration:
      editor: android_studio
      path: E:/projects/MobileApplication

  - id: pixel_emulator
    type: android_emulator
    name: Pixel 8
    desired_state: ready

    configuration:
      avd_name: Pixel_8

    readiness:
      timeout: 180
      retry_interval: 5

  - id: terminal
    type: terminal
    name: Android Terminal
    desired_state: available

    configuration:
      directory: E:/projects/MobileApplication
```

No VM or SSH configuration is required.

---

## 35. Complete Example: Offline Learning Workspace

A developer may create a completely local workspace:

```yaml
schema_version: "1.0"

workspace:
  id: python-learning
  name: Python Learning
  description: Offline Python learning environment

settings:
  fail_fast: true
  show_progress: true

resources:

  - id: vscode
    type: application
    name: Visual Studio Code
    desired_state: running

    configuration:
      executable: C:/Users/home/AppData/Local/Programs/Microsoft VS Code/Code.exe

  - id: python_project
    type: project
    name: Python Learning Project
    desired_state: open

    depends_on:
      - vscode

    configuration:
      editor: vscode
      path: E:/learning/python

  - id: terminal
    type: terminal
    name: Python Terminal
    desired_state: available

    configuration:
      directory: E:/learning/python
```

This workspace does not require:

```text
Internet
VM
SSH
Browser
Cloud Service
```

Aegis shall initialize only the resources explicitly defined by the developer.

---

## 36. Custom Resource Concept

The architecture shall support custom resource definitions in future versions.

A custom resource may specify:

```yaml
- id: custom_tool
  type: custom
  name: My Development Tool
  desired_state: ready

  configuration:
    provider: my_provider
    ...
```

The custom resource mechanism shall not permit arbitrary executable code inside the workspace YAML.

Custom behavior shall be implemented through approved resource providers or provider extensions.

This maintains a separation between configuration and executable logic.

---

## 37. Validation Rules

Aegis shall validate workspace definitions before execution.

Validation shall include:

```text
Schema version
Workspace identity
Resource identifiers
Resource types
Required fields
Configuration structure
Dependency references
Dependency cycles
Desired states
Readiness configuration
Timeout values
Provider availability
```

Invalid configurations shall prevent execution.

Example validation failure:

```text
Workspace validation failed.

Resource:
ubuntu_ssh

Error:
Dependency 'ubuntu_vm' does not exist.
```

Another example:

```text
Workspace validation failed.

Resource:
pixel_emulator

Error:
Missing required configuration field 'avd_name'.
```

Validation errors should identify the affected workspace, resource, field, and reason whenever possible.

---

## 38. Configuration vs Runtime State

Workspace definition files contain desired configuration.

They shall not store transient runtime state.

The separation is:

```text
Workspace YAML
      |
      v
Desired Configuration

Host Environment
      |
      v
Current State

Workspace Run
      |
      v
Runtime State
```

For example, this should not be permanently written into the workspace definition:

```yaml
current_state: running
```

because the VM may be running at one moment and powered off later.

Current state belongs to runtime detection.

---

## 39. Environment-Specific Configuration

Workspace definitions may need to reference machine-specific resources.

Examples include:

```text
Application installation paths
Project directories
VM names
Android AVD names
SSH hosts
Terminal profiles
```

The architecture should allow environment-specific values without forcing sensitive or machine-specific information into shared workspace files.

Possible future mechanisms include:

```text
Environment variables
Local configuration files
Credential references
Machine profiles
Aegis settings
```

The exact mechanism shall be defined by the security and configuration architecture.

---

## 40. Portability

A workspace definition should be portable whenever its referenced resources are portable.

For example:

```text
Shared Workspace Definition
        |
        +-- Project Path
        +-- Application
        +-- Emulator
        +-- Terminal
```

Machine-specific values may prevent direct execution on another computer.

Therefore, future versions may support variable substitution:

```yaml
configuration:
  path: ${PROJECT_ROOT}/Aegis
```

The variable-resolution mechanism shall be defined separately and shall not be assumed to exist in the initial implementation unless implemented and documented.

---

## 41. Version Control

Workspace definitions are intended to work naturally with Git.

A developer may store:

```text
workspaces/
├── android.yaml
├── devops.yaml
├── dsa.yaml
└── python-learning.yaml
```

inside a Git repository.

This allows workspace configuration to be:

- Versioned.
- Reviewed.
- Shared.
- Reverted.
- Compared between revisions.

Sensitive credentials must not be committed to repositories.

---

## 42. Workspace Creation Through Flutter

The workspace definition format shall also serve as the underlying data model for the Flutter Workspace Builder.

The intended workflow is:

```text
Developer
    |
    v
Create Workspace
    |
    v
Enter Workspace Information
    |
    v
Add Resource
    |
    v
Select Resource Type
    |
    v
Configure Resource
    |
    v
Configure Desired State
    |
    v
Configure Dependencies
    |
    v
Configure Readiness
    |
    v
Validate
    |
    v
Save Workspace
```

The Flutter interface should generate a valid workspace definition rather than introducing a separate configuration model.

---

## 43. Workspace Import and Export

Aegis should support workspace import and export through the same definition format.

Example workflow:

```text
Export
Workspace
   |
   v
YAML File
   |
   v
Git / Backup / Sharing
```

Import:

```text
YAML File
   |
   v
Schema Validation
   |
   v
Provider Validation
   |
   v
Workspace Available in Aegis
```

Imported workspaces shall be validated before becoming executable.

---

## 44. Workspace Definition Lifecycle

The workspace definition lifecycle is:

```text
Create
  |
  v
Edit
  |
  v
Validate
  |
  v
Save
  |
  v
Load
  |
  v
Detect
  |
  v
Reconcile
  |
  v
Execute
```

Changes to a workspace definition shall not automatically modify the running environment unless the developer explicitly starts or applies the workspace.

---

## 45. Architectural Invariants

The following rules shall remain valid throughout Aegis 2.0 development:

1. Workspace definitions shall be developer-configurable.
2. No resource type shall be mandatory.
3. Workspace configuration shall be separate from runtime state.
4. Resource-specific configuration shall remain provider-specific.
5. Resource identifiers shall be unique within a workspace.
6. Dependencies shall reference valid resources.
7. Dependency cycles shall be rejected.
8. Sensitive credentials shall not be stored directly in shared workspace definitions.
9. Workspace definitions shall not contain arbitrary executable code.
10. Workspace definitions shall remain suitable for version control.
11. Invalid workspace definitions shall be rejected before execution.
12. A workspace shall contain only the resources explicitly defined by the developer.
13. The absence of a VM, SSH connection, browser, internet connection, emulator, or other resource shall not be treated as an error when that resource is not defined.
14. New resource providers shall be able to extend the workspace format without redesigning its fundamental structure.

---

## 46. Final Workspace Definition Model

The Aegis 2.0 workspace definition model is summarized as:

```text
Workspace Definition
        |
        +-- Schema Version
        |
        +-- Workspace Metadata
        |
        +-- Workspace Settings
        |
        +-- Resources
        |     |
        |     +-- Identity
        |     +-- Type
        |     +-- Configuration
        |     +-- Desired State
        |     +-- Dependencies
        |     +-- Readiness
        |
        +-- Validation
        |
        v
   Valid Workspace
        |
        v
 State Detection
        |
        v
 Reconciliation
        |
        v
 Workspace Execution
```

The fundamental principle is:

```text
The developer defines the workspace.

The workspace defines the required resources.

Each resource defines its desired state.

The resource provider defines how that state is detected and achieved.

Aegis orchestrates the complete process.
```

This model allows Aegis to serve different developers and workflows without embedding assumptions about specific applications, operating environments, virtual machines, network connectivity, or development methodologies.