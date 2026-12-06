import React, { useState, useEffect } from 'react';
import {
  Download,
  Terminal,
  Globe,
  FolderOpen,
  AppWindow,
  Layers,
  CheckCircle2,
  Loader2,
  AlertCircle,
  Play,
  RotateCcw,
  Copy,
  Check,
  ArrowUpRight,
  Cpu,
  ShieldCheck,
  GitBranch,
  Box,
} from 'lucide-react';

const DOWNLOAD_EXE_URL =
  'https://github.com/MudiyamGanesh/aegis/releases/download/v1.0.0/Aegis-Setup.exe';
const DOWNLOAD_ZIP_URL =
  'https://github.com/MudiyamGanesh/aegis/releases/download/v1.0.0/Aegis-Portable-v1.0.0-win64.zip';
const GITHUB_REPO_URL = 'https://github.com/MudiyamGanesh/aegis';
const GITHUB_RELEASE_URL = 'https://github.com/MudiyamGanesh/aegis/releases/tag/v1.0.0';

const INITIAL_SIM_RESOURCES = [
  {
    id: 'vscode',
    name: 'VS Code (Aegis Project)',
    category: 'application_project',
    detail: 'Code.exe — E:\\wrkspc\\Aegis',
    status: 'ready',
    message: 'Execution succeeded and verified.',
  },
  {
    id: 'terminal',
    name: 'Windows Terminal',
    category: 'packaged_application',
    detail: 'WindowsTerminal.exe',
    status: 'ready',
    message: 'Execution succeeded and verified.',
  },
  {
    id: 'browser',
    name: 'GitHub Repository (Chrome)',
    category: 'browser',
    detail: 'https://github.com/MudiyamGanesh/aegis',
    status: 'ready',
    message: 'Tab verified in Google Chrome.',
  },
  {
    id: 'vm',
    name: 'Ubuntu 26.0.4 VM (VBoxManage)',
    category: 'command',
    detail: 'VBoxManage.exe startvm "Ubuntu 26.0.4"',
    status: 'ready',
    message: 'Command launched (exit 0).',
  },
];

const PROVIDERS = [
  {
    icon: AppWindow,
    title: 'Generic Applications',
    process: 'Code.exe, Obsidian.exe, notepad.exe',
    description:
      'Launches native executables with PID and creation-time tracking to prevent duplicate launches and detect already-running instances.',
  },
  {
    icon: Layers,
    title: 'Packaged Windows Apps',
    process: 'WindowsTerminal.exe, UWP / Store',
    description:
      'Handles shell:AppsFolder targets and verifies active process and window state even when shell launchers spawn child processes.',
  },
  {
    icon: Globe,
    title: 'Browsers and Websites',
    process: 'chrome.exe, msedge.exe, firefox.exe',
    description:
      'Opens specific URLs in your chosen or default browser with domain and subpath collision checks before launching.',
  },
  {
    icon: Terminal,
    title: 'Console Commands & VMs',
    process: 'powershell.exe, cmd.exe, VBoxManage.exe',
    description:
      'Runs background scripts, dev servers, or VirtualBox VMs in isolated consoles and checks immediate exit codes.',
  },
  {
    icon: FolderOpen,
    title: 'Local Files and Folders',
    process: 'explorer.exe, system handlers',
    description:
      'Opens documentation, project directories, or workspace files via native OS handlers without redundant re-opening.',
  },
  {
    icon: ShieldCheck,
    title: 'Failure Isolation',
    process: 'Dependency-aware orchestrator',
    description:
      'When a resource fails, only its direct dependents are skipped. All independent tools continue launching cleanly.',
  },
];

const LIFECYCLE_STEPS = [
  {
    step: '01',
    title: 'Declare',
    summary: 'Define workspaces in the visual builder or portable YAML with dependencies and retry policies.',
  },
  {
    step: '02',
    title: 'Detect',
    summary: 'Inspect live OS processes, window titles, and runtime context before taking any action.',
  },
  {
    step: '03',
    title: 'Reconcile',
    summary: 'Execute only what is missing or stopped. Already-satisfied tools are preserved without duplicates.',
  },
  {
    step: '04',
    title: 'Verify',
    summary: 'Poll post-launch readiness via WebSocket events until every resource reaches Ready or Failed.',
  },
];

const CODE_TABS = {
  yaml: {
    label: 'Workspace YAML',
    filename: 'workspace.yaml',
    code: `id: 5a79a48d-70b0-4787-b40a-47cc371c2419
name: Full-Stack Workspace
resources:
  - name: VS Code (Aegis)
    resource_type: application_project
    provider_type: intent
    desired_state: running
    config:
      app_path: C:\\Users\\dev\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe
      project_path: E:\\wrkspc\\Aegis
  - name: Windows Terminal
    resource_type: application
    provider_type: packaged_application
    desired_state: running
    config:
      executable: shell:AppsFolder\\Microsoft.WindowsTerminal_8wekyb3d8bbwe!App
  - name: Local Docs
    resource_type: browser
    provider_type: browser
    desired_state: running
    config:
      url: https://github.com/MudiyamGanesh/aegis
      browser: default`,
  },
  quickstart: {
    label: 'Developer Setup',
    filename: 'terminal',
    code: `# 1. Clone the repository
git clone https://github.com/MudiyamGanesh/aegis.git
cd aegis

# 2. Start the Python FastAPI orchestration backend
cd backend
python -m venv venv
venv\\Scripts\\activate
pip install -r requirements.txt
python main.py

# 3. Launch the Flutter Windows desktop client
cd ../frontend
flutter pub get
flutter run -d windows`,
  },
  tests: {
    label: 'Verification Suite',
    filename: 'pytest',
    code: `# Run all backend unit and integration tests
cd backend
python -m pytest -v

# Run the self-contained category checklist
python run_category_tests.py
# [PASS] Generic Application (notepad.exe)
# [PASS] Packaged Application (WindowsTerminal.exe)
# [PASS] Browser / Website (chrome.exe / msedge.exe)
# [PASS] Command Execution (cmd.exe / echo)
# [PASS] Local File / Folder (explorer.exe / handler)
# [PASS] Failure Isolation & Sequence Continuation`,
  },
};

export default function App() {
  const [simResources, setSimResources] = useState(INITIAL_SIM_RESOURCES);
  const [isSimulating, setIsSimulating] = useState(false);
  const [simStatus, setSimStatus] = useState('Workspace READY');
  const [activeTab, setActiveTab] = useState('yaml');
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!isSimulating) return;
    let cancelled = false;

    const runSimulation = async () => {
      setSimStatus('Workspace starting...');
      setSimResources(
        INITIAL_SIM_RESOURCES.map((r) => ({
          ...r,
          status: 'pending',
          message: 'Waiting...',
        })),
      );

      const wait = (ms) => new Promise((res) => setTimeout(res, ms));

      for (let i = 0; i < INITIAL_SIM_RESOURCES.length; i++) {
        if (cancelled) return;
        const current = INITIAL_SIM_RESOURCES[i];

        setSimResources((prev) =>
          prev.map((item, idx) =>
            idx === i ? { ...item, status: 'running', message: 'Detecting state...' } : item,
          ),
        );
        await wait(380);
        if (cancelled) return;

        setSimResources((prev) =>
          prev.map((item, idx) =>
            idx === i ? { ...item, status: 'running', message: 'Launching and verifying...' } : item,
          ),
        );
        await wait(520);
        if (cancelled) return;

        setSimResources((prev) =>
          prev.map((item, idx) =>
            idx === i ? { ...item, status: 'ready', message: current.message } : item,
          ),
        );
      }

      if (!cancelled) {
        setSimStatus('Workspace READY');
        setIsSimulating(false);
      }
    };

    runSimulation();
    return () => {
      cancelled = true;
    };
  }, [isSimulating]);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(CODE_TABS[activeTab].code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard API may be blocked in insecure contexts
    }
  };

  return (
    <div className="min-h-screen bg-[#0B1220] text-[#F3F6FA]">
      {/* Top Navigation */}
      <header className="sticky top-0 z-40 border-b border-white/[0.08] bg-[#0B1220]/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
          <a href="#" className="flex items-center gap-3 text-[#F3F6FA]">
            <img src="/favicon.svg" alt="Aegis mark" className="h-7 w-7" />
            <span className="text-base font-semibold tracking-tight">Aegis</span>
            <span className="rounded-[4px] border border-white/[0.1] bg-white/[0.04] px-2 py-0.5 font-mono text-xs text-white/70 tabular-nums">
              v1.0.0
            </span>
          </a>

          <nav className="hidden items-center gap-8 text-sm text-white/70 md:flex">
            <a href="#lifecycle" className="transition-colors hover:text-white">
              Architecture
            </a>
            <a href="#providers" className="transition-colors hover:text-white">
              Providers
            </a>
            <a href="#developers" className="transition-colors hover:text-white">
              Developers
            </a>
            <a href="#download" className="transition-colors hover:text-white">
              Download
            </a>
          </nav>

          <div className="flex items-center gap-3">
            <a
              href={GITHUB_REPO_URL}
              target="_blank"
              rel="noreferrer"
              className="hidden items-center gap-1.5 rounded-[6px] border border-white/[0.1] px-3 py-1.5 text-sm text-white/80 transition-colors hover:border-white/20 hover:text-white sm:inline-flex"
            >
              <GitBranch className="h-4 w-4" />
              GitHub
            </a>
            <a
              href={DOWNLOAD_EXE_URL}
              className="inline-flex items-center gap-2 rounded-[6px] bg-[#4F7CFE] px-3.5 py-1.5 text-sm font-medium text-white transition-colors hover:bg-[#3E6BF0]"
            >
              <Download className="h-4 w-4" />
              Download
            </a>
          </div>
        </div>
      </header>

      <main>
        {/* Hero Section */}
        <section className="border-b border-white/[0.08] py-20 lg:py-28">
          <div className="mx-auto grid max-w-6xl items-center gap-12 px-6 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <div className="mb-6 inline-flex items-center gap-2 rounded-[4px] border border-[#4F7CFE]/30 bg-[#4F7CFE]/10 px-2.5 py-1 text-xs font-medium text-[#8FB0FF]">
                <Cpu className="h-3.5 w-3.5" />
                Windows 10 / 11 x64 — Bundled Desktop Runtime
              </div>

              <h1 className="text-4xl font-semibold tracking-tight text-white sm:text-5xl lg:leading-[1.12]">
                One click. Your entire workspace, reconciled.
              </h1>

              <p className="mt-5 max-w-xl text-base leading-relaxed text-white/70 sm:text-lg">
                Aegis replaces repetitive startup checklists with declarative workspaces. Define your
                IDEs, terminals, browser URLs, commands, and virtual machines once — Aegis detects
                what is already open, launches only what is missing, and verifies readiness in real
                time.
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-4">
                <a
                  href={DOWNLOAD_EXE_URL}
                  className="inline-flex items-center gap-2.5 rounded-[6px] bg-[#4F7CFE] px-5 py-3 text-sm font-medium text-white transition-colors hover:bg-[#3E6BF0]"
                >
                  <Download className="h-4 w-4" />
                  Download Aegis-Setup.exe
                </a>
                <a
                  href={GITHUB_REPO_URL}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-[6px] border border-white/[0.12] bg-white/[0.03] px-5 py-3 text-sm font-medium text-white/90 transition-colors hover:border-white/25 hover:bg-white/[0.06]"
                >
                  View source on GitHub
                  <ArrowUpRight className="h-4 w-4 text-white/60" />
                </a>
              </div>

              <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-2 font-mono text-xs text-white/50 tabular-nums">
                <span>Installer: 52.6 MB</span>
                <span>Portable ZIP: 54.3 MB</span>
                <span>No Python setup required</span>
              </div>
            </div>

            {/* Interactive Execution Overlay Preview */}
            <div className="lg:col-span-6">
              <div className="rounded-[12px] border border-white/[0.12] bg-[#111A2E]/90 p-5 shadow-2xl backdrop-blur-md">
                <div className="mb-4 flex items-center justify-between border-b border-white/[0.08] pb-3">
                  <div className="flex items-center gap-2.5">
                    <img src="/favicon.svg" alt="" className="h-4 w-4" />
                    <span className="text-sm font-medium text-white">Aegis</span>
                    <span className="text-xs text-white/45">Execution overlay</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => !isSimulating && setIsSimulating(true)}
                      disabled={isSimulating}
                      className="inline-flex items-center gap-1.5 rounded-[6px] border border-[#4F7CFE]/40 bg-[#4F7CFE]/15 px-2.5 py-1 text-xs font-medium text-[#8FB0FF] transition-colors hover:bg-[#4F7CFE]/25 disabled:opacity-50"
                    >
                      {isSimulating ? (
                        <RotateCcw className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Play className="h-3.5 w-3.5" />
                      )}
                      {isSimulating ? 'Running' : 'Simulate launch'}
                    </button>
                  </div>
                </div>

                <div className="mb-4 flex items-center justify-between">
                  <div>
                    <div className="text-base font-semibold text-white">
                      Full-Stack Workspace
                    </div>
                    <div
                      className={`text-xs font-medium ${
                        simStatus === 'Workspace READY' ? 'text-[#8FB0FF]' : 'text-white/65'
                      }`}
                    >
                      {simStatus}
                    </div>
                  </div>
                  <span className="rounded-[4px] border border-white/[0.08] bg-white/[0.03] px-2 py-1 font-mono text-[11px] text-white/60 tabular-nums">
                    380 × 340 overlay
                  </span>
                </div>

                <div className="divide-y divide-white/[0.06] rounded-[10px] border border-white/[0.08] bg-[#0B1220]/70">
                  {simResources.map((res) => (
                    <div key={res.id} className="flex items-start gap-3 px-4 py-3">
                      <div className="mt-0.5">
                        {res.status === 'ready' && (
                          <CheckCircle2 className="h-4 w-4 text-[#4F7CFE]" />
                        )}
                        {res.status === 'running' && (
                          <Loader2 className="h-4 w-4 animate-spin text-[#8FB0FF]" />
                        )}
                        {res.status === 'pending' && (
                          <AlertCircle className="h-4 w-4 text-white/30" />
                        )}
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center justify-between gap-2">
                          <span className="truncate text-sm font-medium text-white">
                            {res.name}
                          </span>
                          <span className="shrink-0 rounded-[4px] bg-white/[0.05] px-1.5 py-0.5 font-mono text-[10px] text-white/55">
                            {res.category}
                          </span>
                        </div>
                        <div className="mt-0.5 truncate font-mono text-xs text-white/45">
                          {res.detail}
                        </div>
                        <div className="mt-1 text-xs text-white/65">{res.message}</div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Lifecycle Architecture */}
        <section id="lifecycle" className="border-b border-white/[0.08] py-20">
          <div className="mx-auto max-w-6xl px-6">
            <div className="max-w-2xl">
              <h2 className="text-2xl font-semibold tracking-tight text-white sm:text-3xl">
                Deterministic reconciliation, not blind scripts
              </h2>
              <p className="mt-3 text-base text-white/65">
                Traditional startup scripts launch duplicate windows and abort on the first error.
                Aegis treats your local machine as declared state.
              </p>
            </div>

            <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {LIFECYCLE_STEPS.map((item) => (
                <div
                  key={item.step}
                  className="rounded-[10px] border border-white/[0.08] bg-white/[0.02] p-6"
                >
                  <div className="font-mono text-xs font-medium text-[#4F7CFE] tabular-nums">
                    {item.step}
                  </div>
                  <h3 className="mt-3 text-lg font-semibold text-white">{item.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-white/65">{item.summary}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Providers & Capabilities */}
        <section id="providers" className="border-b border-white/[0.08] py-20">
          <div className="mx-auto max-w-6xl px-6">
            <div className="max-w-2xl">
              <h2 className="text-2xl font-semibold tracking-tight text-white sm:text-3xl">
                Built for real developer environments
              </h2>
              <p className="mt-3 text-base text-white/65">
                Every resource type uses a dedicated provider for validation, runtime detection, and
                post-launch verification.
              </p>
            </div>

            <div className="mt-12 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {PROVIDERS.map((provider) => {
                const Icon = provider.icon;
                return (
                  <div
                    key={provider.title}
                    className="flex flex-col rounded-[10px] border border-white/[0.08] bg-white/[0.02] p-6 transition-colors hover:border-white/[0.16]"
                  >
                    <div className="flex items-center gap-3">
                      <div className="flex h-9 w-9 items-center justify-center rounded-[6px] border border-[#4F7CFE]/30 bg-[#4F7CFE]/10 text-[#4F7CFE]">
                        <Icon className="h-4 w-4" />
                      </div>
                      <h3 className="text-base font-semibold text-white">{provider.title}</h3>
                    </div>
                    <div className="mt-3 font-mono text-xs text-[#8FB0FF]">{provider.process}</div>
                    <p className="mt-2 text-sm leading-relaxed text-white/65">
                      {provider.description}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* Developer Documentation & Quickstart */}
        <section id="developers" className="border-b border-white/[0.08] py-20">
          <div className="mx-auto max-w-6xl px-6">
            <div className="grid gap-10 lg:grid-cols-12">
              <div className="lg:col-span-5">
                <h2 className="text-2xl font-semibold tracking-tight text-white sm:text-3xl">
                  For developers and contributors
                </h2>
                <p className="mt-3 text-base leading-relaxed text-white/65">
                  Aegis separates its Flutter desktop client from its Python FastAPI orchestration
                  engine. Run both locally from source, extend providers, or inspect workspace YAML
                  profiles directly.
                </p>

                <div className="mt-6 space-y-3 text-sm text-white/75">
                  <div className="flex items-center gap-3">
                    <Box className="h-4 w-4 text-[#4F7CFE]" />
                    <span>FastAPI + Uvicorn + WebSocket event streaming</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <AppWindow className="h-4 w-4 text-[#4F7CFE]" />
                    <span>Flutter Windows desktop client with translucent overlay</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <ShieldCheck className="h-4 w-4 text-[#4F7CFE]" />
                    <span>285+ backend tests and self-contained category suite</span>
                  </div>
                </div>
              </div>

              <div className="lg:col-span-7">
                <div className="overflow-hidden rounded-[10px] border border-white/[0.1] bg-[#070C16]">
                  <div className="flex items-center justify-between border-b border-white/[0.08] px-4 py-2.5">
                    <div className="flex items-center gap-2">
                      {Object.entries(CODE_TABS).map(([key, tab]) => (
                        <button
                          key={key}
                          type="button"
                          onClick={() => setActiveTab(key)}
                          className={`rounded-[6px] px-3 py-1 text-xs font-medium transition-colors ${
                            activeTab === key
                              ? 'bg-[#4F7CFE]/20 text-[#8FB0FF]'
                              : 'text-white/60 hover:text-white'
                          }`}
                        >
                          {tab.label}
                        </button>
                      ))}
                    </div>
                    <button
                      type="button"
                      onClick={handleCopy}
                      className="inline-flex items-center gap-1.5 rounded-[6px] px-2.5 py-1 text-xs text-white/65 transition-colors hover:bg-white/[0.06] hover:text-white"
                    >
                      {copied ? (
                        <>
                          <Check className="h-3.5 w-3.5 text-[#4F7CFE]" />
                          Copied
                        </>
                      ) : (
                        <>
                          <Copy className="h-3.5 w-3.5" />
                          Copy
                        </>
                      )}
                    </button>
                  </div>
                  <pre className="overflow-x-auto p-5 font-mono text-xs leading-relaxed text-white/80">
                    <code>{CODE_TABS[activeTab].code}</code>
                  </pre>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Download Section */}
        <section id="download" className="py-20">
          <div className="mx-auto max-w-6xl px-6">
            <div className="rounded-[12px] border border-white/[0.1] bg-white/[0.02] p-8 sm:p-10">
              <div className="grid items-center gap-8 lg:grid-cols-12">
                <div className="lg:col-span-7">
                  <div className="font-mono text-xs text-[#4F7CFE] tabular-nums">
                    Release v1.0.0 — Windows x64
                  </div>
                  <h2 className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
                    Download Aegis for Windows
                  </h2>
                  <p className="mt-3 text-base text-white/65">
                    Includes the desktop UI and bundled Python orchestration backend
                    (aegis-backend.exe). Install on any Windows 10 or 11 machine with zero external
                    dependencies.
                  </p>
                </div>

                <div className="flex flex-col gap-3 lg:col-span-5">
                  <a
                    href={DOWNLOAD_EXE_URL}
                    className="flex items-center justify-between rounded-[6px] bg-[#4F7CFE] px-5 py-3.5 text-sm font-medium text-white transition-colors hover:bg-[#3E6BF0]"
                  >
                    <span className="flex items-center gap-2.5">
                      <Download className="h-4 w-4" />
                      Aegis-Setup.exe (Installer)
                    </span>
                    <span className="font-mono text-xs text-white/80 tabular-nums">52.6 MB</span>
                  </a>

                  <a
                    href={DOWNLOAD_ZIP_URL}
                    className="flex items-center justify-between rounded-[6px] border border-white/[0.12] bg-white/[0.03] px-5 py-3.5 text-sm font-medium text-white/90 transition-colors hover:border-white/25 hover:bg-white/[0.06]"
                  >
                    <span className="flex items-center gap-2.5">
                      <FolderOpen className="h-4 w-4 text-white/70" />
                      Aegis-Portable-v1.0.0-win64.zip
                    </span>
                    <span className="font-mono text-xs text-white/60 tabular-nums">54.3 MB</span>
                  </a>

                  <a
                    href={GITHUB_RELEASE_URL}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center justify-center gap-1.5 pt-1 text-xs text-white/55 transition-colors hover:text-white"
                  >
                    View release notes on GitHub
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-white/[0.08] py-8">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-6 text-xs text-white/50 sm:flex-row">
          <div className="flex items-center gap-2">
            <img src="/favicon.svg" alt="" className="h-4 w-4" />
            <span>Aegis Workspace Orchestrator</span>
          </div>
          <div className="flex items-center gap-6">
            <a href={GITHUB_REPO_URL} target="_blank" rel="noreferrer" className="hover:text-white">
              GitHub
            </a>
            <a href={GITHUB_RELEASE_URL} target="_blank" rel="noreferrer" className="hover:text-white">
              Releases
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
