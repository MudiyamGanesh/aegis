# Component Diagram

## Purpose

This diagram illustrates the major components of Aegis and the relationships between them.

It provides a high-level architectural overview without exposing implementation details.

---

## Component Diagram

                           +--------------------+
                           |       User         |
                           +--------------------+
                                      |
                                      |
                                      v
                           +--------------------+
                           |     Launcher UI    |
                           |--------------------|
                           | Splash Screen      |
                           | Workspace Selector |
                           | Progress Window    |
                           +--------------------+
                                      |
                                      |
                                      v
                     +--------------------------------+
                     |      Workspace Engine          |
                     |--------------------------------|
                     | Load Workspace                |
                     | Parse YAML                    |
                     | Build Execution Plan          |
                     +--------------------------------+
                          |                 |
                          |                 |
                validates |                 | executes
                          |                 |
                          v                 v
              +----------------+     +---------------------+
              |   Validator    |     |  Action Executor    |
              +----------------+     +---------------------+
                                             |
                                             |
                                             v
                                   +----------------------+
                                   |    Action Manager    |
                                   +----------------------+
                                             |
                                             |
                                             v
                                   +----------------------+
                                   |   Action Registry    |
                                   +----------------------+
                                             |
      ------------------------------------------------------------------------
      |            |              |            |            |                  |
      v            v              v            v            v                  v
+-------------+ +-------------+ +-----------+ +-----------+ +-------------+ +-----------+
| launch_app  | |open_project | | open_url  | | terminal  | | virtualbox  | |    ssh    |
+-------------+ +-------------+ +-----------+ +-----------+ +-------------+ +-----------+
      |                                                                     |
      |                                                                     |
      ------------------------------------------------------------------------
                                   |
                                   |
                                   v
                          +------------------+
                          | Operating System |
                          +------------------+
                                   |
                                   |
          -------------------------------------------------------
          |              |              |             |          |
          v              v              v             v          v
      Applications     Browser      File System   VirtualBox   Network
                                   |
                                   |
                                   v
                           +----------------+
                           |     Logger     |
                           +----------------+

---

## Component Responsibilities

### Launcher UI

Responsible for user interaction.

Responsibilities:

- Display splash screen
- Display workspace launcher
- Display execution progress

The UI never performs orchestration.

---

### Workspace Engine

Acts as the central coordinator.

Responsibilities:

- Load workspace profile
- Parse YAML
- Validate workspace
- Build execution plan
- Invoke Action Executor

---

### Validator

Checks workspace integrity before execution.

Examples:

- Missing files
- Missing applications
- Invalid configuration
- Missing virtual machine

---

### Action Executor

Executes actions sequentially.

Responsibilities:

- Iterate through actions
- Request Action Registry
- Execute action
- Handle failures
- Report progress

---

### Action Registry

Maps action types to their implementation modules.

Example:

launch_app
↓

LaunchAppAction

This removes action-specific logic from the executor.

---

### Action Modules

Perform one specific operation.

Each module has a single responsibility.

Examples:

- Launch application
- Open folder
- Execute command
- Verify SSH
- Wait

---

### Logger

Records execution details.

The logger receives events from the execution engine and stores them for debugging and auditing.

---

## Design Notes

The architecture follows these principles:

- Separation of Responsibilities
- Modular Design
- Configuration-Driven Execution
- Extensible Action System
- Offline-First Operation

No component directly accesses another component unless explicitly shown in this diagram.