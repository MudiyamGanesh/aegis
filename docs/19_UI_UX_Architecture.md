# Aegis 2.0 – UI/UX Architecture

## 1. Purpose

This document defines the user interface and user experience architecture of Aegis 2.0.

The interface is designed around a simple principle: developers should select a workspace and allow Aegis to prepare the required environment without manually opening and configuring every application.

The UI shall therefore represent workspaces, resources, execution state, configuration, and readiness while keeping the underlying orchestration complexity hidden unless diagnostic information is requested.

The application shall use Flutter for the desktop user interface and shall communicate with the Python backend through the local API and WebSocket architecture defined in `15_API_and_Communication_Architecture.md`.

---

## 2. UX Philosophy

Aegis is intended to reduce repetitive environment preparation rather than become another development tool that developers must continuously manage.

The primary user interaction should be:

```text
Start Aegis
    |
    v
Select Workspace
    |
    v
Aegis Initializes Environment
    |
    v
Workspace Ready
```

The user should not normally need to:

```text
Open VS Code
Open Terminal
Start VirtualBox
Wait for Ubuntu
Check SSH
Open GitHub
Start Android Emulator
```

individually when those resources are defined inside the selected workspace.

Aegis should perform the required orchestration automatically.

---

## 3. Design Goals

The UI shall prioritize:

- Fast workspace selection.
- Minimal interaction.
- Clear execution feedback.
- Real-time resource status.
- Persistent workspace visibility.
- Easy workspace creation.
- Clear failure reporting.
- Developer control.
- Low visual overhead.
- Keyboard accessibility.
- Consistent state representation.

The UI should avoid unnecessary animations, decorative elements, or interactions that do not contribute to workspace management.

---

## 4. Application Window Model

Aegis shall support multiple window states appropriate for different stages of interaction.

The primary states are:

```text
Startup Window
Launcher Window
Workspace Progress Window
Workspace Ready Window
Workspace Builder
Settings Window
Diagnostic Window
```

The application may use a compact floating interface during normal workspace initialization and transition to a larger interface when the developer is creating or editing a workspace.

---

## 5. Startup Experience

Aegis is intended to start automatically with Windows when configured by the developer.

The startup sequence is:

```text
Windows Starts
      |
      v
Aegis Starts
      |
      v
Minimal Splash Window
      |
      v
Backend Initialization
      |
      v
Workspace Discovery
      |
      v
Workspace Launcher
```

The splash window should remain visually minimal.

It may display:

```text
Aegis
Preparing workspace manager...
```

The splash screen should not expose unnecessary implementation details.

---

## 6. Splash Window

The splash window should:

- Appear near the center of the screen.
- Remain compact.
- Have minimal visual chrome.
- Display the Aegis identity.
- Provide a small amount of startup feedback.
- Transition automatically to the launcher.

The splash window is not intended to become the primary application interface.

---

## 7. Persistent Application Window

After startup, the Aegis launcher should remain available as a compact application window.

The intended behavior is:

```text
+-----------------------------+
| Aegis                   -   |
|                             |
| Select Workspace             |
|                             |
|  DevOps                      |
|  DSA                         |
|  Android Development         |
|                             |
|  + Create Workspace          |
+-----------------------------+
```

The window should remain small enough that it does not interfere with the developer's normal desktop environment.

---

## 8. Always-on-Top Behavior

During workspace selection and initialization, Aegis may remain above other application windows.

The intended behavior is:

```text
Aegis
  |
  +-- Always visible
  |
  +-- Minimal footprint
  |
  +-- User can minimize
```

The always-on-top behavior shall not prevent the user from minimizing or closing the application.

When the developer explicitly minimizes Aegis, the application should respect that decision.

The exact window-management implementation shall be handled by the Flutter desktop layer and platform-specific window integration where required.

---

## 9. Launcher Interface

The launcher is the primary entry point after startup.

Its responsibilities are:

- Display available workspaces.
- Allow workspace selection.
- Provide workspace descriptions.
- Provide quick keyboard navigation.
- Provide workspace creation.
- Provide access to settings.

A simplified launcher may appear as:

```text
Aegis

Your Workspaces

[1] DevOps
    Development and DevOps environment

[2] DSA
    Data Structures and Algorithms

[3] Android Development
    Android application development

[+] Create Workspace
```

The launcher should not display unnecessary technical implementation details.

---

## 10. Workspace Selection

Workspace selection should support both mouse and keyboard interaction.

Recommended keyboard controls:

```text
Up Arrow       Move selection up
Down Arrow     Move selection down
Enter          Select workspace
Escape         Close or return
Number Keys    Quick-select workspace
```

The UI should provide a visible selection indicator.

Example:

```text
> DevOps
  DSA
  Android Development
```

The selected workspace should be launched with a single confirmation action.

---

## 11. Workspace Information

Each workspace entry may display:

```text
Name
Description
Resource Count
Last Used
Current Status
```

Example:

```text
DevOps

Development and DevOps environment

5 resources
Ready
```

However, the launcher should remain compact.

Detailed resource information belongs to the workspace progress and management interfaces.

---

## 12. Workspace Initialization Interface

After selecting a workspace, the UI transitions from the launcher to the initialization interface.

The intended behavior is:

```text
Launcher
   |
   v
Workspace Selected
   |
   v
Progress Interface
```

The interface may move to a compact position near the top-right portion of the screen.

The purpose is to keep the initialization status visible while allowing the developer to continue observing or interacting with the desktop environment.

---

## 13. Top-Right Progress Window

The progress interface should support a compact top-right layout.

Conceptually:

```text
                           +-----------------------------+
                           | DevOps Workspace            |
                           |                             |
                           | ✓ Visual Studio Code        |
                           | ✓ Aegis Project             |
                           | ✓ Terminal                  |
                           | ⟳ Ubuntu VM                 |
                           | ⟳ SSH Connectivity          |
                           |                             |
                           | Initializing...              |
                           | Elapsed: 42s                 |
                           +-----------------------------+
```

The window should provide sufficient information to understand what Aegis is currently doing without occupying a large portion of the screen.

---

## 14. Resource Status Representation

Each resource shall have a consistent visual state.

Recommended states include:

```text
○ Pending
⟳ Starting
⟳ Waiting
✓ Ready
↷ Skipped
⚠ Warning
✗ Failed
```

The exact icons may be implemented using Flutter icons rather than Unicode characters.

The meaning of each state shall remain consistent across the application.

---

## 15. Resource Progress Information

The progress interface should display:

```text
Resource Name
Current State
Current Operation
Elapsed Time
Optional Diagnostic Message
```

Example:

```text
⟳ Ubuntu SSH
Waiting for SSH connectivity
Attempt 8
Elapsed: 41s
```

This provides useful information during long-running operations such as VM boot or emulator startup.

---

## 16. Real-Time Updates

The progress interface shall be driven by backend execution events.

The flow is:

```text
Python Backend
      |
      | WebSocket Event
      v
Flutter State Manager
      |
      v
Progress UI
```

Flutter shall not independently poll operating-system resources to determine execution state.

The backend remains the authoritative source of workspace execution state.

---

## 17. Workspace Ready State

When all required resources reach their desired states, the progress interface should transition to a clear ready state.

Example:

```text
+-----------------------------+
|                             |
|          ✓                  |
|                             |
|     Workspace Ready         |
|                             |
|        DevOps               |
|                             |
|     Ready in 3.8 seconds    |
|                             |
+-----------------------------+
```

The ready state should communicate completion without requiring the developer to interpret individual resource states.

---

## 18. Workspace Ready Duration

The final state should display useful timing information.

Example:

```text
Workspace Ready

DevOps

Initialized in 3.83 seconds
Completed at 13:40:59
```

This provides immediate feedback about initialization performance.

Timing should be based on backend execution timestamps rather than Flutter UI rendering time.

---

## 19. Partial Readiness

If optional resources fail while required resources succeed, the UI should distinguish partial readiness from full readiness.

Example:

```text
Workspace Partially Ready

✓ Visual Studio Code
✓ Project
✓ Terminal
⚠ GitHub

3 required resources ready
1 optional resource unavailable
```

The UI should not display a full success state when a required resource has failed.

---

## 20. Failure Interface

A failed workspace should provide a concise explanation.

Example:

```text
Workspace Not Ready

✗ Ubuntu SSH

SSH connection could not be established.

Host:
10.25.96.234:22

Timeout:
240 seconds

[View Details]
[Retry]
[Back to Workspaces]
```

The initial view should remain concise.

Detailed technical information should be available through an expandable diagnostic interface.

---

## 21. Retry Behavior

A failed workspace or resource may support retrying.

The preferred behavior is:

```text
Failure
  |
  v
Retry
  |
  v
Re-detect State
  |
  v
Reconcile
  |
  v
Execute Required Operations
```

A retry should not blindly repeat every operation.

It should reuse the state and reconciliation model.

---

## 22. Create Workspace

The `Create Workspace` action shall open the Workspace Builder.

The intended workflow is:

```text
Launcher
    |
    v
Create Workspace
    |
    v
Workspace Builder
```

The builder should provide a structured interface for developers to define:

```text
Workspace Information
Resources
Desired States
Dependencies
Readiness Conditions
Execution Settings
```

The builder should generate a valid workspace definition rather than requiring users to manually write YAML.

---

## 23. Workspace Builder

The Workspace Builder should use a larger window or full-screen interface.

This is intentional because workspace creation requires more configuration than workspace selection.

Conceptually:

```text
+---------------------------------------------------------+
| Create Workspace                                  X    |
+---------------------------------------------------------+
|                                                         |
| Workspace Information                                   |
|                                                         |
| Name:        Android Development                        |
| ID:          android-development                        |
| Description: Android application environment            |
|                                                         |
| Resources                                               |
|                                                         |
| [ + Add Resource ]                                      |
|                                                         |
| Android Studio                                         |
| Android Project                                        |
| Pixel Emulator                                         |
| Terminal                                               |
|                                                         |
|                              [Cancel] [Validate] [Save] |
+---------------------------------------------------------+
```

---

## 24. Resource Builder

Adding a resource should begin with selecting its type.

Example:

```text
Add Resource

Select Resource Type

[ Application ]
[ Project ]
[ Terminal ]
[ Browser ]
[ Android Emulator ]
[ Virtual Machine ]
[ SSH Host ]
[ Service ]
[ File ]
[ Directory ]
```

The builder should dynamically display configuration fields appropriate to the selected resource type.

---

## 25. Dynamic Resource Configuration

Different resource types require different configuration.

For example:

```text
Application
    Executable
    Arguments
    Process Name

Virtual Machine
    Provider
    Machine Name

Android Emulator
    AVD Name
    Readiness Timeout

SSH Host
    Host
    Port
    Username
    Credential Reference
```

The UI should not expose irrelevant fields for a resource type.

This reduces configuration complexity and prevents invalid combinations.

---

## 26. Desired State Configuration

The builder shall allow developers to specify the desired state.

Example:

```text
Desired State

[ Running ▼ ]
```

Available states should depend on the selected resource provider.

For example:

```text
Virtual Machine:
Running
Stopped

Browser:
Open

SSH:
Reachable

Directory:
Exists
```

The UI should prevent unsupported state selections.

---

## 27. Dependency Configuration

The builder should allow a resource to depend on another resource.

Example:

```text
Resource:
Ubuntu SSH

Depends On:

[x] Ubuntu VM
[ ] Terminal
[ ] GitHub
```

The builder should prevent:

- Self-dependencies.
- Circular dependencies.
- References to deleted resources.

---

## 28. Readiness Configuration

Resources that require asynchronous startup should expose readiness settings.

Example:

```text
Readiness

Timeout:
[ 240 ] seconds

Retry Interval:
[ 5 ] seconds

Verification:
[ SSH Connectivity ]
```

Not every resource requires explicit readiness configuration.

The builder should show readiness options only when supported by the provider.

---

## 29. Workspace Validation

Before saving a workspace, the builder should validate:

```text
Workspace ID
Workspace Name
Resource IDs
Resource Configuration
Desired States
Dependencies
Dependency Cycles
Provider Availability
Readiness Configuration
```

Validation should occur before writing the workspace definition.

Example:

```text
Workspace validation failed.

Android Emulator

Missing required field:
AVD Name
```

The invalid field should be highlighted directly in the builder.

---

## 30. Workspace Preview

Before saving, the developer should be able to preview the generated workspace definition.

Example:

```text
Workspace Preview

DevOps
5 resources

VS Code
Aegis Project
Terminal
Ubuntu VM
Ubuntu SSH

[Edit]
[Validate]
[Save Workspace]
```

An optional advanced view may display the generated YAML.

The visual builder remains the primary configuration interface.

---

## 31. Advanced Configuration

Aegis may provide an advanced YAML editor for developers who prefer direct configuration.

The architecture should support:

```text
Visual Builder
      |
      v
Workspace Model
      |
      v
YAML Serialization
```

and:

```text
YAML Editor
      |
      v
Workspace Parser
      |
      v
Workspace Model
```

Both interfaces should operate on the same underlying workspace model.

---

## 32. Workspace Editing

Existing workspaces should be editable.

The workflow is:

```text
Workspace
    |
    v
Edit
    |
    v
Workspace Builder
    |
    v
Modify Configuration
    |
    v
Validate
    |
    v
Save
```

Editing a workspace definition should not automatically modify the currently running environment.

The developer must explicitly initialize the workspace again if the changes should be applied.

---

## 33. Workspace Deletion

Deleting a workspace should remove its Aegis configuration.

It should not automatically delete the resources represented by the workspace.

For example:

```text
Delete Workspace
```

should not implicitly mean:

```text
Delete Project
Stop VM
Uninstall Application
Delete Files
```

Workspace configuration and resource ownership must remain separate.

---

## 34. Settings Interface

The Settings interface may contain application-level configuration such as:

```text
Start with Windows
Always on Top
Default Workspace
Theme
Notification Preferences
Backend Port
Logging Level
Workspace Directory
```

Settings should be separated into:

```text
General
Appearance
Startup
Workspace
Advanced
Diagnostics
```

Only settings required by the current implementation should be exposed initially.

---

## 35. Startup Settings

The application should provide an option such as:

```text
Start Aegis with Windows
[✓]
```

When enabled, Aegis should register itself with the Windows startup mechanism.

The startup mechanism should not require administrator privileges unless Windows explicitly requires them for a selected configuration.

---

## 36. Always-on-Top Setting

The application may provide:

```text
Keep Aegis on top
[✓]
```

This setting should control the default window behavior.

The user should still be able to minimize the application.

Aegis must not prevent normal Windows window management.

---

## 37. Keyboard Accessibility

The application should be usable primarily through keyboard input.

Important actions should have keyboard equivalents:

```text
Workspace Selection
Arrow Keys
Enter

Back
Escape

Create Workspace
Ctrl + N

Search
Ctrl + K

Settings
Ctrl + ,

Retry
R

Cancel
Escape
```

The final shortcuts may change during implementation.

Keyboard navigation should remain consistent across the application.

---

## 38. Search and Workspace Discovery

As the number of workspaces grows, the launcher should support workspace search.

Example:

```text
Search workspaces...

> Android Development
  Android Testing
  Mobile Project
```

Search should operate on:

```text
Workspace Name
Workspace ID
Description
```

Resource configuration values do not need to be searchable by default.

---

## 39. Workspace Status Outside Initialization

The launcher may display the current state of workspaces.

Example:

```text
DevOps
● Ready

Android Development
○ Not Running

Networking
● Ready
```

This status should be based on current backend state when available.

The launcher should not continuously enforce workspace configuration merely because it displays the current state.

---

## 40. Notifications

Aegis may provide lightweight notifications for important events.

Examples:

```text
Workspace Ready
Workspace Failed
Optional Resource Failed
Workspace Cancelled
```

Notifications should not interrupt the developer unnecessarily.

Critical information should remain available in the Aegis interface.

---

## 41. Minimized State

When minimized, Aegis should remain available without occupying the main desktop area.

The application may use:

```text
Windows Taskbar
System Tray
```

as appropriate.

A future implementation may allow the developer to restore Aegis directly to the active workspace progress interface.

---

## 42. Window Positioning

Aegis should support intentional positioning for different UI states.

Recommended behavior:

```text
Startup:
Center

Workspace Launcher:
Compact Center

Workspace Initialization:
Top Right

Workspace Builder:
Full Screen / Maximized

Settings:
Centered Application Window
```

Window positioning should respect the current monitor configuration.

Aegis should not place a window outside the visible working area.

---

## 43. Multi-Monitor Support

The application should account for multi-monitor environments.

The UI should determine the appropriate display before positioning itself.

For example:

```text
Primary Monitor
      |
      v
Launcher

Workspace Progress
      |
      v
Monitor containing active developer workflow
```

The exact monitor-selection strategy shall be determined during implementation.

---

## 44. Responsive Layout

The Flutter UI shall use responsive layouts rather than fixed pixel coordinates wherever practical.

The application should adapt to:

```text
Different screen resolutions
Different DPI scaling
Different display sizes
Window resizing
Multi-monitor configurations
```

Compact interfaces may use minimum and maximum window dimensions.

The Workspace Builder should have a more flexible layout than the launcher.

---

## 45. Theme

The initial application may use a dark theme optimized for developer environments.

The architecture should nevertheless support:

```text
Dark
Light
System
```

Theme configuration should remain centralized.

Resource status indicators must remain distinguishable in every supported theme.

---

## 46. Visual Hierarchy

The UI should prioritize information in the following order:

```text
Workspace Name
      |
      v
Overall Workspace State
      |
      v
Current Resource
      |
      v
Resource Status
      |
      v
Progress / Timing
      |
      v
Detailed Diagnostics
```

The interface should not display low-level implementation information before the user needs it.

---

## 47. Diagnostic Details

Advanced diagnostic information may include:

```text
Provider
Resource ID
Current State
Desired State
Execution Decision
Attempt Count
Elapsed Time
Error Message
Backend Log Reference
```

Example:

```text
Ubuntu SSH

State:
FAILED

Desired:
REACHABLE

Decision:
WAIT_AND_VERIFY

Attempts:
48

Elapsed:
240s

Last Error:
Connection refused
```

Diagnostics should be accessible without overwhelming the primary progress interface.

---

## 48. Error Recovery UX

When a resource fails, the user should receive actionable choices.

Possible actions:

```text
Retry
View Details
Skip Resource
Return to Workspace
Open Settings
```

The available actions depend on the resource and workspace configuration.

The UI should not present actions that the backend cannot safely execute.

---

## 49. Backend Connection State

The Flutter UI should also represent the state of the local Python backend.

Possible states include:

```text
Connecting
Connected
Reconnecting
Unavailable
```

Example:

```text
Aegis Backend
● Connected
```

If the backend becomes unavailable:

```text
Aegis Backend
⚠ Reconnecting...
```

The UI should not falsely display workspace readiness while the backend state is unknown.

---

## 50. Application State Model

The Flutter application should maintain a high-level UI state such as:

```text
STARTING
READY
SELECTING_WORKSPACE
INITIALIZING_WORKSPACE
WORKSPACE_READY
PARTIALLY_READY
WORKSPACE_FAILED
BUILDING_WORKSPACE
EDITING_WORKSPACE
SETTINGS
```

The Flutter state model should be derived from backend events and application navigation state.

It should not duplicate the backend reconciliation engine.

---

## 51. Flutter Architecture

The Flutter client should use a layered structure.

Conceptually:

```text
+------------------------------------------------+
| Presentation                                   |
|                                                |
| Launcher / Progress / Builder / Settings       |
+-------------------------+----------------------+
                          |
                          v
+------------------------------------------------+
| UI State / View Models                         |
+-------------------------+----------------------+
                          |
                          v
+------------------------------------------------+
| API Client                                     |
| HTTP / WebSocket                               |
+-------------------------+----------------------+
                          |
                          v
                 Python Backend
```

The UI layer should not contain resource execution logic.

---

## 52. Flutter State Management

The application should use a predictable state-management approach.

The state-management solution should provide:

- Reactive UI updates.
- Clear state ownership.
- Separation between UI and API communication.
- WebSocket event propagation.
- Workspace selection state.
- Workspace builder state.
- Workspace run state.

The exact Flutter state-management library may be selected during implementation.

The architecture should avoid introducing unnecessary dependencies before the application's state model is stable.

---

## 53. API Client Layer

Flutter should communicate with the backend through a dedicated API client.

Conceptually:

```text
Flutter UI
    |
    v
Workspace Controller
    |
    v
Aegis API Client
    |
    +---- HTTP Client
    |
    +---- WebSocket Client
    |
    v
Python Backend
```

The API client should convert backend responses into Flutter domain models.

UI widgets should not directly construct HTTP requests.

---

## 54. Flutter Domain Models

The Flutter client should maintain models corresponding to the API contract.

Examples include:

```text
WorkspaceModel
ResourceModel
WorkspaceRunModel
ResourceStatusModel
ExecutionEventModel
ApplicationSettingsModel
```

These models represent API data.

They should not contain host-specific execution logic.

---

## 55. UI and Backend Separation

The architecture shall maintain a strict separation:

```text
Flutter:
"What should be displayed?"

Python:
"What should happen?"

Resource Provider:
"How is it performed on this system?"
```

This separation is one of the most important architectural boundaries in Aegis 2.0.

---

## 56. User Workflow

The primary developer workflow is:

```text
Windows Starts
      |
      v
Aegis Starts
      |
      v
Splash
      |
      v
Workspace Launcher
      |
      v
Developer Selects Workspace
      |
      v
Compact Progress Window
      |
      v
State Detection
      |
      v
Reconciliation
      |
      v
Execution
      |
      v
Verification
      |
      v
Workspace Ready
```

The developer should be able to move directly from workspace selection to productive work.

---

## 57. Workspace Creation Workflow

A developer creating a new workspace follows:

```text
Launcher
    |
    v
Create Workspace
    |
    v
Workspace Builder
    |
    v
Workspace Metadata
    |
    v
Add Resources
    |
    v
Configure Desired States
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
Preview
    |
    v
Save
```

The developer should not need to understand the internal execution engine to create a normal workspace.

---

## 58. UX for Advanced Developers

Advanced users should retain direct control through:

```text
YAML Editing
Advanced Resource Configuration
Diagnostic Logs
Execution Details
Backend Status
Workspace Import/Export
```

The visual interface should simplify common operations without preventing advanced configuration.

This allows Aegis to support both:

```text
Developer who wants simple workspace setup
```

and:

```text
Developer who wants complete workspace control
```

---

## 59. Accessibility

The UI should consider:

- Keyboard navigation.
- Sufficient text contrast.
- Clear status indicators.
- Scalable text.
- Tooltips for unfamiliar controls.
- Avoidance of color-only status representation.
- Screen-reader compatibility where practical.

Resource states should be communicated through both icons and text rather than color alone.

---

## 60. Performance Requirements

The UI should remain responsive while the backend performs long-running operations.

The Flutter main UI thread must not be blocked by:

```text
VM startup
SSH polling
Android emulator startup
Application launching
Workspace reconciliation
File operations
```

These operations belong to the Python backend.

The UI should update asynchronously through the communication layer.

---

## 61. Startup Performance

The startup interface should appear quickly after Windows launches Aegis.

The application should avoid delaying the initial UI while performing expensive workspace inspection.

The preferred sequence is:

```text
Start UI
    |
    v
Display Splash
    |
    v
Initialize Backend
    |
    v
Load Workspace Metadata
    |
    v
Display Launcher
```

Detailed resource detection should occur when a workspace is selected unless required for launcher-level status.

---

## 62. UI Architecture Invariants

The following rules shall remain valid throughout Aegis 2.0 development:

1. Flutter shall provide the desktop user interface.
2. Python shall remain responsible for workspace orchestration.
3. Flutter shall not directly execute host-system operations.
4. The backend shall remain the authoritative source of resource execution state.
5. Workspace initialization shall be represented through real-time progress events.
6. The launcher shall remain compact and easy to access.
7. The workspace initialization interface may remain compact and top-right positioned.
8. Workspace creation and editing shall use a larger configuration interface.
9. Aegis shall support keyboard-first workspace selection.
10. Users shall be able to minimize Aegis.
11. Always-on-top behavior shall remain user-controllable.
12. Workspace deletion shall not automatically delete external resources.
13. Resource states shall not be represented by color alone.
14. Long-running backend operations shall never block the Flutter UI.
15. The visual Workspace Builder and advanced configuration should use the same underlying workspace model.
16. UI state shall not become a second orchestration engine.
17. Detailed diagnostics shall remain available without overwhelming the primary interface.
18. The application should remain useful without requiring cloud connectivity.

---

## 63. Final UI/UX Model

The complete Aegis 2.0 UI architecture is summarized as:

```text
                         AEGIS
                           |
              +------------+------------+
              |                         |
          STARTUP                    USER
              |                         |
              v                         v
           SPLASH                 WORKSPACE
              |                    LAUNCHER
              |                         |
              |              +----------+----------+
              |              |                     |
              |              v                     v
              |        SELECT WORKSPACE       CREATE WORKSPACE
              |              |                     |
              |              v                     v
              |       PROGRESS WINDOW       WORKSPACE BUILDER
              |              |                     |
              |              v                     v
              |       REAL-TIME STATUS         VALIDATION
              |              |                     |
              |              v                     v
              |       WORKSPACE READY          SAVE
              |                                    |
              +------------------------------------+
```

The intended user experience can be summarized as:

```text
Choose the environment.

Aegis determines what is already ready.

Aegis prepares what is missing.

Aegis shows what is happening.

Aegis verifies the result.

The developer starts working.
```

The UI architecture therefore supports the central purpose of Aegis 2.0: transforming workspace initialization from a collection of repetitive application-launching tasks into a simple, state-aware developer workflow.