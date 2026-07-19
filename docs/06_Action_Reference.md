# Action Reference

## Overview

This document defines every action supported by Aegis Version 1.

Each action represents one executable operation performed by the Action Executor.

All action modules follow the same execution lifecycle:

1. Validate parameters
2. Execute operation
3. Return execution result
4. Report success or failure

Every action must return a standardized result object to the Action Executor.

---

# Standard Action Structure

Every action uses the following structure inside a workspace profile.

```yaml
- id:
  name:
  type:
  required:
  parameters:
```

---

# Standard Result

Every action returns:

```python
{
    "success": True,
    "message": "...",
    "duration": 0.83
}
```

If execution fails:

```python
{
    "success": False,
    "message": "...",
    "duration": 0.42
}
```

---

# launch_app

## Purpose

Launch an application.

---

### Parameters

| Name | Type | Required |
|------|------|----------|
| path | String | Yes |
| arguments | List | No |

---

### Example

```yaml
- id: launch_vscode
  name: Launch Visual Studio Code
  type: launch_app
  required: true
  parameters:
    path: "C:/Program Files/Microsoft VS Code/Code.exe"
```

---

### Validation

- Application exists.
- Executable is accessible.

---

### Failure Conditions

- File not found
- Permission denied
- Process launch failure

---

# open_project

## Purpose

Open a project using a supported application.

---

### Parameters

| Name | Type | Required |
|------|------|----------|
| application | String | Yes |
| path | String | Yes |

---

### Example

```yaml
parameters:
  application: vscode
  path: "E:/wrkspc/Aegis"
```

---

### Validation

- Project directory exists.
- Application supported.

---

# open_folder

## Purpose

Open a folder in the system file explorer.

---

### Parameters

| Name | Type | Required |
|------|------|----------|
| path | String | Yes |

---

# open_file

## Purpose

Open a specific file using the operating system's default application.

---

### Parameters

| Name | Type | Required |
|------|------|----------|
| path | String | Yes |

---

# terminal

## Purpose

Launch Windows Terminal (or configured terminal).

---

### Parameters

| Name | Type | Required |
|------|------|----------|
| path | String | No |
| profile | String | No |

---

### Notes

If a path is supplied, the terminal starts in that directory.

---

# run_command

## Purpose

Execute one or more terminal commands.

---

### Parameters

| Name | Type | Required |
|------|------|----------|
| command | String | Yes |

---

### Notes

Commands execute inside the active terminal session when supported.

---

### Failure Conditions

- Invalid command
- Command timeout
- Non-zero exit code

---

# open_url

## Purpose

Open a URL in the default web browser.

---

### Parameters

| Name | Type | Required |
|------|------|----------|
| url | String | Yes |

---

### Supported URLs

Examples:

- GitHub
- ChatGPT
- AWS Console
- Documentation
- Localhost

---

# virtualbox

## Purpose

Start a VirtualBox virtual machine.

---

### Parameters

| Name | Type | Required |
|------|------|----------|
| machine | String | Yes |

---

### Validation

- VirtualBox installed
- VM exists

---

### Failure Conditions

- VM missing
- VM launch failure

---

# ssh

## Purpose

Verify that an SSH server is reachable.

---

### Parameters

| Name | Type | Required |
|------|------|----------|
| host | String | Yes |
| username | String | Yes |
| port | Integer | No |

---

### Validation

- Valid IP
- Valid port

---

### Success

Connection established.

---

### Failure

Authentication failed.

Host unreachable.

Timeout.

---

# wait

## Purpose

Pause execution.

---

### Parameters

| Name | Type | Required |
|------|------|----------|
| seconds | Integer | Yes |

---

### Notes

Execution resumes automatically after the specified duration.

---

# Action Execution Contract

Every Action Module shall implement the following behavior:

1. Receive validated parameters.
2. Perform the requested operation.
3. Return a standardized result.
4. Raise only recoverable exceptions.
5. Never terminate the application directly.

---

# Error Handling

Actions never display user interface elements directly.

Instead, actions report failures to the Action Executor.

The Action Executor decides whether to:

- Continue execution
- Stop execution
- Display an error
- Log the result

---

# Logging Requirements

Every action shall record:

- Action ID
- Action Name
- Start Time
- End Time
- Duration
- Success Status
- Error Message (if applicable)

---

# Version History

Version 1 supports:

- launch_app
- open_project
- open_folder
- open_file
- terminal
- run_command
- open_url
- virtualbox
- ssh
- wait

Future action types shall be added to this document.