# Aegis 2.0 – Provider and Plugin Architecture

## 1. Purpose

This document defines the provider architecture used by Aegis 2.0 to support different resource types and external development tools.

Aegis is intended to work with developer-created workspaces containing different combinations of applications, projects, terminals, browsers, virtual machines, SSH hosts, Android emulators, services, files, directories, and other resources.

A fixed implementation for every possible developer tool would make the system difficult to maintain and extend. Therefore, Aegis separates the general orchestration engine from resource-specific provider implementations.

---

## 2. Provider Architecture Principle

The execution engine should understand the concept of a resource without needing to understand every tool used to manage that resource.

The architecture is:

```text
Workspace
    |
    v
Resource Definition
    |
    v
Resource Type
    |
    v
Provider
    |
    v
Platform / External Tool
```

For example:

```text
Virtual Machine
      |
      v
VirtualBox Provider
      |
      v
VBoxManage
```

Another example:

```text
Android Emulator
      |
      v
Android Emulator Provider
      |
      v
ADB / Emulator Tools
```

The execution engine should interact with providers through stable interfaces rather than directly invoking external tools.

---

## 3. Why Providers Are Required

Developer environments are highly variable.

One developer may use:

```text
VS Code
VirtualBox
Ubuntu
SSH
Windows Terminal
```

Another may use:

```text
Android Studio
Android Emulator
Gradle
Local Services
```

Another may use:

```text
Visual Studio
IIS
SQL Server
PowerShell
```

Aegis should support these environments without modifying the core execution engine for every new tool.

Providers create a boundary between:

```text
Generic Orchestration
```

and:

```text
Resource-Specific Operations
```

---

## 4. Provider Responsibilities

A provider is responsible for understanding how a particular resource type is controlled on the host system.

Typical provider responsibilities include:

- Detecting resource state.
- Starting a resource.
- Stopping a resource where supported.
- Waiting for readiness.
- Verifying desired state.
- Reporting errors.
- Reporting capabilities.
- Normalizing external tool output.
- Translating provider-specific failures into Aegis results.

A provider should not control workspace scheduling.

---

## 5. Provider Non-Responsibilities

Providers should not be responsible for:

- Selecting workspaces.
- Building dependency graphs.
- Scheduling unrelated resources.
- Managing Flutter UI state.
- Determining overall workspace readiness.
- Persisting application-level settings.
- Managing other providers.
- Implementing the global execution policy.

Those responsibilities belong to higher-level Aegis components.

---

## 6. Provider Layer

The conceptual architecture is:

```text
+------------------------------------------------+
| Workspace / Execution Engine                   |
+------------------------------------------------+
                     |
                     v
+------------------------------------------------+
| Provider Registry                              |
+------------------------------------------------+
                     |
          +----------+----------+
          |          |          |
          v          v          v
     Application   Project   VirtualMachine
      Provider     Provider     Provider
          |          |          |
          v          v          v
       Windows    VS Code    VirtualBox
```

The provider registry resolves the correct implementation for each resource.

---

## 7. Provider Interface

Providers should expose a common conceptual interface.

Example:

```python
class ResourceProvider:
    def detect(self, resource):
        ...

    def start(self, resource):
        ...

    def verify(self, resource):
        ...

    def stop(self, resource):
        ...
```

Not every provider must implement every operation.

Unsupported operations should be represented explicitly rather than silently ignored.

---

## 8. Provider Capabilities

Each provider should expose its supported capabilities.

Example:

```text
VirtualBox Provider

detect
start
stop
restart
wait
verify
```

Example:

```text
Browser Provider

detect
start
verify
```

Example:

```text
Directory Provider

detect
verify
```

The execution engine should inspect capabilities before requesting an operation.

---

## 9. Capability Model

A capability model may conceptually contain:

```text
DETECT
START
STOP
RESTART
WAIT
VERIFY
```

Future capabilities may include:

```text
CREATE
DELETE
CONNECT
DISCONNECT
UPDATE
HEALTH_CHECK
```

New capabilities should only be introduced when they have a clear orchestration requirement.

---

## 10. Provider Resolution

A resource may specify a provider explicitly.

Example:

```yaml
type: virtual_machine
provider: virtualbox
```

The provider registry resolves:

```text
virtual_machine + virtualbox
              |
              v
VirtualBoxProvider
```

For resource types with a single default provider, the provider may be inferred.

Example:

```yaml
type: directory
```

may automatically use:

```text
LocalDirectoryProvider
```

Explicit provider configuration should remain available for resources with multiple implementations.

---

## 11. Provider Registry

The provider registry maintains available providers.

Conceptually:

```text
ProviderRegistry

application
    -> WindowsApplicationProvider

project
    -> ProjectProvider

terminal
    -> WindowsTerminalProvider

browser
    -> BrowserProvider

virtual_machine + virtualbox
    -> VirtualBoxProvider

ssh_host
    -> SSHProvider

android_emulator
    -> AndroidEmulatorProvider
```

The registry should provide deterministic provider resolution.

---

## 12. Provider Registration

Providers may be registered during backend startup.

Example:

```text
Backend Startup
      |
      v
Initialize Provider Registry
      |
      v
Register Built-in Providers
      |
      v
Detect Provider Availability
      |
      v
Backend Ready
```

Provider initialization should not unnecessarily delay the application's launcher.

Environment-specific validation can occur when a provider is required.

---

## 13. Built-In Providers

The initial Aegis implementation may contain built-in providers such as:

```text
Windows Application Provider
VS Code Project Provider
Windows Terminal Provider
Browser Provider
VirtualBox Provider
SSH Provider
Android Emulator Provider
Windows Service Provider
File Provider
Directory Provider
Command Provider
```

These providers should be implemented incrementally.

The architecture should not require every provider to exist before the application can run.

---

## 14. Provider Availability

A provider can be:

```text
AVAILABLE
UNAVAILABLE
MISCONFIGURED
UNKNOWN
```

Example:

```text
VirtualBox Provider
Status: AVAILABLE
```

or:

```text
VirtualBox Provider
Status: UNAVAILABLE
Reason: VBoxManage.exe not found
```

Provider availability should be reported clearly when a workspace requires that provider.

---

## 15. Provider Validation

Before executing a resource, the provider should validate its configuration.

Example:

```text
VirtualBox Provider

Machine:
Ubuntu 26.0.4

Validation:
✓ VBoxManage available
✓ VM exists
```

Another case:

```text
Validation:
✗ VM 'Ubuntu-Test' not found
```

A provider validation failure should be distinguishable from a runtime execution failure.

---

## 16. Provider State Detection

Providers may use different mechanisms to detect state.

Examples:

```text
Application
    -> Windows process detection

VS Code Project
    -> Window detection

VirtualBox
    -> VBoxManage

SSH
    -> Network connection

Android Emulator
    -> ADB

Directory
    -> Filesystem APIs
```

The execution engine should receive normalized state information.

---

## 17. State Normalization

Provider-specific states should be converted into Aegis-level states.

Example:

```text
VirtualBox:
VM_POWERED_OFF
VM_RUNNING
VM_STARTING
```

may become:

```text
NOT_READY
READY
STARTING
```

Another example:

```text
ADB:
device
offline
```

may become:

```text
READY
NOT_READY
```

The exact normalization rules depend on the resource model.

---

## 18. Provider Execution

When reconciliation determines that an operation is required:

```text
Reconciliation
      |
      v
Decision: START
      |
      v
Provider.start()
      |
      v
External Tool
      |
      v
Provider Result
      |
      v
Verification
```

The provider should return a structured result rather than raw command output.

---

## 19. Provider Result

A provider result may contain:

```text
success
status
message
resource_state
error_code
details
elapsed_time
```

Example:

```text
success: true
status: started
resource_state: STARTING
message: Ubuntu VM start command completed
```

The execution engine can then decide whether further waiting or verification is required.

---

## 20. Provider Errors

Provider errors should be classified when practical.

Examples:

```text
CONFIGURATION_ERROR
PROVIDER_UNAVAILABLE
RESOURCE_NOT_FOUND
PERMISSION_ERROR
EXECUTION_ERROR
TIMEOUT
CONNECTION_ERROR
VERIFICATION_ERROR
UNSUPPORTED_OPERATION
```

This allows the UI to display meaningful diagnostics.

---

## 21. Provider Error Boundary

External tool failures should not leak raw implementation details into the core execution engine.

For example:

```text
VBoxManage:
VBOX_E_OBJECT_NOT_FOUND
```

may be normalized into:

```text
RESOURCE_NOT_FOUND
```

with the original provider detail retained for diagnostics.

---

## 22. External Command Execution

Providers that use command-line tools should use a shared command execution abstraction where appropriate.

Conceptually:

```text
Provider
    |
    v
Command Runner
    |
    v
External Process
```

The command runner may provide:

```text
Timeout
Exit Code
Stdout
Stderr
Process ID
Cancellation
```

This avoids duplicating subprocess handling logic across providers.

---

## 23. Provider Security

Providers can execute operations with significant system privileges.

Therefore:

```text
Provider
    |
    v
External Command
    |
    v
Operating System
```

must be treated as a security boundary.

Providers should:

- Validate arguments.
- Avoid unnecessary shell interpretation.
- Avoid arbitrary command construction.
- Use explicit executable paths where practical.
- Avoid storing credentials.
- Avoid elevated privileges unless required.
- Report permission failures clearly.

---

## 24. Command Injection Prevention

Resource configuration may contain user-provided values such as:

```text
Path
VM Name
URL
Arguments
Project Directory
AVD Name
```

Providers should avoid constructing unsafe shell strings.

Preferred:

```python
subprocess.run(
    [executable, argument1, argument2],
    ...
)
```

rather than:

```python
subprocess.run(
    f"{executable} {argument1} {argument2}",
    shell=True,
    ...
)
```

The exact implementation depends on the external tool.

---

## 25. Credential Handling

Providers that require credentials should use references.

Example:

```yaml
credential_ref: ubuntu_ssh_key
```

The provider resolves the credential through the approved credential mechanism.

The provider should never log:

```text
Password
Private Key
Access Token
Secret
```

Sensitive values must remain outside ordinary execution logs.

---

## 26. Provider Lifecycle

A provider may have the following lifecycle:

```text
REGISTERED
    |
    v
INITIALIZED
    |
    v
AVAILABLE
    |
    v
USED
    |
    v
RELEASED
```

Most lightweight providers do not require persistent runtime state.

Providers should remain stateless where practical.

---

## 27. Provider Statelessness

A provider should prefer:

```text
Current Host State
        |
        v
Operation
        |
        v
Verify
```

rather than maintaining an internal assumption such as:

```text
"I started this VM, therefore it must still be running."
```

External resources can change independently of Aegis.

Actual state should therefore be re-detected whenever correctness requires it.

---

## 28. Provider Ownership

Providers should not assume ownership of pre-existing resources.

Example:

```text
Before Workspace Start:

VS Code:
Already Running

Ubuntu VM:
Powered Off
```

After execution:

```text
VS Code:
Pre-existing

Ubuntu VM:
Started by Aegis
```

The execution engine may record this ownership information separately.

---

## 29. Provider and Reconciliation

The provider performs resource-specific operations.

The reconciliation engine decides whether an operation is needed.

Example:

```text
Current State:
VM_RUNNING

Desired State:
RUNNING

Reconciliation:
SKIP
```

The provider is not called to start the VM.

Another case:

```text
Current State:
VM_POWERED_OFF

Desired State:
RUNNING

Reconciliation:
START
```

The provider then performs the operation.

---

## 30. Provider and Verification

Provider execution should normally be followed by verification when the operation changes state.

Example:

```text
provider.start()
      |
      v
Resource Starting
      |
      v
provider.detect()
      |
      v
Resource Running
```

This prevents the execution engine from treating command completion as proof of final readiness.

---

## 31. Provider Wait Operations

Some providers require asynchronous waiting.

Example:

```text
VirtualBox
    |
    v
VM Starting
    |
    v
Wait
    |
    v
VM Running
```

Another:

```text
Android Emulator
    |
    v
Booting
    |
    v
ADB Offline
    |
    v
Wait
    |
    v
ADB Online
```

The provider should expose readiness information to the execution engine.

---

## 32. Polling Model

Polling should be bounded.

A readiness configuration may specify:

```yaml
readiness:
  timeout: 240
  retry_interval: 5
```

The provider may perform:

```text
Attempt 1
    |
    v
Not Ready
    |
    v
Wait 5s
    |
    v
Attempt 2
```

until:

```text
Ready
```

or:

```text
Timeout
```

---

## 33. Event Reporting

Providers should emit structured execution information through the execution engine.

Example:

```text
resource.started
resource.waiting
resource.verifying
resource.ready
resource.failed
```

Providers should not directly update the Flutter UI.

The execution engine remains the event aggregation boundary.

---

## 34. Provider and UI Separation

The architecture must preserve:

```text
Flutter
    |
    | API / WebSocket
    v
Backend
    |
    v
Execution Engine
    |
    v
Provider
    |
    v
Operating System / Tool
```

A provider should never contain Flutter-specific code.

Likewise, Flutter should not contain provider-specific execution logic.

---

## 35. Provider Configuration Schema

Each provider may define the configuration fields required for a resource.

For example:

```text
VirtualBox Provider

machine:
    required
    string
```

or:

```text
Android Emulator Provider

avd:
    required
    string

readiness_timeout:
    optional
    integer
```

The Workspace Builder may use this metadata to dynamically generate configuration forms.

---

## 36. Dynamic Builder Integration

The intended architecture is:

```text
Provider Registry
       |
       v
Provider Metadata
       |
       v
Configuration Schema
       |
       v
Flutter Workspace Builder
```

This reduces the need to hard-code every provider's configuration fields inside the Flutter application.

The exact dynamic schema mechanism may be implemented incrementally.

---

## 37. Provider Versioning

Providers may evolve independently from the core engine.

The architecture may therefore support provider versions.

Example:

```text
VirtualBox Provider
Version: 1
```

Provider compatibility should be validated before execution.

The initial implementation does not require a complex plugin version-management system.

---

## 38. Built-In vs External Providers

Aegis should initially distinguish between:

```text
Built-in Provider
```

and:

```text
External Provider
```

Built-in providers are maintained as part of the Aegis application.

External providers may eventually be installed independently.

The external plugin mechanism should not be implemented until the built-in provider architecture is stable.

---

## 39. Plugin Architecture

The long-term architecture may support third-party providers.

Conceptually:

```text
Aegis Core
    |
    v
Plugin Manager
    |
    +---- Plugin A
    |
    +---- Plugin B
    |
    +---- Plugin C
```

Each plugin could contribute:

```text
Resource Type
Provider
Configuration Schema
Capabilities
Documentation Metadata
```

Third-party plugin support is a future extension point, not a requirement for the initial Aegis 2.0 implementation.

---

## 40. Plugin Isolation

If external plugins are introduced, they should not automatically receive unrestricted access to the host system.

Potential future controls include:

```text
Declared Capabilities
Permission Boundaries
Plugin Validation
Plugin Version Checks
Trusted Sources
Plugin Enable/Disable
```

The plugin architecture should therefore be designed with security in mind from the beginning.

---

## 41. Plugin Discovery

A future plugin system may discover providers from a controlled directory.

Example:

```text
Aegis
└── plugins
    ├── virtualbox
    ├── docker
    └── custom-provider
```

The provider registry would load compatible providers during startup.

However, arbitrary executable discovery should not be enabled without validation and security controls.

---

## 42. Provider Testing

Every provider should have independent tests.

Provider tests should cover:

```text
Configuration Validation
State Detection
Start Operation
Stop Operation
Verification
Timeout
Failure Handling
Unavailable Dependency
```

Tests should avoid requiring the actual external resource whenever possible.

---

## 43. Provider Test Layers

Provider testing should contain multiple levels.

### Unit Tests

Test provider logic using mocks.

### Integration Tests

Test interaction with the actual external tool.

### Environment Tests

Test behavior against the real developer environment.

For example:

```text
VirtualBox Provider
    |
    +-- Unit Test
    +-- VBoxManage Integration Test
    +-- Real Ubuntu VM Test
```

---

## 44. Provider Failure Testing

Providers should be tested against realistic failures.

Examples:

```text
Executable Missing
VM Missing
Permission Denied
Network Unavailable
SSH Refused
Process Already Running
Resource Already Ready
Timeout
Invalid Configuration
```

A provider should fail predictably rather than leaving the execution engine in an ambiguous state.

---

## 45. Provider Idempotency

Provider operations should be as idempotent as practical.

Example:

```text
Start VM
```

when the VM is already running should result in:

```text
No destructive action
```

rather than:

```text
Stop VM
Start VM
```

The provider should work together with state detection to avoid unnecessary operations.

---

## 46. Provider Performance

Providers should avoid unnecessary expensive operations.

Examples:

```text
Do not repeatedly launch an application.
Do not repeatedly start a running VM.
Do not recreate an existing terminal unnecessarily.
Do not repeatedly open the same project.
```

State detection should occur before expensive or disruptive operations whenever practical.

---

## 47. Provider Availability and Startup

Aegis startup should not fail merely because an optional provider is unavailable.

Example:

```text
VirtualBox not installed
```

should not prevent the developer from launching:

```text
Python Development Workspace
```

The provider should become an error only when a selected workspace actually requires it.

---

## 48. Provider Dependency Model

A provider may depend on external software.

Example:

```text
VirtualBox Provider
    |
    v
VBoxManage.exe
    |
    v
VirtualBox Installation
```

Another:

```text
Android Emulator Provider
    |
    +----> Emulator
    |
    +----> ADB
```

Provider validation should identify missing dependencies.

---

## 49. Provider Metadata

A provider may expose metadata such as:

```text
Provider ID
Name
Version
Resource Type
Capabilities
Required Executables
Supported Platforms
Configuration Schema
```

Example:

```text
Provider:
VirtualBox

Resource:
virtual_machine

Capabilities:
detect
start
stop
verify
wait

Platform:
Windows
```

This metadata can be consumed by both backend diagnostics and the Workspace Builder.

---

## 50. Provider Platform Support

Providers should declare supported platforms.

Example:

```text
Windows Application Provider:
Windows

VirtualBox Provider:
Windows
Linux
macOS

Android Emulator Provider:
Windows
Linux
macOS
```

The initial implementation may only support Windows even if the conceptual provider model is cross-platform.

Platform support should be explicit rather than assumed.

---

## 51. Provider Registry Failure

If a workspace references an unavailable provider:

```text
Workspace:
Android Development

Resource:
Pixel Emulator

Provider:
android_emulator

Status:
PROVIDER_UNAVAILABLE
```

The workspace should fail validation or execution with a clear explanation.

The failure should not appear as an unexplained generic execution error.

---

## 52. Provider Interface Stability

The provider interface should remain small.

A large interface containing dozens of mandatory methods would make new providers unnecessarily difficult to implement.

The architecture should prefer:

```text
Small Core Interface
+
Optional Capabilities
```

rather than:

```text
Large Mandatory Interface
```

---

## 53. Capability-Based Design

The execution engine should ask:

```text
Can this provider perform this operation?
```

rather than assuming:

```text
Every provider can start, stop, restart, create, delete, and verify.
```

Example:

```text
Provider:
Directory

Capabilities:
detect
verify
```

The execution engine should not attempt:

```text
Directory.start()
```

because that capability does not exist.

---

## 54. Provider Contract

A provider contract should define:

```text
Input:
Validated Resource Definition

Output:
Structured Provider Result

Guarantees:
Deterministic behavior
Clear failure classification
No secret leakage
Bounded execution
State verification where supported
```

The contract should remain independent of the Flutter client.

---

## 55. Provider and Logging

Providers may log:

```text
Operation
Resource ID
Provider ID
Execution Time
Result
Error Classification
```

Providers should not log:

```text
Passwords
Private Keys
Tokens
Secret Environment Variables
```

Logging should remain compatible with the centralized Aegis logging system.

---

## 56. Provider and Metrics

Future execution metrics may include:

```text
Provider Execution Time
Success Rate
Failure Rate
Retry Count
Timeout Count
Average Readiness Time
```

Metrics are not required for the initial implementation but the provider result model should not prevent their later addition.

---

## 57. Provider and Recovery

If the backend restarts, providers should not assume that previous operations remain valid.

The recovery process should be:

```text
Backend Restart
      |
      v
Provider Reinitialize
      |
      v
Detect Current Resource State
      |
      v
Reconcile
      |
      v
Continue
```

This prevents stale in-memory assumptions from causing incorrect operations.

---

## 58. Provider and Resource Ownership

Provider operations may produce ownership information.

Example:

```text
Initial:
VM_OFF

Operation:
START

Result:
VM_RUNNING

Ownership:
Aegis
```

The provider should report operation facts.

The execution engine should decide how ownership affects workspace lifecycle.

---

## 59. Provider Extensibility Example

Adding Docker support should conceptually require:

```text
Docker Resource Model
        |
        v
Docker Provider
        |
        +---- detect container
        +---- start container
        +---- stop container
        +---- verify container
        |
        v
Docker CLI / Docker API
```

The core execution engine should not require Docker-specific logic.

This demonstrates the value of provider isolation.

---

## 60. Provider Extensibility Example: Kubernetes

Future Kubernetes support may use:

```text
Kubernetes Resource
        |
        v
Kubernetes Provider
        |
        +---- detect context
        +---- verify cluster
        +---- apply resource
        +---- verify readiness
```

Again, Kubernetes-specific operations remain inside the provider.

Docker and Kubernetes are future provider examples and are not part of the initial Aegis 2.0 scope.

---

## 61. Provider Extensibility Example: Android

Android development may use:

```text
Android Emulator
        |
        v
Android Emulator Provider
        |
        +---- detect emulator
        +---- start AVD
        +---- wait for ADB
        +---- verify device
```

This allows an Android developer to create an appropriate workspace without affecting DevOps or networking workspaces.

---

## 62. Provider Architecture and Developer Freedom

The provider model directly supports the central Aegis objective:

```text
Developers define their own environments.
```

Aegis does not need to know in advance whether a workspace contains:

```text
VM
SSH
Android Emulator
VS Code
Visual Studio
Browser
Terminal
Service
```

The execution engine only needs to understand:

```text
Resource
Desired State
Dependencies
Provider
Readiness
```

---

## 63. Provider Architecture and Portability

A workspace definition should remain as provider-independent as practical.

For example:

```yaml
type: virtual_machine
provider: virtualbox
```

makes the provider explicit.

The rest of the workspace model remains generic.

This separation allows future provider substitutions without redesigning the complete workspace structure.

---

## 64. Provider Security Boundary

The provider layer is one of the most security-sensitive parts of Aegis.

Providers may:

```text
Launch Applications
Execute Commands
Start VMs
Connect to Hosts
Access Files
Control Services
```

Therefore, provider implementation should follow least-privilege principles.

Aegis should not request administrator privileges globally merely because one provider may require elevated access for a particular operation.

---

## 65. Provider Architecture Invariants

The following rules shall remain stable throughout Aegis 2.0 development:

1. Providers contain resource-specific implementation logic.
2. The execution engine remains provider-independent.
3. Providers expose capabilities explicitly.
4. Unsupported operations shall not be silently executed.
5. Providers return structured results.
6. Provider-specific errors should be normalized where practical.
7. External command execution should avoid unsafe shell construction.
8. Credentials must not be logged.
9. Providers should detect actual state rather than rely on stale assumptions.
10. Provider operations should be idempotent where practical.
11. Provider availability should be checked when required.
12. Optional providers should not prevent unrelated workspaces from starting.
13. Provider configuration must be validated before execution.
14. Provider readiness checks should use bounded polling and timeouts.
15. Providers shall not directly control Flutter UI state.
16. Providers shall not manage workspace-level scheduling.
17. New providers should be addable without redesigning the core execution engine.
18. The provider interface should remain small and capability-driven.
19. External plugin support should be introduced only after the built-in provider architecture is stable.
20. Provider execution must follow safe and least-privilege principles.

---

## 66. Final Provider Architecture

The complete provider architecture is:

```text
                         WORKSPACE
                             |
                             v
                      RESOURCE MODEL
                             |
                             v
                    RECONCILIATION ENGINE
                             |
                             v
                     PROVIDER REGISTRY
                             |
             +---------------+---------------+
             |               |               |
             v               v               v
       Application       VirtualBox        Android
        Provider          Provider         Provider
             |               |               |
             v               v               v
        Windows APIs      VBoxManage       ADB
             |               |               |
             +---------------+---------------+
                             |
                             v
                    RESOURCE ACTUAL STATE
                             |
                             v
                         VERIFY
                             |
                             v
                     WORKSPACE STATE
```

The central provider principle is:

```text
The execution engine decides WHAT must happen.

The provider decides HOW a specific resource is controlled.

The state detector determines WHAT is currently true.

The provider verifies whether the desired state was reached.
```

This architecture allows Aegis 2.0 to support diverse developer environments while keeping the orchestration engine stable, testable, and extensible.