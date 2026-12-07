# Aegis

**Aegis** is a Windows workspace orchestration platform that initializes, reconciles, and verifies complete developer environments in one click—launching IDEs, terminals, browser URLs, console commands, files, and virtual machines as a single declarative unit.

- **Landing Page:** https://aegis-orchestrator-zeta.vercel.app
- **Windows Installer (`Aegis-Setup.exe`):** https://github.com/MudiyamGanesh/aegis/releases/download/v1.0.0/Aegis-Setup.exe
- **Releases:** https://github.com/MudiyamGanesh/aegis/releases
- **License:** [MIT License](LICENSE)

---

## Why Aegis

Traditional startup scripts launch duplicate windows and abort on the first error. Aegis treats your local machine as **declared state**:

- **No Duplicate Launches:** Inspects live OS processes (PID + creation time) and visible window titles before starting an application or opening a browser tab.
- **Dependency-Aware Failure Isolation:** If one resource fails, only its direct dependents are skipped—all independent tools continue launching cleanly.
- **Compact Execution Overlay:** When launching a workspace, Aegis transitions to a `380×340` semi-transparent, always-on-top overlay docked at the bottom-right so you can watch applications open behind it.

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
    subgraph Client["Aegis Desktop Client (Flutter / Windows)"]
        UI["Launcher · Builder · Execution Overlay · Diagnostics"]
        WSClient["WebSocket + REST Client"]
    end

    subgraph Backend["Orchestration Engine (Python / FastAPI)"]
        API["REST & WebSocket API (/workspaces, /registry, /health, /diagnostics)"]
        Resolver["Intent Resolver & Dependency Planner"]
        Orch["Execution Orchestrator (Detect → Reconcile → Verify)"]
        Storage["YAML Workspace Persistence"]
    end

    subgraph Providers["Host Providers (Windows OS)"]
        App["Generic & Packaged Apps"]
        Browser["Browsers (Chrome, Edge, Firefox, Brave)"]
        Cmd["Console Commands & VirtualBox VMs"]
        Files["Local Files & Folders"]
    end

    UI --> WSClient
    WSClient <--> API
    API --> Resolver --> Orch
    API <--> Storage
    Orch --> App & Browser & Cmd & Files
```

---

## Real-Time Execution Flow

```mermaid
sequenceDiagram
    participant User
    participant Flutter as Aegis UI (380x340 Overlay)
    participant API as FastAPI Backend
    participant Orch as Orchestrator & Providers

    User->>Flutter: Click Launch Workspace
    Flutter->>Flutter: Switch to translucent Execution Overlay
    Flutter->>API: Connect WebSocket /workspaces/{id}/events
    Flutter->>API: POST /workspaces/{id}/execute
    API->>Orch: Resolve intents & build execution plan
    loop For each resource step
        Orch-->>Flutter: RESOURCE_DETECTING / EXECUTING / VERIFYING
        Orch->>Orch: Launch & verify state
        Orch-->>Flutter: RESOURCE_READY or RESOURCE_FAILED
    end
    Orch-->>Flutter: WORKSPACE_READY / WORKSPACE_FAILED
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

### 2. Run the Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```
The API listens on `http://127.0.0.1:8000` (`GET /health`, `GET /diagnostics`).

### 3. Run the Flutter Desktop Client
```bash
cd frontend
flutter pub get
flutter run -d windows
```

### 4. Run Tests
```bash
# Backend unit & integration tests
cd backend
python -m pytest -v

# Self-contained category verification suite
python run_category_tests.py

# Frontend static analysis
cd ../frontend
flutter analyze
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
