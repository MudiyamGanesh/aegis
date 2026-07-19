# System Architecture

## 1. Overview

Aegis is built around a modular architecture in which each component has a single responsibility.

The application reads a workspace profile, validates it, executes every action in sequence, reports progress to the user, records execution logs, and exits after the workspace is ready.

The execution engine never contains workspace-specific logic.

Instead, workspace behavior is entirely defined through configuration files.

---

# 2. Architectural Principles

The architecture follows these principles.

## Single Responsibility

Every module should perform one clearly defined task.

Examples:

- The Launcher displays the workspace selector.
- The Workspace Engine loads workspace profiles.
- The Validator checks prerequisites.
- The Action Executor executes actions.
- Action Modules perform individual operations.

---

## Configuration Driven

Workspace behavior is defined entirely through YAML configuration files.

Adding or modifying workspaces should not require changing Python source code.

---

## Modular

Every action exists as an independent module.

The execution engine delegates execution to the appropriate action.

---

## Extensible

New action types should be added by implementing a new action module without modifying existing engine logic.

---

## Predictable

Workspace execution should always produce deterministic results.

The same workspace profile should execute the same sequence of actions every time.

---

# 3. High-Level Architecture

```
                Windows Login
                      │
                      ▼
              Aegis Launcher
                      │
                      ▼
           Workspace Selection
                      │
                      ▼
            Workspace Engine
                      │
         Load Workspace Profile
                      │
                      ▼
               Validator
                      │
          Validation Successful?
             │               │
             │               │
            No              Yes
             │               │
             ▼               ▼
      Display Error     Action Executor
                              │
                              ▼
                      Execute Actions
                              │
                              ▼
                       Progress UI
                              │
                              ▼
                          Logger
                              │
                              ▼
                    Workspace Complete
                              │
                              ▼
                         Exit Aegis
```

---

# 4. Component Overview

## Launcher

### Responsibility

Provides the startup interface.

### Responsibilities

- Display splash screen
- Discover workspace profiles
- Display workspace list
- Receive user selection
- Invoke Workspace Engine

The Launcher performs no execution logic.

---

## Workspace Engine

### Responsibility

Coordinates workspace execution.

### Responsibilities

- Read workspace profile
- Parse YAML
- Create execution plan
- Invoke Validator
- Invoke Action Executor
- Notify UI
- Notify Logger

The Workspace Engine never performs actions directly.

---

## Validator

### Responsibility

Verify that workspace requirements are satisfied before execution begins.

### Validation Examples

- Application exists
- Folder exists
- File exists
- Virtual Machine exists
- Configuration is valid

Validation prevents partially initialized workspaces.

---

## Action Executor

### Responsibility

Execute actions sequentially.

Responsibilities include:

- Identify action type
- Load appropriate action module
- Execute action
- Handle errors
- Report status
- Continue or stop depending on action importance

The executor does not know how individual actions work.

---

## Action Modules

Each action module implements one specific operation.

Examples:

- launch_app
- open_project
- open_folder
- open_file
- open_url
- terminal
- run_command
- virtualbox
- ssh
- wait

Every module exposes a common execution interface.

---

## Logger

Responsible for recording execution details.

Example information:

- Timestamp
- Workspace
- Action
- Result
- Duration
- Error message

---

## Progress UI

Displays execution status.

Example:

```
Preparing DevOps Workspace...

✓ VS Code

✓ Project

✓ Terminal

⟳ Ubuntu VM

...
```

The Progress UI only displays information.

It never controls execution.

---

# 5. Execution Lifecycle

```
Start

↓

Launcher

↓

Workspace Selected

↓

Load YAML

↓

Validate Workspace

↓

Build Execution Plan

↓

Execute Actions

↓

Update Progress

↓

Log Results

↓

Workspace Ready

↓

Exit
```

---

# 6. Action Lifecycle

Every action follows the same lifecycle.

```
Receive Action

↓

Validate Parameters

↓

Execute

↓

Success?
     │
     │
 ┌───┴────┐
 │        │
Yes       No
 │         │
 ▼         ▼
Log      Required?
            │
      ┌─────┴─────┐
      │           │
     Yes         No
      │           │
      ▼           ▼
Stop         Log Failure

↓

Next Action
```

---

# 7. Module Relationships

```
Launcher
      │
      ▼
Workspace Engine
      │
      ├────────► Validator
      │
      ├────────► Action Executor
      │
      ├────────► Progress UI
      │
      └────────► Logger

Action Executor

      │

      ├────────► Launch App

      ├────────► Open Project

      ├────────► Terminal

      ├────────► VirtualBox

      ├────────► SSH

      └────────► Wait
```

---

# 8. Directory Structure

```
Aegis/

actions/
engine/
ui/
workspaces/
assets/
logs/

aegis.py
launcher.py
```

Each directory has a single responsibility.

---

# 9. Error Handling Strategy

Errors are classified into two categories.

## Required Action Failure

Examples:

- VS Code missing
- Project folder missing
- Ubuntu VM missing

Result:

Workspace execution stops immediately.

---

## Optional Action Failure

Examples:

- Browser failed to open
- Spotify unavailable
- Optional documentation missing

Result:

Failure is logged.

Workspace execution continues.

---

# 10. Startup Sequence

```
Windows Login

↓

Aegis Starts

↓

Splash Screen

↓

Workspace Launcher

↓

Workspace Selected

↓

Validation

↓

Execution

↓

Progress Window

↓

Workspace Ready

↓

Aegis Exits
```

---

# 11. Design Goals

The architecture is designed to achieve:

- Simplicity
- Predictability
- Maintainability
- Extensibility
- Reliability
- Fast Startup
- Clear Separation of Responsibilities