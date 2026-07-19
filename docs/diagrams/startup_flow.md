# Startup Flow

## Purpose

This diagram illustrates the complete startup sequence of Aegis, beginning when the user logs into Windows and ending when the application exits after successfully preparing a workspace.

The startup flow represents the primary execution path of the application.

---

# Startup Flow

```
                 Windows Login
                       │
                       ▼
              Aegis Starts Automatically
                       │
                       ▼
             Initialize Application
                       │
                       ▼
              Load Configuration
                       │
                       ▼
             Initialize Logger
                       │
                       ▼
             Display Splash Screen
                       │
                       ▼
          Discover Workspace Profiles
                       │
                       ▼
           Display Workspace Launcher
                       │
                       ▼
           User Selects Workspace
                       │
                       ▼
           Load Workspace Profile
                       │
                       ▼
          Parse YAML Configuration
                       │
                       ▼
             Validate Workspace
                       │
              ┌────────┴────────┐
              │                 │
              ▼                 ▼
      Validation Failed    Validation Passed
              │                 │
              ▼                 ▼
       Display Error      Build Execution Plan
              │                 │
              ▼                 ▼
          Exit Aegis      Open Progress Window
                                │
                                ▼
                       Execute Workspace Actions
                                │
                                ▼
                      All Actions Completed?
                         ┌────────┴────────┐
                         │                 │
                         ▼                 ▼
                        No                Yes
                         │                 │
                         ▼                 ▼
                Handle Action Result   Display Success
                         │                 │
                         └────────┬────────┘
                                  │
                                  ▼
                          Write Final Log
                                  │
                                  ▼
                             Exit Aegis
```

---

# Startup Stages

## Stage 1 – Application Initialization

Tasks performed:

- Start Aegis
- Load configuration
- Initialize logging
- Prepare application resources

No user interaction occurs during this stage.

---

## Stage 2 – Workspace Selection

Tasks performed:

- Discover workspace profiles
- Display launcher
- Wait for user selection

The user performs the only required interaction in the entire workflow.

---

## Stage 3 – Workspace Preparation

Tasks performed:

- Load workspace profile
- Parse YAML
- Validate configuration
- Verify dependencies
- Generate execution plan

Execution proceeds only if validation succeeds.

---

## Stage 4 – Workspace Execution

Tasks performed:

- Execute actions
- Update progress
- Record execution events

Execution continues until all actions have either completed successfully or a required action fails.

---

## Stage 5 – Completion

Tasks performed:

- Display completion message
- Write execution summary
- Release resources
- Exit application

---

# Failure Path

The startup process may terminate early if:

- Configuration file is invalid
- Workspace profile is missing
- Required dependency is unavailable
- Required action fails during execution

In these cases:

1. An error is displayed.
2. The failure is logged.
3. Aegis exits gracefully.

---

# User Interaction Summary

| Stage | User Interaction |
|--------|------------------|
| Initialization | None |
| Workspace Selection | Select workspace |
| Validation | None |
| Execution | None |
| Completion | None |

The user performs exactly one action:

**Select a workspace.**

---

# Design Goals

The startup flow is designed to achieve:

- Fast startup
- Minimal user interaction
- Predictable execution
- Clear progress reporting
- Graceful failure handling