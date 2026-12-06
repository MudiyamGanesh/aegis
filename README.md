# Aegis

A lightweight workspace orchestration platform that initializes, reconciles, and verifies complete developer workspaces (applications, commands, files, folders, and browser targets) instead of launching individual tools manually.

---

## Architecture

* **Desktop Client (`frontend/`):** Flutter Windows desktop application featuring a workspace launcher, resource & workspace builder, live WebSocket execution progress view, and settings/diagnostics screen.
* **Orchestration Backend (`backend/`):** Python FastAPI + Uvicorn service handling YAML workspace persistence, dependency resolution, state detection & reconciliation, provider execution, verification retries, and real-time WebSocket event streaming.

---

## Quick Start (Development)

### 1. Start the Backend
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```
The API runs at `http://127.0.0.1:8000` (health check at `GET /health`, diagnostics at `GET /diagnostics`).

### 2. Run the Flutter Desktop Client
```bash
cd frontend
flutter pub get
flutter run -d windows
```

---

## Running Tests

### Backend (`pytest`)
```bash
cd backend
python -m pytest -v
```

### Frontend (`flutter analyze` / `flutter test`)
```bash
cd frontend
flutter analyze
flutter test
```

---

## Documentation

Full architecture, domain model, state reconciliation, and roadmap specifications are available under [`docs/`](docs/).
