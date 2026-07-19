# Class Relationship Diagram

## Purpose

This diagram illustrates the primary classes that make up Aegis and the relationships between them.

It serves as the blueprint for the implementation of the application's object-oriented architecture.

The relationships shown here represent collaboration and ownership rather than low-level implementation details.

---

# Class Relationship Diagram

```
                                  +----------------------+
                                  |       Launcher       |
                                  +----------------------+
                                  | +start()            |
                                  | +show_splash()      |
                                  | +show_launcher()    |
                                  +----------+-----------+
                                             |
                                             |
                                             v
                             +-------------------------------+
                             |       WorkspaceEngine         |
                             +-------------------------------+
                             | +load_workspace()             |
                             | +validate()                  |
                             | +build_execution_plan()      |
                             | +execute()                  |
                             +------+------------------------+
                                    |
               ---------------------+---------------------
               |                    |                    |
               |                    |                    |
               v                    v                    v
      +----------------+   +----------------+   +----------------+
      |   Validator    |   | ActionExecutor |   |     Logger     |
      +----------------+   +----------------+   +----------------+
      | +validate()    |   | +execute()     |   | +log()         |
      +-------+--------+   +-------+--------+   +----------------+
                              |
                              |
                              v
                    +----------------------+
                    |    ActionManager     |
                    +----------------------+
                    | +get_action()        |
                    | +register_action()   |
                    +----------+-----------+
                               |
             -----------------------------------------------
             |             |            |                  |
             |             |            |                  |
             v             v            v                  v
     +---------------+ +---------------+ +---------------+ +---------------+
     | LaunchAppAction| | OpenURLAction | | TerminalAction| | VirtualBoxAction|
     +---------------+ +---------------+ +---------------+ +---------------+
             \             |            |                  /
              \            |            |                 /
               \           |            |                /
                \          |            |               /
                 +--------------------------------------+
                 |           BaseAction                 |
                 +--------------------------------------+
                 | +validate()                         |
                 | +execute()                          |
                 +------------------+-------------------+
                                    |
                                    |
                                    v
                           +----------------------+
                           |    ActionResult      |
                           +----------------------+
                           | success              |
                           | message              |
                           | duration             |
                           +----------------------+

                    +----------------------+
                    |      Workspace       |
                    +----------------------+
                    | name                 |
                    | description          |
                    | version              |
                    | actions              |
                    +----------------------+

                    +----------------------+
                    |  ExecutionContext    |
                    +----------------------+
                    | workspace            |
                    | logger               |
                    | current_action       |
                    | shared_data          |
                    +----------------------+
```

---

# Class Responsibilities

## Launcher

Responsible for all user interaction.

Does not perform orchestration or execute actions.

---

## WorkspaceEngine

Acts as the central coordinator of the application.

Responsibilities:

- Load workspace
- Validate workspace
- Build execution plan
- Coordinate execution

---

## Validator

Validates workspace profiles and action parameters before execution.

---

## ActionExecutor

Executes actions in sequence.

It controls the execution lifecycle but does not implement individual actions.

---

## ActionManager

Maintains the registry of available action types.

Responsibilities:

- Register actions
- Resolve action types
- Create action instances

---

## BaseAction

Defines the common interface for every action.

Every action module must inherit from this class.

---

## Action Modules

Concrete implementations of individual operations.

Examples:

- LaunchAppAction
- OpenProjectAction
- OpenURLAction
- TerminalAction
- VirtualBoxAction
- SSHAction

---

## ActionResult

Represents the outcome of an executed action.

Every action returns an ActionResult.

---

## Workspace

Represents a parsed workspace profile.

Contains metadata and the ordered list of actions.

---

## ExecutionContext

Provides shared execution state to all actions.

Typical contents include:

- Workspace
- Logger
- Current action
- Shared variables
- Execution state

Actions should not store persistent execution state internally.

---

# Relationship Summary

| Source | Relationship | Target |
|---------|--------------|--------|
| Launcher | Uses | WorkspaceEngine |
| WorkspaceEngine | Uses | Validator |
| WorkspaceEngine | Uses | ActionExecutor |
| WorkspaceEngine | Uses | Logger |
| ActionExecutor | Uses | ActionManager |
| ActionManager | Creates | BaseAction implementations |
| BaseAction | Returns | ActionResult |
| WorkspaceEngine | Owns | Workspace |
| ActionExecutor | Passes | ExecutionContext |

---

# Design Principles

The class architecture follows these principles:

- Single Responsibility Principle
- Open/Closed Principle
- Dependency Inversion
- Composition over Inheritance
- Modular Design
- Extensibility
- Loose Coupling

Every class has one clearly defined responsibility and collaborates through well-defined interfaces.