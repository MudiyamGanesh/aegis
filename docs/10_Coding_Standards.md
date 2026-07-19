# 10. Coding Standards

## Purpose

This document defines the coding standards and development guidelines for the Aegis project.

Its purpose is to ensure that the codebase remains consistent, readable, maintainable, and scalable as the project evolves.

All contributors should follow these standards unless a documented architectural decision explicitly states otherwise.

---

# Target Environment

| Item | Standard |
|------|----------|
| Language | Python 3.14+ |
| Operating System | Windows 11 (Version 1) |
| Encoding | UTF-8 |
| Line Endings | LF |
| Version Control | Git |
| Configuration Format | YAML |

---

# Design Principles

Every component in Aegis should follow these principles:

- Single Responsibility Principle (SRP)
- Open/Closed Principle (OCP)
- Composition over Inheritance
- Loose Coupling
- High Cohesion
- Explicit is Better Than Implicit
- Readability over Cleverness

The architecture should always prioritize simplicity and maintainability over unnecessary abstraction.

---

# Project Structure

Every module must belong to its appropriate package.

```
actions/
core/
engine/
ui/
workspaces/
docs/
assets/
logs/
```

Cross-package dependencies should be minimized.

---

# Naming Conventions

## Files

Use lowercase with underscores.

Examples:

```
workspace_engine.py
execution_context.py
action_result.py
```

---

## Classes

Use PascalCase.

Examples:

```
WorkspaceEngine
ActionExecutor
ExecutionContext
LaunchAppAction
```

---

## Functions and Methods

Use snake_case.

Examples:

```
load_workspace()
validate()
execute()
build_execution_plan()
```

---

## Variables

Use descriptive snake_case.

Good:

```python
workspace_name
current_action
execution_time
```

Avoid:

```python
x
temp
obj
```

unless used for short-lived local variables.

---

## Constants

Use uppercase.

```python
DEFAULT_TIMEOUT

APP_NAME

SUPPORTED_VERSION
```

Store shared constants in:

```
core/constants.py
```

---

# Type Hints

Type hints are required for all public methods.

Example:

```python
def load_workspace(path: Path) -> Workspace:
    ...
```

Avoid omitting return types.

---

# Docstrings

Every public class and public method should include a docstring.

Use Google-style docstrings.

Example:

```python
def execute(context: ExecutionContext) -> ActionResult:
    """
    Executes the action.

    Args:
        context: Shared execution context.

    Returns:
        Standardized action result.
    """
```

Private helper methods may omit docstrings if their purpose is obvious.

---

# Imports

Imports should be grouped in the following order:

1. Standard Library
2. Third-party Libraries
3. Local Project Imports

Example:

```python
from pathlib import Path
import subprocess

import yaml

from core.workspace import Workspace
```

Avoid wildcard imports.

Never use:

```python
from module import *
```

---

# Class Design

Every class should have one clearly defined responsibility.

Large classes should be split into smaller components instead of accumulating unrelated functionality.

Prefer composition over inheritance whenever practical.

---

# BaseAction Rules

Every action module must inherit from:

```
BaseAction
```

Every action must implement:

```python
validate()

execute()
```

Actions must:

- Validate their own parameters.
- Perform one operation.
- Return an ActionResult.

Actions must not:

- Update the UI.
- Write directly to logs.
- Control workflow execution.
- Terminate the application.

---

# Error Handling

Use exceptions only for exceptional situations.

Expected failures should return an ActionResult with a failure status.

Catch exceptions at appropriate boundaries.

Avoid broad exception handlers such as:

```python
except:
```

Prefer:

```python
except FileNotFoundError:
```

or

```python
except Exception as error:
```

when necessary.

---

# Logging

All logging should be performed through:

```
engine/logger.py
```

Modules should not print directly to the console.

Avoid:

```python
print("Launching...")
```

Use the logger instead.

---

# Comments

Write comments only when they explain *why*, not *what*.

Avoid:

```python
# Increment counter
counter += 1
```

Prefer comments that explain reasoning or non-obvious decisions.

---

# Function Size

Functions should generally remain concise.

Guideline:

- Prefer fewer than 30 lines per function.
- Extract helper methods when complexity increases.

Readability takes priority over strict limits.

---

# Method Responsibilities

Methods should perform one logical task.

Avoid methods that:

- Parse files
- Validate data
- Execute actions
- Update UI

all within the same function.

Split responsibilities into separate methods.

---

# Configuration

Configuration should never be hardcoded.

Values should come from:

- YAML workspace files
- constants.py
- environment variables (future versions)

---

# Testing Considerations

Classes should be designed to support unit testing.

Avoid hidden state.

Avoid global variables.

Favor dependency injection where appropriate.

---

# Code Formatting

Maintain consistent formatting throughout the project.

Recommended tools:

- Black
- Ruff
- isort

Formatting should remain consistent regardless of the editor being used.

---

# Git Commit Guidelines

Commits should represent a single logical change.

Examples:

```
Add WorkspaceLoader

Implement YAML validation

Refactor ActionExecutor

Fix SSH timeout handling
```

Avoid combining unrelated changes into one commit.

---

# Documentation

Whenever a significant architectural change is introduced:

1. Update the relevant design document.
2. Update diagrams if necessary.
3. Update this document if coding standards change.

Documentation should evolve alongside the implementation.

---

# General Principles

Before writing code, ask:

- Is this class responsible for only one thing?
- Can this code be understood six months from now?
- Is there a simpler implementation?
- Does this align with the documented architecture?
- Would another developer understand this without explanation?

Code should be written for maintainability first and implementation second.

---

# Summary

The coding standards for Aegis emphasize:

- Readability
- Maintainability
- Consistency
- Modularity
- Explicit design
- Predictable behavior

Following these standards ensures that Aegis remains easy to extend, debug, and maintain throughout its development lifecycle.