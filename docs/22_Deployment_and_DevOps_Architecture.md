# Aegis 2.0 – Deployment and DevOps Architecture

## 1. Purpose

This document defines the deployment, distribution, release, maintenance, and DevOps architecture surrounding Aegis 2.0.

Aegis is primarily a local desktop application that executes developer-defined workspace configurations on the user's machine. Its core orchestration functionality therefore operates locally and should not depend on cloud infrastructure, containers, or a continuously available backend service.

The deployment architecture separates the local Aegis application from the supporting online infrastructure used for distribution, documentation, downloads, release management, and other website-related functionality.

The objective is to make Aegis maintainable as a real software product while preserving the lightweight and local-first nature of the desktop application.

---

## 2. Deployment Principle

The primary architecture is:

```text
                    Aegis Website
                         |
              +----------+----------+
              |                     |
              v                     v
        Documentation          Application
                                  Download
                                     |
                                     v
                              Aegis Desktop
                                     |
                                     v
                              Local Machine
                                     |
                    +----------------+----------------+
                    |                |                |
                    v                v                v
                Flutter UI       Python Backend    Local Resources
                                     |
                         +-----------+-----------+
                         |           |           |
                         v           v           v
                       Files      Providers    Developer Tools
```

The desktop application remains functional locally after installation.

---

## 3. Local-First Architecture

Aegis should follow a local-first architecture.

The following operations should not require an internet connection:

```text
Application Startup
Workspace Selection
Workspace Creation
Workspace Editing
Workspace Validation
Workspace Execution
State Detection
Application Launching
Project Opening
Terminal Launching
Virtual Machine Control
Local Service Control
Local Emulator Control
Local File Operations
```

Internet connectivity may be required only when a particular workspace resource explicitly depends on it.

For example:

```text
GitHub
Remote SSH Host
Cloud Service
Online Documentation
```

should be treated as workspace-specific dependencies rather than Aegis application dependencies.

---

## 4. Desktop Application Architecture

The deployed desktop application consists conceptually of:

```text
Aegis Desktop
│
├── Flutter UI
│
├── Python Backend
│
├── Workspace Definitions
│
├── Provider System
│
├── State Detection
│
├── Execution Engine
│
└── Local Configuration
```

The desktop application should contain everything required to execute locally defined workspaces.

---

## 5. Flutter Deployment

Flutter is responsible for the desktop user interface.

The Flutter application should provide:

```text
Splash Screen
Workspace Launcher
Workspace Builder
Workspace Editor
Execution Progress
Workspace Readiness
Settings
Diagnostics
```

The Flutter application should communicate with the Python backend through the defined local application interface.

Flutter should not directly execute operating-system commands.

---

## 6. Python Backend Deployment

The Python backend contains the application orchestration logic.

It is responsible for:

```text
Workspace Management
Domain Models
Validation
Execution Planning
State Detection
Provider Management
Resource Reconciliation
Logging
Configuration Persistence
```

The backend should run locally on the developer's machine.

It should not require a remote server merely to initialize a workspace.

---

## 7. Backend Process Model

The intended runtime model is:

```text
Aegis Application
       |
       v
Flutter Process
       |
       | Local IPC / API
       v
Python Backend
       |
       v
Execution Engine
```

The exact communication mechanism may evolve during implementation.

The selected mechanism should prioritize:

```text
Reliability
Low Latency
Security
Simple Development
Easy Packaging
```

---

## 8. Local API Boundary

The Python backend should expose a controlled local API for the Flutter application.

Possible operations include:

```text
GET    /workspaces
GET    /workspaces/{id}
POST   /workspaces
PUT    /workspaces/{id}
DELETE /workspaces/{id}

POST   /workspaces/{id}/validate
POST   /workspaces/{id}/initialize

GET    /execution/{id}
POST   /execution/{id}/cancel
```

The exact API design is defined separately during implementation.

The API should remain local to the user's machine.

---

## 9. Local API Security

The local API must not automatically become a publicly accessible service.

The backend should:

- Bind only to the local interface where practical.
- Reject unauthorized external connections.
- Validate requests.
- Avoid exposing privileged operations unnecessarily.
- Avoid logging secrets.
- Use an authenticated local communication mechanism where required.

The application should not expose arbitrary system command execution through an unauthenticated network endpoint.

---

## 10. Application Installation

Aegis should eventually be distributed as a normal desktop application.

The intended developer experience is:

```text
Visit Aegis Website
        |
        v
Download Aegis
        |
        v
Install
        |
        v
Launch Aegis
        |
        v
Create / Select Workspace
```

The developer should not be required to manually install Python, Flutter, or project dependencies merely to use the released application.

Development dependencies are separate from end-user deployment dependencies.

---

## 11. Application Packaging

The release package should contain the runtime components required by Aegis.

Conceptually:

```text
Aegis
├── Flutter Application
├── Python Runtime / Packaged Backend
├── Backend Modules
├── Built-in Providers
├── Default Configuration
└── Resources
```

The final packaging mechanism will be selected after the application architecture stabilizes.

The implementation should avoid requiring the end user to configure the development environment manually.

---

## 12. Python Runtime Distribution

The production application should not assume that the user's system already contains a compatible Python installation.

The Python backend should therefore eventually be packaged with an appropriate runtime or otherwise deployed in a self-contained manner.

Development environments may continue using:

```text
Python
venv
pip
requirements.txt
```

while production builds may use a dedicated packaging strategy.

---

## 13. Configuration Separation

Application configuration should be separated from workspace configuration.

Example:

```text
Aegis Configuration
    |
    +-- Application Settings
    +-- UI Settings
    +-- Runtime Settings
    +-- Provider Settings

Workspace Configuration
    |
    +-- Workspace A
    +-- Workspace B
    +-- Workspace C
```

Changing an application preference should not modify the developer's workspace definition.

---

## 14. User Data Separation

Aegis should distinguish between:

```text
Application Files
Workspace Files
User Data
Runtime Logs
Temporary Data
```

A conceptual structure may be:

```text
Aegis
├── Application
├── Workspaces
├── Data
├── Logs
└── Cache
```

The exact installation and user-data paths will follow operating-system conventions during implementation.

---

## 15. Workspace Portability

Workspace definitions should remain portable.

A developer should be able to:

```text
Export Workspace
    |
    v
Copy Configuration
    |
    v
Import on Another Machine
```

However, environment-specific paths and installed tools may differ.

Aegis should therefore validate imported workspaces against the target machine before execution.

---

## 16. Environment Validation After Installation

Aegis should perform lightweight environment discovery.

Examples:

```text
Python Provider
    -> Python Available

VirtualBox Provider
    -> VBoxManage Available

Android Provider
    -> ADB Available

VS Code Provider
    -> Code.exe Available
```

This information should be used to provide diagnostics rather than block application startup.

---

## 17. Provider Discovery

Provider availability should be detected independently.

Example:

```text
Aegis Startup

VS Code:
AVAILABLE

VirtualBox:
AVAILABLE

Android SDK:
AVAILABLE

Docker:
NOT DETECTED
```

A missing provider should not make the entire application unusable.

Only a workspace requiring that provider should be affected.

---

## 18. Application Startup

The target startup experience is:

```text
Windows Starts
      |
      v
Aegis Starts
      |
      v
Minimal Splash
      |
      v
Workspace Launcher
```

The startup process should remain lightweight.

Aegis should avoid performing expensive environment discovery before displaying the primary interface.

---

## 19. Startup Optimization

Startup should prioritize:

```text
UI Availability
Workspace Discovery
Basic Backend Availability
```

Heavy operations such as:

```text
VM Detection
Large Environment Scans
Provider Integration Tests
Network Connectivity Checks
```

should occur only when necessary.

The application should not delay the launcher unnecessarily.

---

## 20. Windows Startup Integration

The released application may optionally support starting with Windows.

The intended behavior is:

```text
Windows Login
      |
      v
Aegis Startup
      |
      v
Minimal Splash
      |
      v
Launcher
```

The startup option should be configurable by the developer.

Disabling automatic startup should not affect normal manual application launching.

---

## 21. Update Architecture

Aegis should eventually support application updates.

Conceptually:

```text
Current Version
      |
      v
Update Check
      |
      v
New Version Available
      |
      v
Developer Confirmation
      |
      v
Download
      |
      v
Install
      |
      v
Restart
```

Updates should not modify user workspace definitions without explicit migration logic.

---

## 22. Update Safety

Application updates should preserve:

```text
Workspace Definitions
User Settings
Credentials
Logs
User Data
```

where compatibility permits.

Before performing migrations, the application should create appropriate backups or recovery points where necessary.

---

## 23. Workspace Schema Migration

Application updates may change the workspace schema.

The migration model is:

```text
Old Workspace
      |
      v
Schema Detection
      |
      v
Migration
      |
      v
Current Workspace
```

Migration should be explicit and testable.

Aegis should never silently interpret incompatible configuration as valid configuration.

---

## 24. Release Channels

Aegis may eventually support:

```text
Stable
Beta
Development
```

The default user experience should use the stable channel.

Development and beta channels may be used for testing future features before stable release.

---

## 25. Versioning

Aegis should use semantic versioning where practical.

Example:

```text
2.0.0
```

where:

```text
MAJOR
MINOR
PATCH
```

represent:

```text
Breaking Changes
Feature Additions
Bug Fixes
```

Development builds may include additional identifiers.

---

## 26. Git Repository

Git should remain the source-control system for Aegis development.

The repository should contain:

```text
Source Code
Documentation
Workspace Schema
Tests
Build Configuration
CI Configuration
```

Generated artifacts should not be committed unless they are intentionally required for distribution.

---

## 27. Git Branching

Development should use controlled branches.

A conceptual model is:

```text
main
 |
 +---- feature/...
 |
 +---- fix/...
 |
 +---- refactor/...
```

The `main` branch should represent stable development history.

Feature branches should be merged only after appropriate validation.

---

## 28. Git Tags

Release versions should be tagged.

Example:

```text
v2.0.0
```

Tags provide stable references to released application versions.

Development milestones may use pre-release identifiers when necessary.

---

## 29. GitHub Repository

GitHub should serve as the primary public project repository when the project is ready for public development and showcasing.

The repository should eventually contain:

```text
README
Documentation
Source Code
Architecture
Development Instructions
Release Information
```

Sensitive configuration and credentials must never be committed.

---

## 30. Continuous Integration

Aegis should eventually use CI to validate changes automatically.

A CI pipeline may include:

```text
Checkout
   |
   v
Install Dependencies
   |
   v
Static Validation
   |
   v
Unit Tests
   |
   v
Integration Tests
   |
   v
Build Validation
```

The pipeline should fail when required validation fails.

---

## 31. CI Scope

CI should validate:

```text
Python Backend
Domain Models
Workspace Schema
Provider Interfaces
State Detection
Execution Engine
Flutter Application
```

Platform-specific tests should run on appropriate runners.

Windows-specific functionality requires Windows-based testing environments.

---

## 32. Automated Testing

The testing strategy should contain:

```text
Unit Tests
Integration Tests
Provider Tests
Workspace Tests
API Tests
Flutter UI Tests
End-to-End Tests
```

Not every test must run on every commit.

Fast tests should execute frequently, while expensive environment tests may execute in dedicated CI stages.

---

## 33. Windows-Specific Testing

Because Aegis initially targets Windows desktop environments, Windows-specific behavior must be tested on Windows.

Examples include:

```text
Window Detection
Process Detection
VirtualBox
Windows Terminal
Application Launching
Windows Startup
Filesystem Behavior
```

Linux or macOS test environments cannot replace Windows validation for these components.

---

## 34. Integration Test Environment

Integration testing may use controlled resources.

For example:

```text
VirtualBox VM
Test Project
Test Directory
Test Application
Test SSH Service
```

Test environments should be isolated from the developer's personal workspace where practical.

---

## 35. End-to-End Testing

An end-to-end test should simulate:

```text
Aegis Startup
      |
      v
Workspace Discovery
      |
      v
Workspace Selection
      |
      v
State Detection
      |
      v
Resource Reconciliation
      |
      v
Execution
      |
      v
Readiness Verification
      |
      v
Workspace Ready
```

The test should verify both success and failure paths.

---

## 36. Deployment Infrastructure

The Aegis website and distribution infrastructure may use modern deployment technologies.

A conceptual architecture is:

```text
Developer
    |
    v
GitHub
    |
    v
CI/CD
    |
    +----------+----------+
    |                     |
    v                     v
Website Deployment    Release Build
    |                     |
    v                     v
Aegis Website        Download Artifact
```

The desktop application itself remains local.

---

## 37. Website Architecture

The website exists primarily to provide:

```text
Project Information
Documentation
Download
Release Information
Installation Guidance
Support Resources
```

The website is not required for normal workspace execution.

---

## 38. Website Backend

If the website eventually requires backend functionality, it may use a managed backend service.

Possible responsibilities include:

```text
Release Metadata
Download Metadata
Documentation Metadata
Optional User Accounts
Optional Analytics
```

The website backend should remain separate from the local Aegis execution backend.

---

## 39. Database Usage

Aegis itself does not require a large centralized database.

The desktop application primarily uses:

```text
Local Workspace Files
Local Configuration
Local Runtime Data
```

A managed database may be used by the website if required.

The desktop application's workspace execution should not depend on that database.

---

## 40. Supabase / Firebase Boundary

Services such as Supabase or Firebase may be considered for website-related requirements.

They should not become mandatory dependencies for:

```text
Workspace Execution
Local State Detection
Local Resource Control
Local Workspace Creation
```

This preserves the local-first architecture.

---

## 41. Docker Boundary

Docker is not required to run the core Aegis desktop application.

Docker may be used for:

```text
Website Services
CI Environments
Development Infrastructure
Supporting Backend Services
```

Docker should not be introduced into the desktop runtime merely because the project is a DevOps-oriented project.

Technology choices should serve actual architectural requirements.

---

## 42. Kubernetes Boundary

Kubernetes is not required for the Aegis desktop application.

Kubernetes may become relevant to:

```text
Website Infrastructure
Scalable Backend Services
Release Infrastructure
Future Cloud Services
```

The desktop application should remain independent of Kubernetes.

---

## 43. DevOps Pipeline

A future production pipeline may be:

```text
Developer
    |
    v
Git Push
    |
    v
GitHub
    |
    v
CI
    |
    +---- Tests
    |
    +---- Static Analysis
    |
    +---- Flutter Build
    |
    +---- Python Packaging
    |
    v
Release Artifact
    |
    v
Release
    |
    v
Website / Download
```

This provides a practical DevOps workflow without unnecessarily containerizing the desktop application.

---

## 44. Build Artifacts

Build artifacts should be generated by CI where practical.

Examples:

```text
Windows Installer
Portable Package
Release Archive
Checksums
```

Generated artifacts should be associated with a specific Git tag or release.

---

## 45. Artifact Integrity

Released artifacts should eventually provide integrity information.

Possible mechanisms include:

```text
SHA-256 Checksums
Digital Signatures
Signed Installers
```

Digital signing is particularly important for a Windows desktop application because it improves user trust and reduces security warnings.

---

## 46. Release Process

A stable release may follow:

```text
Feature Complete
      |
      v
Regression Testing
      |
      v
Build
      |
      v
Installation Testing
      |
      v
End-to-End Testing
      |
      v
Git Tag
      |
      v
GitHub Release
      |
      v
Website Update
```

A release should not be published merely because the source code compiles.

---

## 47. Rollback Strategy

If a release introduces a serious problem:

```text
Problem Detected
      |
      v
Disable / Replace Release
      |
      v
Restore Previous Stable Release
```

Workspace definitions should remain recoverable independently of the application release.

---

## 48. Logging in Production

The desktop application should maintain useful local logs.

Logs may contain:

```text
Application Startup
Workspace Selection
Resource Operations
Provider Operations
Execution Duration
Failures
Readiness Results
```

Logs should not contain:

```text
Passwords
Private Keys
Tokens
Secrets
Sensitive Environment Values
```

The logging system should support appropriate log rotation.

---

## 49. Diagnostics

Aegis should eventually provide a diagnostics screen.

Example:

```text
Aegis Diagnostics

Application:
✓ Running

Backend:
✓ Running

Flutter:
✓ Connected

Workspace Engine:
✓ Available

VS Code Provider:
✓ Available

VirtualBox Provider:
✓ Available

Android Provider:
⚠ Not Detected
```

This allows developers to identify environment problems without inspecting raw logs.

---

## 50. Crash Handling

Unexpected application failures should be handled gracefully.

The application should:

```text
Record Diagnostic Information
Preserve Workspace Configuration
Avoid Corrupting Saved Data
Return to a Recoverable State
```

A crash in one workspace execution should not automatically corrupt other workspaces.

---

## 51. Recovery After Restart

If Aegis closes while resources are running, the application should not assume that those resources stopped.

After restart:

```text
Aegis Restart
      |
      v
Detect Actual Resource State
      |
      v
Load Workspace
      |
      v
Reconcile
```

This follows the state-aware architecture.

---

## 52. Offline Operation

Aegis should remain useful without internet access.

Example:

```text
Internet:
OFFLINE

Workspace:
Python Learning

Resources:
VS Code
Project
Terminal
```

The workspace should still initialize successfully.

A workspace containing:

```text
GitHub
Remote SSH
Cloud Service
```

may naturally fail those specific resources when network access is unavailable.

---

## 53. Observability

Aegis should eventually provide three levels of observability:

```text
Logs
Metrics
Execution Events
```

Logs are intended for diagnostics.

Metrics are intended for performance and reliability analysis.

Execution events are intended for real-time UI updates.

---

## 54. Execution Metrics

Useful metrics include:

```text
Workspace Startup Time
Resource Startup Time
Resource Readiness Time
Retry Count
Failure Count
Provider Execution Time
```

Example:

```text
DevOps Workspace

Total:
3.83 seconds

VS Code:
0.24 seconds

Terminal:
0.25 seconds

VirtualBox:
0.31 seconds

SSH:
0.62 seconds
```

These metrics can help identify slow resources.

---

## 55. Performance Monitoring

Performance work should focus on:

```text
Application Startup
Workspace Discovery
State Detection
Provider Execution
Readiness Verification
Flutter Rendering
Backend Communication
```

The application should avoid unnecessary polling and repeated process launches.

---

## 56. Resource Efficiency

Aegis should remain lightweight.

The application should avoid:

```text
Continuous Full-System Scans
Unnecessary Network Requests
Unbounded Polling
Repeated Application Launches
Persistent High-CPU Monitoring
```

State detection should occur when needed rather than continuously unless a feature explicitly requires real-time monitoring.

---

## 57. Security in Deployment

The deployment architecture should follow:

```text
Least Privilege
Secure Updates
Secret Separation
Input Validation
Safe Command Execution
Local API Protection
Signed Releases
```

Aegis should not require administrator privileges for normal workspace operations.

Operations requiring elevated privileges should request them only when necessary.

---

## 58. Privacy

Aegis should follow a local-first privacy model.

Workspace definitions may contain information about:

```text
Projects
Directories
Applications
Servers
Development Environments
```

Such information should remain local unless the developer explicitly chooses to export or share it.

The application should not automatically upload workspace configurations.

---

## 59. Telemetry

Telemetry should not be a mandatory dependency for core functionality.

If anonymous telemetry is introduced in the future, it should be:

```text
Explicitly Documented
Configurable
Minimal
Privacy-Aware
```

Workspace contents, credentials, and sensitive environment information should never be collected as telemetry.

---

## 60. Documentation Deployment

The project documentation should be version-controlled alongside the source code.

The architecture documentation may eventually be published through the Aegis website.

The documentation should remain synchronized with released application versions.

---

## 61. Developer Documentation

The project should provide documentation covering:

```text
Installation
Workspace Creation
Provider Configuration
Development Setup
Architecture
API
Testing
Contribution
Troubleshooting
Release Process
```

This allows other developers to understand and extend the project.

---

## 62. DevOps Project Value

The deployment architecture demonstrates practical DevOps concepts without artificially forcing DevOps technologies into the desktop runtime.

The project can demonstrate:

```text
Git
GitHub
Branching
Versioning
CI/CD
Automated Testing
Build Automation
Release Management
Artifact Management
Application Packaging
Monitoring
Logging
Infrastructure Separation
Containerization
Cloud Services
```

Technologies should be introduced where they solve actual problems.

---

## 63. Recommended Development Progression

The deployment architecture should evolve gradually.

### Stage 1

```text
Local Development
Git
GitHub
Python
Flutter
Automated Tests
```

### Stage 2

```text
CI
Build Automation
Windows Build Validation
Release Artifacts
```

### Stage 3

```text
GitHub Releases
Website
Download Infrastructure
Documentation Deployment
```

### Stage 4

```text
Application Updates
Signed Releases
Diagnostics
Release Automation
```

### Stage 5

```text
Optional Website Backend
Managed Database
Docker
Kubernetes
```

Later stages should only be implemented when the underlying requirements exist.

---

## 64. Production Architecture

The final conceptual deployment architecture is:

```text
                         INTERNET
                            |
                            v
                    +----------------+
                    | Aegis Website  |
                    +----------------+
                            |
             +--------------+--------------+
             |                             |
             v                             v
       Documentation                 Downloads
                                           |
                                           v
                                    Release Artifact
                                           |
                                           v
                              +-------------------------+
                              |     Developer Machine   |
                              |                         |
                              |     Aegis Desktop       |
                              |          |              |
                              |     +----+----+         |
                              |     |         |         |
                              | Flutter    Python       |
                              |    UI      Backend      |
                              |              |           |
                              |              v           |
                              |      Execution Engine    |
                              |              |           |
                              |              v           |
                              |          Providers      |
                              |              |           |
                              |      +-------+-------+   |
                              |      |       |       |   |
                              |      v       v       v   |
                              |    Apps     VMs    Tools |
                              |                         |
                              +-------------------------+
```

The website and desktop application are therefore separate systems.

---

## 65. Final DevOps Boundary

The most important deployment boundary is:

```text
ONLINE INFRASTRUCTURE
    |
    +-- Website
    +-- Documentation
    +-- Downloads
    +-- Release Infrastructure
    +-- Optional Backend Services
    +-- Optional Database
    +-- CI/CD
    +-- Docker / Kubernetes where justified


LOCAL AEGIS APPLICATION
    |
    +-- Flutter UI
    +-- Python Backend
    +-- Workspace Definitions
    +-- State Detection
    +-- Providers
    +-- Execution Engine
    +-- Local Resources
```

Neither side should become unnecessarily dependent on the other.

---

## 66. Architecture Invariants

The following rules shall remain stable throughout Aegis 2.0 development:

1. Aegis is primarily a local desktop application.
2. Core workspace execution shall not require internet connectivity.
3. Flutter provides the desktop UI.
4. Python provides the local orchestration backend.
5. Workspace definitions remain primarily local and file-based.
6. The desktop application shall not require a centralized database for normal workspace execution.
7. The website is separate from the desktop execution environment.
8. Supabase, Firebase, or similar services belong to website-related requirements when needed.
9. Docker is not required by the desktop runtime.
10. Kubernetes is not required by the desktop runtime.
11. Docker and Kubernetes may be used for supporting website or infrastructure services when justified.
12. Git and GitHub remain central to source control and release management.
13. CI should validate important changes automatically.
14. Windows-specific functionality requires Windows-based testing.
15. Release artifacts should be reproducible and traceable to source-control versions.
16. Application updates must preserve user workspace data where compatibility permits.
17. Workspace migrations must be explicit and testable.
18. Secrets must remain outside ordinary source control and workspace configuration.
19. Production logging must not expose sensitive information.
20. Aegis should not require administrator privileges for normal operation.
21. Application startup should remain lightweight.
22. Provider availability should not block unrelated workspaces.
23. Actual resource state should be detected after application restart.
24. The desktop application should remain useful offline.
25. Deployment technologies should be introduced to solve real operational requirements rather than merely to increase technology complexity.

---

## 67. Final Aegis 2.0 Architecture

The complete Aegis 2.0 architecture can therefore be summarized as:

```text
                         DEVELOPER
                             |
                             v
                     Flutter Desktop UI
                             |
                             v
                     Local Python API
                             |
                             v
                   Workspace Domain Model
                             |
                             v
                 Validation / Reconciliation
                             |
                             v
                    Execution Engine
                             |
                             v
                     Provider Registry
                             |
          +------------------+------------------+
          |                  |                  |
          v                  v                  v
      Applications        Virtual Machines    Emulators
          |                  |                  |
          v                  v                  v
      Projects             SSH               ADB
          |                  |                  |
          +------------------+------------------+
                             |
                             v
                       Actual State
                             |
                             v
                    Workspace Readiness


              DEVELOPMENT / RELEASE SYSTEM
                             |
                             v
                          GitHub
                             |
                             v
                            CI
                             |
                 +-----------+-----------+
                 |                       |
                 v                       v
             Tests / Build         Release Artifact
                                         |
                                         v
                                  Aegis Website
                                         |
                                         v
                                      Download
```

The central deployment principle is:

```text
Aegis runs locally.

GitHub manages the source.

CI validates the software.

The website distributes the software.

The developer controls the workspace.

Providers control individual resources.

The execution engine orchestrates them.

Docker and Kubernetes remain supporting infrastructure technologies,
not mandatory components of the desktop application.
```

This boundary keeps Aegis technically focused while still providing a strong foundation for demonstrating professional DevOps practices during development, testing, release, and maintenance.