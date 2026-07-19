# Workspace Profile Specification

## 1. Overview

A workspace profile defines the complete sequence of actions required to prepare a working environment.

Workspace profiles are stored as YAML files inside the `workspaces/` directory.

Each profile represents one workspace and is interpreted by the Workspace Engine during execution.

Workspace profiles are configuration only. They contain no executable Python code.

---

# 2. File Naming

Workspace profiles shall use the following naming convention:

```

<workspace_name>.yaml

```

Examples:

```

devops.yaml
networking.yaml
dsa.yaml
ieee_paper.yaml

```

File names should use lowercase letters and underscores.

---

# 3. Workspace Structure

Every workspace profile follows the same structure.

```yaml
name: DevOps

description: Development environment for DevOps projects.

version: 1.0

actions:
  ...
```

---

# 4. Workspace Properties

## name

Human-readable workspace name.

Type:

```
String
```

Required:

```
Yes
```

Example:

```yaml
name: DevOps
```

---

## description

Short explanation of the workspace.

Type:

```
String
```

Required:

```
No
```

---

## version

Workspace profile format version.

Type:

```
String
```

Example:

```yaml
version: "1.0"
```

Required:

```
Yes
```

---

## actions

Ordered collection of actions.

Type:

```
List
```

Required:

```
Yes
```

---

# 5. Action Structure

Every action follows the same format.

```yaml
- type:
  required:
  parameters:
```

---

## type

Defines which Action Module should execute this action.

Examples:

```yaml
type: launch_app
```

```yaml
type: open_project
```

```yaml
type: open_url
```

```yaml
type: wait
```

---

## required

Specifies whether execution should stop if this action fails.

Type:

```
Boolean
```

Example:

```yaml
required: true
```

---

## parameters

Action-specific configuration.

Example:

```yaml
parameters:
```

The contents depend on the action type.

---

# 6. Supported Action Types

Version 1 supports the following actions.

| Action | Description |
|---------|-------------|
| launch_app | Launch an application |
| open_project | Open a project |
| open_folder | Open a folder |
| open_file | Open a file |
| terminal | Open terminal |
| run_command | Execute command |
| open_url | Open browser URL |
| virtualbox | Start VirtualBox VM |
| ssh | Verify SSH connection |
| wait | Wait for a duration or condition |

---

# 7. Action Examples

## Launch Application

```yaml
- type: launch_app
  required: true
  parameters:
    path: "C:/Program Files/..."
```

---

## Open Project

```yaml
- type: open_project
  required: true
  parameters:
    application: vscode
    path: "E:/wrkspc/Aegis"
```

---

## Open Folder

```yaml
- type: open_folder
  required: false
  parameters:
    path: "E:/Documents"
```

---

## Open URL

```yaml
- type: open_url
  required: false
  parameters:
    url: "https://github.com"
```

---

## Wait

```yaml
- type: wait
  required: true
  parameters:
    seconds: 15
```

---

## SSH Verification

```yaml
- type: ssh
  required: true
  parameters:
    host: 192.168.1.50
    username: ubuntu
```

---

# 8. Execution Rules

Actions execute sequentially.

The order defined inside the profile is preserved.

No automatic reordering occurs.

---

# 9. Validation Rules

Before execution, Aegis validates:

- Required fields exist.
- Action types are supported.
- Parameter names are valid.
- Required parameter values are present.
- Workspace version is supported.

Validation failures prevent execution.

---

# 10. Error Handling

If a required action fails:

- Stop execution.
- Display error.
- Write log.

If an optional action fails:

- Record failure.
- Continue execution.

---

# 11. Comments

Workspace profiles may contain YAML comments.

Example:

```yaml
# Launch VS Code

- type: launch_app
```

Comments are ignored during execution.

---

# 12. Example Workspace

```yaml
name: DevOps

description: Daily DevOps development workspace.

version: "1.0"

actions:

  - type: launch_app
    required: true
    parameters:
      path: "C:/Program Files/Microsoft VS Code/Code.exe"

  - type: open_project
    required: true
    parameters:
      application: vscode
      path: "E:/wrkspc/Aegis"

  - type: terminal
    required: true
    parameters:
      path: "E:/wrkspc/Aegis"

  - type: run_command
    required: true
    parameters:
      command: ".\\venv\\Scripts\\activate"

  - type: virtualbox
    required: true
    parameters:
      machine: "Ubuntu"

  - type: wait
    required: true
    parameters:
      seconds: 20

  - type: ssh
    required: true
    parameters:
      host: "192.168.1.50"
      username: "ganesh"

  - type: open_url
    required: false
    parameters:
      url: "https://github.com/MudiyamGanesh"
```

---

# 13. Compatibility

Future versions of Aegis should maintain backward compatibility with Version 1 workspace profiles whenever possible.

Breaking changes should require an increment in the workspace profile version.