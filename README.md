# Aegis

**Aegis** is a lightweight Windows workspace orchestration platform that initializes, reconciles, and verifies complete developer workspaces in one click—launching IDEs, terminals, browser URLs, console commands, files, and virtual machines as a single declarative unit.

- **Landing Page:** https://aegis-orchestrator-zeta.vercel.app
- **Windows Installer (`Aegis-Setup.exe`):** https://github.com/MudiyamGanesh/aegis/releases/download/v1.0.0/Aegis-Setup.exe
- **Releases:** https://github.com/MudiyamGanesh/aegis/releases

---

## Why Aegis

Traditional startup scripts launch duplicate windows and abort on the first failure. Aegis treats your local environment as **declared state**:

```text
Declare (YAML / UI) → Detect (Live OS State) → Reconcile (Launch Missing) → Verify (WebSocket Readiness)
```

- **No Duplicate Launches:** Inspects running processes (PID + creation time) and active window titles before starting an application or opening a browser tab.
- **Dependency-Aware Failure Isolation:** If one resource fails, only its direct dependents are skipped—all independent tools continue launching cleanly.
- **Compact Execution Overlay:** When launching a workspace, Aegis transitions to a `380×340` semi-transparent, always-on-top overlay docked at the bottom-right so you can watch applications open behind it.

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

## Architecture

```text
┌──────────────────────────────────────────────────────────┐
│                Aegis Desktop Client (Flutter)            │
│  Launcher · Workspace Builder · Execution Overlay · Logs │
└────────────────────────────┬─────────────────────────────┘
                             │ HTTP REST + WebSocket (/events)
┌────────────────────────────▼─────────────────────────────┐
│             Orchestration Backend (FastAPI)              │
│  Intent Resolver · Planner · Reconciler · Verifier       │
│  Providers (App, Packaged, Browser, Command, File)       │
│  YAML Workspace Persistence & App Discovery              │
└──────────────────────────────────────────────────────────┘
```

- **Desktop Client (`frontend/`):** Flutter Windows application using `window_manager` for Launcher (`450×360`), Management (maximized), and Execution Overlay (`380×340`, translucent) modes.
- **Backend (`backend/`):** Python FastAPI + Uvicorn service exposing `/workspaces`, `/workspaces/{id}/execute`, WebSocket `/workspaces/{id}/events`, `/registry`, `/health`, and `/diagnostics`.
- **Bundled Distribution (`installer/`):** Packaged with PyInstaller (`aegis-backend.exe`) + Inno Setup (`Aegis-Setup.exe`). On startup, the desktop client automatically starts the bundled backend if port `8000` is not already listening.

---

## Installation (Windows)

1. Download **[Aegis-Setup.exe](https://github.com/MudiyamGanesh/aegis/releases/download/v1.0.0/Aegis-Setup.exe)** from the [v1.0.0 Release](https://github.com/MudiyamGanesh/aegis/releases/tag/v1.0.0).
2. Run the installer and launch **Aegis** from the Start Menu or Desktop shortcut.
3. *(No separate Python or Flutter installation is required.)*

---

## Workspace YAML Format

Workspaces are stored as portable YAML files (managed automatically by the UI):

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
└── README.md
```
