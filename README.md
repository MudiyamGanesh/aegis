# Aegis

**Aegis** is a Windows workspace orchestration platform that initializes, reconciles, and verifies complete developer environments in one click—launching IDEs, terminals, browser URLs, console commands, files, and virtual machines as a single declarative unit.

- **Landing Page:** https://aegis-orchestrator-zeta.vercel.app
- **Windows Installer (`Aegis-Setup.exe`):** https://github.com/MudiyamGanesh/aegis/releases/download/v1.0.0/Aegis-Setup.exe
- **Releases:** https://github.com/MudiyamGanesh/aegis/releases
- **License:** [MIT License](LICENSE)

---

## Why Aegis

Traditional startup scripts launch duplicate windows and abort on the first error. Aegis treats your local machine as **declared state**:

- **No Duplicate Launches (Window Focusing):** Enumerates visible top-level Windows (`EnumWindows`) before launching—if an app, project folder, file, or website is already open, Aegis focuses its existing window instead of opening duplicates.
- **PC Health Monitoring & Safety Gating:** Before starting any new process, reads live physical RAM (`GlobalMemoryStatusEx`) and smoothed CPU load (`GetSystemTimes` over 600 ms with 500 ms high-load confirmation), estimates memory impact, and pauses with **Run anyway / Skip / Stop** if projected free RAM `< 800 MB` or sustained CPU `>= 95%`.
- **Transparent Step-Timeline Overlay:** Transitions to a borderless `380×340` transparent overlay docked at the bottom-right showing live step progress, PC health telemetry, and a post-execution prompt.
- **Windows System Tray & Wake-Up Prompt:** Runs quietly in the Windows System Tray and optionally wakes on PC startup and unlock (`WTS_SESSION_UNLOCK`) with a compact *"Do you have work with me?"* prompt.
- **Strict Context Eligibility & Recency Ordering:** Filters launch contexts per app type (`Application Only`, `Website`, `Folder`, `File`, `File / Folder`) and keeps pinned workspaces at the top followed by most recently used.

---

## Reconciliation Lifecycle

```mermaid
flowchart LR
    A["Declare (YAML / UI)"] --> B["Detect Live OS State"]
    B --> C{"Already Satisfied?"}
    C -- Yes --> D["Skip Execution"]
    C -- No --> E["Execute Provider"]
    D --> F["Verify Readiness"]
    E --> F
    F -- Verified --> G["Resource Ready"]
    F -- Failed --> H{"Has Dependents?"}
    H -- Yes --> I["Skip Direct Dependents"]
    H -- No --> J["Continue Independent Tasks"]
```

---

## System Architecture

```mermaid
flowchart TB
    subgraph App["Aegis Desktop Application (Single-Process Flutter / Windows)"]
        UI["Launcher · Single-Column Editor · Transparent Timeline Overlay · Settings"]
        Tray["System Tray & Startup/Unlock Wake-Up (tray_manager + WTS_SESSION_UNLOCK)"]
        Engine["AegisNativeEngine (YAML Storage · App Discovery · Health Gate · Window Focus)"]
    end

    subgraph Windows["Windows OS APIs (kernel32 · user32 · Wtsapi32)"]
        WinMem["GlobalMemoryStatusEx & GetSystemTimes (RAM / CPU Telemetry)"]
        WinEnum["EnumWindows & SetForegroundWindow (Idempotent Focus)"]
        Launch["Process.start / Browser Active Profile / Shell Apps"]
    end

    UI --> Engine
    Tray --> UI
    Engine --> WinMem & WinEnum & Launch
```

---

## Real-Time Execution Flow

```mermaid
sequenceDiagram
    participant User
    participant UI as Transparent Timeline Overlay
    participant Engine as AegisNativeEngine
    participant Win as Windows OS

    User->>UI: Click Launch Workspace
    loop For each resource step
        Engine->>Win: EnumWindows (check if already open)
        alt Already open
            Engine->>Win: Focus existing window
            Engine-->>UI: Step completed (focused)
        else Needs fresh launch
            Engine->>Win: GlobalMemoryStatusEx + GetSystemTimes (600ms)
            Engine-->>UI: Emit RAM, CPU% & projected impact
            opt Low RAM (<800MB projected) or CPU >=95%
                Engine-->>UI: Pause for user (Run anyway / Skip / Stop)
            end
            Engine->>Win: Launch & verify process/window
            Engine-->>UI: Step completed or failed
        end
    end
    UI-->>User: "Do you still want Aegis to open/edit workspace?"
```

---

## Supported Providers

| Category | Provider | Examples | Verification Method |
| :--- | :--- | :--- | :--- |
| **Generic Applications** | `generic_application` | VS Code (`Code.exe`), Obsidian, Notepad | PID + creation-time tracking & process executable scan |
| **Application + Project** | `intent` | VS Code / IDE opened to a project folder | Process + window title runtime context matching |
| **Packaged Windows Apps** | `packaged_application` | Windows Terminal (`shell:AppsFolder\...`) | Process (`WindowsTerminal.exe`) & window title detection |
| **Browsers & Websites** | `browser` | Chrome, Edge, Firefox, Brave | Window title domain/subpath matching & process check |
| **Commands & VMs** | `command` | PowerShell, `cmd`, `VBoxManage.exe startvm` | Isolated console launch & immediate exit-code check |
| **Local Files & Folders** | `local_file` | `README.md`, project directories | Native OS handler (`os.startfile`) & cmdline/window check |

---

## Installation (Windows)

1. Download **[Aegis-Setup.exe](https://github.com/MudiyamGanesh/aegis/releases/download/v1.0.0/Aegis-Setup.exe)** from the [v1.0.0 Release](https://github.com/MudiyamGanesh/aegis/releases/tag/v1.0.0).
2. Run the installer and launch **Aegis** from the Start Menu or Desktop shortcut.
3. *(Single-process native Windows executable—no separate Python or Flutter installation required.)*

---

## Workspace YAML Format

```yaml
id: 5a79a48d-70b0-4787-b40a-47cc371c2419
name: Full-Stack Workspace
resources:
  - name: VS Code (Aegis)
    resource_type: application_project
    provider_type: intent
    desired_state: running
    config:
      app_path: C:\Users\dev\AppData\Local\Programs\Microsoft VS Code\Code.exe
      project_path: E:\wrkspc\Aegis

  - name: Windows Terminal
    resource_type: application
    provider_type: packaged_application
    desired_state: running
    config:
      executable: shell:AppsFolder\Microsoft.WindowsTerminal_8wekyb3d8bbwe!App

  - name: GitHub Repository
    resource_type: browser
    provider_type: browser
    desired_state: running
    config:
      url: https://github.com/MudiyamGanesh/aegis
      browser: default
```

---

## Developer Setup

### 1. Clone the Repository
```bash
git clone https://github.com/MudiyamGanesh/aegis.git
cd aegis
```

### 2. Run the Flutter Desktop Application
```bash
cd frontend
flutter pub get
flutter run -d windows
```

### 3. Build Release & Static Analysis
```bash
cd frontend
flutter analyze --no-fatal-infos
flutter build windows --release
```

---

## Project Structure

```text
aegis/
├── backend/         # FastAPI orchestration engine, providers, state reconciliation, pytest suite
├── frontend/        # Flutter Windows desktop UI, window service, execution overlay, diagnostics
├── installer/       # Inno Setup script (aegis.iss) for building Aegis-Setup.exe
├── landing-page/    # React + Tailwind CSS product landing page (hosted on Vercel)
├── LICENSE          # MIT License
└── README.md
```

---

## Code Signing Policy

Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

- **Committers & Reviewers:** [MudiyamGanesh](https://github.com/MudiyamGanesh)
- **Approvers:** [MudiyamGanesh](https://github.com/MudiyamGanesh)
- **Privacy Policy:** Aegis runs 100% locally on the user's machine. Workspace configurations are stored locally in `%APPDATA%\Aegis\Workspaces` and no telemetry, credentials, or workspace data are transmitted to external servers.

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
