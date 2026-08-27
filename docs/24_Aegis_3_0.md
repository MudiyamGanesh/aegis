# Aegis 3.0 — Product and Implementation Reference

## Purpose

This document is the implementation reference for Aegis 3.0. It converts the existing architecture and First Vertical Slice into a practical desktop application roadmap. Every implementation phase should contribute directly to visible or functional product behavior.

Aegis 3.0 enables a developer to define, save, manage, and launch a custom local workspace containing resources such as applications, terminals, commands, files, folders, and browser targets.

The primary end-to-end experience is:

```text
Open Aegis
    ↓
View saved workspaces
    ↓
Create or select a workspace
    ↓
Add and configure resources
    ↓
Configure dependencies and execution behavior
    ↓
Save the workspace
    ↓
Launch the workspace
    ↓
Observe execution progress
    ↓
Reach READY or FAILED
    ↓
Edit or launch again later
```

## Product Principles

- The user declares desired workspace state; Aegis reconciles the environment toward it.
- The Flutter client does not perform host orchestration directly.
- The Python backend remains responsible for validation, persistence, planning, orchestration, verification, and structured progress.
- Provider-specific host behavior remains inside providers.
- The UI consumes structured execution state rather than inferring state from arbitrary log strings.
- User-created workspaces must survive application restart.
- YAML remains the preferred portable workspace definition format.
- Every phase must produce a meaningful visible or functional application increment.
- Existing First Vertical Slice behavior must not be broken without a verified replacement.

## Current Foundation

The following foundations already exist and should be reused rather than rebuilt:

- Domain models
- Desired and current resource state models
- Provider abstraction and resolution
- State detection and comparison
- State reconciliation
- Post-execution verification
- Dependency resolution
- Execution planning
- Required and optional resource handling
- Retry and timeout evaluation
- Execution orchestration
- Flutter desktop frontend
- FastAPI backend
- Local frontend/backend communication
- First Vertical Slice with real generic application launching and duplicate-launch prevention

The First Vertical Slice established the core lifecycle:

```text
Validate → Detect → Reconcile → Execute if required → Verify → Retry or Complete
```

Aegis 3.0 builds product functionality on top of this foundation.

## Product Boundary

The priority resource categories are:

1. Generic Application
2. Generic Command
3. Terminal
4. File
5. Folder
6. Browser or project target where practical

Complex integrations such as VirtualBox, SSH, Android Emulator, cloud infrastructure, and container orchestration are outside the priority path unless they become necessary for the final product.

---


Initial Architecture should be:

```text
┌───────────────────────────────────────────────────────────┐
│                    Aegis Desktop App                      │
│                                                           │
│  ┌─────────────────────────────────────────────────────┐  │
│  │                  Flutter Client                     │  │
│  │                                                     │  │
│  │  Launcher │ Initialization │ Ready │ Builder       │  │
│  │                                                     │  │
│  │  Window Management │ Workspace UI │ Settings       │  │
│  └──────────────────────────┬──────────────────────────┘  │
│                             │                             │
│                    Local Application API                 │
│                             │                             │
│  ┌──────────────────────────▼──────────────────────────┐  │
│  │                 Python Backend                      │  │
│  │                                                     │  │
│  │  Workspace Management                               │  │
│  │  State Detection                                    │  │
│  │  Dependency Resolution                              │  │
│  │  Execution Planning                                 │  │
│  │  Action Execution                                   │  │
│  │  Verification                                       │  │
│  │  Event / Progress Reporting                         │  │
│  └──────────────────────────┬──────────────────────────┘  │
│                             │                             │
│  ┌──────────────────────────▼──────────────────────────┐  │
│  │             Host Integration Layer                  │  │
│  │                                                     │  │
│  │ Windows APIs │ PowerShell │ subprocess              │  │
│  │ VirtualBox   │ SSH        │ Browser                 │  │
│  │ Filesystem   │ Processes  │ Applications            │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                           │
│  ┌─────────────────────────────────────────────────────┐  │
│  │                 Persistence Layer                   │  │
│  │                                                     │  │
│  │ Workspace Definitions │ Settings │ Metadata         │  │
│  └─────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────┘
```

## The 10 Application Phases
### Phase 1 — Real Workspace Launcher

Replace the current demo-oriented screen with the actual Aegis home experience.

The user should see:

- Available workspaces
    
- Workspace name and description
    
- Resource count
    
- Launch button
    
- Create Workspace button
    
- Edit/Delete options where appropriate
    

**Visible result:** Aegis starts as an actual workspace manager instead of a demo screen.

---
### Phase 2 — Workspace Persistence and Management

Make workspaces real user-managed objects instead of repository demo files.

The user should be able to:

- Create a workspace
    
- Save it
    
- Load it after restarting Aegis
    
- Update it
    
- Delete it
    
- List all saved workspaces
    

Workspace definitions remain portable and file-based, with YAML as the primary representation.

**Visible result:** Creating a workspace actually creates something that survives application restarts.

---
### Phase 3 — Workspace Builder: Basic Workspace Creation

Build the first real Workspace Builder UI.

The developer can enter:

- Workspace name
    
- Description
    
- Basic metadata
    

Then add resources to the workspace.

Initially, this phase focuses on making the builder usable rather than supporting every provider.

**Visible result:** The developer can click **Create Workspace** and build one from the UI.

---
### Phase 4 — Resource Builder and Generic Resource Configuration

This is where Aegis starts becoming genuinely useful.

The developer should be able to add resources such as:

- Application
    
- Terminal
    
- Command
    
- File
    
- Folder
    

Each resource gets configuration fields appropriate to its provider, such as:

- Executable path
    
- Arguments
    
- Working directory
    
- File/folder path
    
- Desired state
    
- Required/optional
    

The architecture explicitly requires resource configuration to remain provider-specific while the execution core stays generic.

**Visible result:** A developer can construct a multi-resource workspace without editing YAML manually.

---
### Phase 5 — Dependencies and Execution Configuration

Extend the builder so resources can actually work together as a workspace.

The user should be able to define:

- Resource dependencies
    
- Required vs optional resources
    
- Retry configuration
    
- Timeout configuration
    

For example:

```text
Terminal
    ↓
Start Backend

VS Code
    ↓
Open Project

Browser
    ↓
Open Local Application
```

The execution engine foundation already supports dependency ordering, required/optional resources, and retry/timeout semantics. This phase exposes those capabilities through the application.

**Visible result:** A developer can visually configure how resources relate to each other.

---
### Phase 6 — Real Workspace Execution Interface

Replace the current FVS execution display with a reusable execution screen.

When launching a workspace, the UI should show every resource and its real status:

```text
My Development Workspace

✓ VS Code
✓ Project Folder
⟳ Windows Terminal
✓ Backend Command
⟳ Browser

Workspace Starting...
```

The UI must reflect structured backend execution state rather than infer state from arbitrary logs.

**Visible result:** A real workspace visibly comes alive while Aegis launches it.

---

### Phase 7 — Expand Real Providers

The FVS already proved the `GenericApplicationProvider`.

Now add the most valuable providers for the three-week target.

Priority should be:

1. Generic Application
    
2. Generic Command
    
3. File
    
4. Folder
    
5. Terminal
    
6. Browser/project opening where practical
    

The goal is **not** to implement every provider mentioned in the architecture. Complex integrations such as VirtualBox, SSH, Android Emulator, and Android Studio can consume disproportionate time.

The important thing is that a developer can build useful workspaces from common local resources.

**Visible result:** Aegis can launch and manage several different types of real developer resources.

---
### Phase 8 — Workspace Editing and Full Management Loop

Close the management loop.

A user should be able to:

```text
Create Workspace
      ↓
Add Resources
      ↓
Save
      ↓
Launch
      ↓
Return to Launcher
      ↓
Edit
      ↓
Save Changes
      ↓
Launch Again
```

This phase is important because, without editing, the builder would still feel like a prototype.

**Visible result:** Aegis behaves like an actual workspace management application.

---
### Phase 9 — Application State, Settings, and Diagnostics

Add the operational features needed for a usable desktop application.

This includes:

- Recent workspaces
    
- Last selected workspace
    
- Backend connection status
    
- Error display
    
- Diagnostics screen
    
- Structured logs
    
- Basic application preferences
    

The architecture separates workspace definitions, application settings, runtime state, and logs rather than treating them as one persistence mechanism.

**Visible result:** The application feels persistent and manageable instead of temporary.

---
### Phase 10 — End-to-End Hardening and Final Product

The final phase should not introduce major architecture.

It should focus on making the complete flow reliable:

```text
Start Aegis
    ↓
Workspace Launcher
    ↓
Create Workspace
    ↓
Add Resources
    ↓
Configure Resources
    ↓
Configure Dependencies
    ↓
Save Workspace
    ↓
Restart Aegis
    ↓
Workspace Still Exists
    ↓
Launch Workspace
    ↓
Resources Execute
    ↓
Real-Time Progress
    ↓
Workspace Ready / Failed
```

This phase should include:

- End-to-end testing
    
- Error handling cleanup
    
- UI cleanup
    
- Regression testing
    
- Provider testing
    
- API testing
    
- Flutter testing
    
- Git/release cleanup
    

The architecture explicitly recommends small, independently verifiable milestones and preserving working behavior until replacements are verified.

---
## The actual sequence

The most important thing is that these phases are **not ten disconnected technical tasks**.

They form one continuous product:

```text
Phase 1
Launcher
   ↓
Phase 2
Real Workspaces
   ↓
Phase 3
Create Workspace
   ↓
Phase 4
Add Resources
   ↓
Phase 5
Configure Execution
   ↓
Phase 6
Watch Execution
   ↓
Phase 7
More Real Resource Types
   ↓
Phase 8
Edit and Manage
   ↓
Phase 9
Persistence + Diagnostics
   ↓
Phase 10
Reliable Final Application
```
