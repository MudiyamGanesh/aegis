import pytest
import os
import sys
from unittest.mock import MagicMock, patch
from uuid import uuid4
from fastapi.testclient import TestClient

from app.domain.context import (
    Context,
    ContextType,
    ContextIdentity,
    canonicalize_windows_path,
    canonicalize_url,
    canonicalize_documents,
    resolve_context_identity
)
from app.domain.runtime_state import ContextRuntimeStatus, ContextRuntimeState
from app.domain.resource import Resource
from app.domain.state import DesiredState, CurrentState
from app.domain.application import (
    ApplicationProfile,
    ApplicationIdentity,
    ApplicationClassification,
    ApplicationArchitecture
)
from app.state.runtime_identity import RuntimeIdentityDetector
from app.execution.intent_resolver import IntentResolver
from app.providers.generic_application import GenericApplicationProvider
from app.api.app import create_app


# ---------------------------------------------------------------------------
# 1. Context Domain Vocabulary & Types (OTHER Removed)
# ---------------------------------------------------------------------------
def test_1_context_vocabulary_and_types_exist():
    """All supported conceptual Context types exist; OTHER is removed."""
    assert ContextType.FILE_FOLDER.value == "file_folder"
    assert ContextType.VAULT.value == "vault"
    assert ContextType.VIRTUAL_MACHINE.value == "virtual_machine"
    assert ContextType.WEBSITE.value == "website"
    assert ContextType.BROWSER_WEBSITE.value == "browser_website"
    assert ContextType.BROWSER_PROFILE_WEBSITE.value == "browser_profile_website"
    assert ContextType.BROWSER_PROFILE_GROUP.value == "browser_profile_group"
    assert ContextType.DOCUMENTS.value == "documents"

    # OTHER must NOT exist in the ContextType enum
    assert "OTHER" not in ContextType.__members__

    # Aliases
    assert ContextType.FILE.value == "file"
    assert ContextType.FOLDER.value == "folder"
    assert ContextType.URL.value == "url"

    # Flexible case and hyphen normalization
    assert ContextType("FILE_FOLDER") == ContextType.FILE_FOLDER
    assert ContextType("file-folder") == ContextType.FILE_FOLDER
    assert ContextType("virtual-machine") == ContextType.VIRTUAL_MACHINE
    assert ContextType("Browser_Profile_Website") == ContextType.BROWSER_PROFILE_WEBSITE


# ---------------------------------------------------------------------------
# 2. Windows Path Canonicalization
# ---------------------------------------------------------------------------
def test_2_windows_path_canonicalization():
    """
    Windows path canonicalization normalizes slashes, handles case-insensitivity,
    strips quotes, and removes trailing slashes consistently.
    """
    p1 = canonicalize_windows_path("C:/Projects/Aegis")
    p2 = canonicalize_windows_path(r"c:\projects\aegis")
    p3 = canonicalize_windows_path(r'"C:\PROJECTS\AEGIS\"')
    p4 = canonicalize_windows_path("c:/projects/aegis/")

    assert p1 == p2 == p3 == p4
    assert p1 == r"c:\projects\aegis"

    # Relative dot references resolved
    p_rel = canonicalize_windows_path(r"C:\Projects\SubDir\..\Aegis")
    assert p_rel == r"c:\projects\aegis"

    # Drive root preserves trailing slash
    assert canonicalize_windows_path("C:\\") == "c:\\"
    assert canonicalize_windows_path("c:/") == "c:\\"


# ---------------------------------------------------------------------------
# 3. Distinguishing Files vs Folders
# ---------------------------------------------------------------------------
def test_3_distinguishing_files_vs_folders():
    """
    A Context contains either one File or one Folder.
    A file and a folder with the same base path must NOT collapse into the same identity.
    """
    ctx_folder = Context(
        context_type=ContextType.FOLDER,
        path=r"C:\Workspace\Target",
        is_folder=True
    )
    ctx_file = Context(
        context_type=ContextType.FILE,
        path=r"C:\Workspace\Target",
        is_folder=False
    )

    ident_folder = ctx_folder.identity
    ident_file = ctx_file.identity

    assert ident_folder.canonical_id == r"folder:c:\workspace\target"
    assert ident_file.canonical_id == r"file:c:\workspace\target"
    assert ident_folder != ident_file
    assert ident_folder.canonical_id != ident_file.canonical_id


# ---------------------------------------------------------------------------
# 4. Equivalent Representations Resolve to the Same Identity
# ---------------------------------------------------------------------------
def test_4_equivalent_representations_resolve_to_same_identity():
    """
    Different syntaxes referring to the same target entity resolve to the exact same identity.
    """
    # Folder variations
    ctx_a = Context.from_path(r"D:\Code\Aegis", is_folder=True)
    ctx_b = Context.from_path("d:/code/aegis/", is_folder=True)
    ctx_c = Context(context_type=ContextType.FOLDER, path=r'"D:\CODE\AEGIS\"', is_folder=True)

    assert ctx_a.canonical_id == ctx_b.canonical_id == ctx_c.canonical_id
    assert ctx_a.canonical_id == r"folder:d:\code\aegis"

    # URL variations
    url_a = Context.from_website("https://github.com/mudiyamganesh/aegis")
    url_b = Context.from_website("HTTPS://GITHUB.COM/mudiyamganesh/aegis/")
    url_c = Context.from_website("https://github.com:443/mudiyamganesh/aegis")

    assert url_a.canonical_id == url_b.canonical_id == url_c.canonical_id
    assert url_a.canonical_id == "website:https://github.com/mudiyamganesh/aegis"


# ---------------------------------------------------------------------------
# 5. Different Targets Never Collapse into One Identity
# ---------------------------------------------------------------------------
def test_5_different_targets_never_collapse():
    """
    Distinct targets across all context types must maintain distinct identities.
    """
    ctx_folder = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    ctx_vault = Context.from_vault("Aegis", path=r"C:\Projects\Aegis")
    ctx_vm = Context.from_vm("Aegis")
    ctx_web = Context.from_website("https://aegis.local")
    ctx_browser = Context.from_website("https://aegis.local", browser="chrome")

    ids = {
        ctx_folder.canonical_id,
        ctx_vault.canonical_id,
        ctx_vm.canonical_id,
        ctx_web.canonical_id,
        ctx_browser.canonical_id
    }
    assert len(ids) == 5, "All 5 different context types must produce distinct canonical IDs"


# ---------------------------------------------------------------------------
# 6. Vault Identity Collision Protection
# ---------------------------------------------------------------------------
def test_6_vault_identity_same_name_different_path():
    """
    Different vaults with the same vault name but different filesystem paths
    must NEVER share the same canonical identity.
    Prefers canonical filesystem path when available.
    """
    vault_personal = Context.from_vault(vault_name="Notes", path=r"C:\Users\home\Personal\Notes")
    vault_work = Context.from_vault(vault_name="Notes", path=r"D:\Work\Projects\Notes")

    assert vault_personal.canonical_id != vault_work.canonical_id
    assert vault_personal.canonical_id == r"vault:c:\users\home\personal\notes"
    assert vault_work.canonical_id == r"vault:d:\work\projects\notes"


def test_7_vault_identity_equivalent_representations():
    """
    Equivalent path representations of the same vault resolve to identical identity.
    """
    v1 = Context.from_vault("MyVault", path=r"C:\Notes\Obsidian")
    v2 = Context.from_vault("MyVault", path="c:/notes/obsidian/")
    v3 = Context.from_vault("DifferentName", path=r'"C:\NOTES\OBSIDIAN"')

    # Since all 3 have the same canonical path, path-based identity is preferred
    assert v1.canonical_id == v2.canonical_id == v3.canonical_id
    assert v1.canonical_id == r"vault:c:\notes\obsidian"


def test_8_vault_identity_name_only_fallback():
    """
    When no filesystem path is available, vault name is used as the identity.
    """
    v_name = Context.from_vault("CloudVault")
    assert v_name.canonical_id == "vault:cloudvault"


# ---------------------------------------------------------------------------
# 9. URL and Document Canonicalization
# ---------------------------------------------------------------------------
def test_9_url_canonicalization():
    assert canonicalize_url("HTTP://Example.COM:80/path") == "http://example.com/path"
    assert canonicalize_url("HTTPS://Example.COM:443/") == "https://example.com"
    assert canonicalize_url("example.com") == "https://example.com"


def test_10_documents_context_canonicalization():
    docs_1 = [r"C:\Docs\b.pdf", r"C:\Docs\a.docx", r"C:\Docs\B.pdf"]
    docs_2 = ["c:/docs/a.docx", "c:/docs/b.pdf"]

    ctx1 = Context.from_documents(docs_1)
    ctx2 = Context.from_documents(docs_2)

    assert ctx1.canonical_id == ctx2.canonical_id
    assert ctx1.canonical_id == r"documents:c:\docs\a.docx;c:\docs\b.pdf"


# ---------------------------------------------------------------------------
# 11. Browser Runtime Semantics: BROWSER + WEBSITE
# ---------------------------------------------------------------------------
def test_11_browser_website_runtime_semantics():
    """
    Browser + Website matches on URL evidence in cmdline or window title.
    Returns DIFFERENT_CONTEXT on different URL and CONTEXT_UNKNOWN on generic title.
    """
    app = ApplicationProfile(
        identity=ApplicationIdentity(id="chrome", display_name="Google Chrome", executable_path=r"C:\Apps\chrome.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )
    ctx = Context.from_website("https://github.com/mudiyamganesh/aegis", browser="chrome")

    # 1. Match via cmdline
    det_match = RuntimeIdentityDetector(
        process_provider=lambda: [{"pid": 10, "name": "chrome.exe", "exe": r"C:\Apps\chrome.exe", "cmdline": ["chrome.exe", "https://github.com/mudiyamganesh/aegis"]}],
        window_provider=lambda: []
    )
    assert det_match.evaluate_runtime_state(app, ctx).status == ContextRuntimeStatus.CONTEXT_MATCH

    # 2. Match via window title
    det_title = RuntimeIdentityDetector(
        process_provider=lambda: [{"pid": 11, "name": "chrome.exe", "exe": r"C:\Apps\chrome.exe", "cmdline": ["chrome.exe"]}],
        window_provider=lambda: [(1, "mudiyamganesh/aegis: Aegis Orchestration - GitHub - Google Chrome", 11)]
    )
    assert det_title.evaluate_runtime_state(app, ctx).status == ContextRuntimeStatus.CONTEXT_MATCH

    # 3. Generic window title -> CONTEXT_UNKNOWN
    det_unk = RuntimeIdentityDetector(
        process_provider=lambda: [{"pid": 12, "name": "chrome.exe", "exe": r"C:\Apps\chrome.exe", "cmdline": ["chrome.exe"]}],
        window_provider=lambda: [(2, "New Tab - Google Chrome", 12)]
    )
    assert det_unk.evaluate_runtime_state(app, ctx).status == ContextRuntimeStatus.CONTEXT_UNKNOWN


# ---------------------------------------------------------------------------
# 12. Browser Runtime Semantics: BROWSER + PROFILE + WEBSITE
# ---------------------------------------------------------------------------
def test_12_browser_profile_website_semantics():
    """
    Browser + Profile + Website:
    - Do not claim a profile match from URL/title evidence alone when profile cannot be reliably observed.
    - Profile mismatch produces DIFFERENT_CONTEXT.
    - Profile match + URL match produces CONTEXT_MATCH.
    - Unobservable profile produces CONTEXT_UNKNOWN even if URL appears in title.
    """
    app = ApplicationProfile(
        identity=ApplicationIdentity(id="chrome", display_name="Google Chrome", executable_path=r"C:\Apps\chrome.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )
    ctx = Context.from_website("https://github.com", browser="chrome", profile="WorkProfile")

    # Case A: Profile Mismatch (cmdline has a different profile)
    det_mismatch = RuntimeIdentityDetector(
        process_provider=lambda: [{
            "pid": 20,
            "name": "chrome.exe",
            "exe": r"C:\Apps\chrome.exe",
            "cmdline": ["chrome.exe", "--profile-directory=PersonalProfile", "https://github.com"]
        }],
        window_provider=lambda: [(1, "GitHub - Google Chrome", 20)]
    )
    state_mismatch = det_mismatch.evaluate_runtime_state(app, ctx)
    assert state_mismatch.status == ContextRuntimeStatus.DIFFERENT_CONTEXT
    assert "PersonalProfile" in str(state_mismatch.observed_identity)

    # Case B: Profile Unobservable (URL in title, but no profile indication anywhere)
    # Must NOT claim a match! Return CONTEXT_UNKNOWN.
    det_unobservable = RuntimeIdentityDetector(
        process_provider=lambda: [{
            "pid": 21,
            "name": "chrome.exe",
            "exe": r"C:\Apps\chrome.exe",
            "cmdline": ["chrome.exe"]
        }],
        window_provider=lambda: [(2, "GitHub - Google Chrome", 21)]
    )
    state_unobservable = det_unobservable.evaluate_runtime_state(app, ctx)
    assert state_unobservable.status == ContextRuntimeStatus.CONTEXT_UNKNOWN
    assert state_unobservable.status != ContextRuntimeStatus.CONTEXT_MATCH

    # Case C: Profile Match + URL Match
    det_match = RuntimeIdentityDetector(
        process_provider=lambda: [{
            "pid": 22,
            "name": "chrome.exe",
            "exe": r"C:\Apps\chrome.exe",
            "cmdline": ["chrome.exe", "--profile-directory=WorkProfile", "https://github.com"]
        }],
        window_provider=lambda: [(3, "GitHub - Google Chrome", 22)]
    )
    state_match = det_match.evaluate_runtime_state(app, ctx)
    assert state_match.status == ContextRuntimeStatus.CONTEXT_MATCH


# ---------------------------------------------------------------------------
# 13. Browser Runtime Semantics: BROWSER + PROFILE + GROUP
# ---------------------------------------------------------------------------
def test_13_browser_profile_group_semantics():
    """
    Browser + Profile + Group:
    - Do not claim a group match unless runtime evidence can actually establish the configured group.
    - Return CONTEXT_UNKNOWN when group cannot be established reliably.
    - Group mismatch produces DIFFERENT_CONTEXT.
    - Group match produces CONTEXT_MATCH.
    """
    app = ApplicationProfile(
        identity=ApplicationIdentity(id="chrome", display_name="Google Chrome", executable_path=r"C:\Apps\chrome.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )
    ctx = Context.from_browser_group(browser="chrome", profile="Default", group="ProjectTabs")

    # Case A: Group Unobservable (browser open, but no group evidence)
    det_unk = RuntimeIdentityDetector(
        process_provider=lambda: [{"pid": 30, "name": "chrome.exe", "exe": r"C:\Apps\chrome.exe", "cmdline": ["chrome.exe"]}],
        window_provider=lambda: [(1, "Google Chrome", 30)]
    )
    assert det_unk.evaluate_runtime_state(app, ctx).status == ContextRuntimeStatus.CONTEXT_UNKNOWN

    # Case B: Group Match via window title
    det_match = RuntimeIdentityDetector(
        process_provider=lambda: [{"pid": 31, "name": "chrome.exe", "exe": r"C:\Apps\chrome.exe", "cmdline": ["chrome.exe"]}],
        window_provider=lambda: [(2, "ProjectTabs - Google Chrome", 31)]
    )
    assert det_match.evaluate_runtime_state(app, ctx).status == ContextRuntimeStatus.CONTEXT_MATCH

    # Case C: Group Mismatch (different group in title)
    det_mismatch = RuntimeIdentityDetector(
        process_provider=lambda: [{"pid": 32, "name": "chrome.exe", "exe": r"C:\Apps\chrome.exe", "cmdline": ["chrome.exe"]}],
        window_provider=lambda: [(3, "OtherTabs - Google Chrome", 32)]
    )
    assert det_mismatch.evaluate_runtime_state(app, ctx).status == ContextRuntimeStatus.DIFFERENT_CONTEXT


# ---------------------------------------------------------------------------
# 14. Tracked Process Detection Hardening (GenericApplicationProvider)
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_14_tracked_process_matching_context(tmp_path, monkeypatch):
    """
    Tracked process + matching Context -> detect() returns RUNNING.
    """
    provider = GenericApplicationProvider()

    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res = Resource(
        id=uuid4(),
        name="Editor",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx
    )

    # Mock tracked process alive with matching context cmdline
    mock_proc = MagicMock()
    mock_proc.is_running.return_value = True
    mock_proc.status.return_value = "running"
    mock_proc.pid = 1234
    mock_proc.name.return_value = "Code.exe"
    mock_proc.exe.return_value = r"C:\Apps\Code.exe"
    mock_proc.cmdline.return_value = [r"C:\Apps\Code.exe", r"C:\Projects\Aegis"]

    monkeypatch.setattr(provider, "_get_running_process", lambda r: mock_proc)

    state = await provider.detect(res)
    assert state == CurrentState.RUNNING.value


@pytest.mark.asyncio
async def test_15_tracked_process_different_context(tmp_path, monkeypatch):
    """
    Tracked process alive, BUT different Context active -> detect() must NOT return RUNNING.
    """
    provider = GenericApplicationProvider()

    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res = Resource(
        id=uuid4(),
        name="Editor",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx
    )

    # Mock tracked process alive, but with a different folder argument
    mock_proc = MagicMock()
    mock_proc.is_running.return_value = True
    mock_proc.status.return_value = "running"
    mock_proc.pid = 5678
    mock_proc.name.return_value = "Code.exe"
    mock_proc.exe.return_value = r"C:\Apps\Code.exe"
    mock_proc.cmdline.return_value = [r"C:\Apps\Code.exe", r"C:\Projects\OtherProject"]

    monkeypatch.setattr(provider, "_get_running_process", lambda r: mock_proc)

    state = await provider.detect(res)
    # Must NOT return RUNNING!
    assert state != CurrentState.RUNNING.value
    assert state == CurrentState.STOPPED.value


@pytest.mark.asyncio
async def test_16_tracked_process_context_unknown(tmp_path, monkeypatch):
    """
    Tracked process alive, but Context is UNKNOWN (e.g. splash/empty title, no args).
    detect() returns READY (dispatched but unverified), NEVER RUNNING.
    """
    provider = GenericApplicationProvider()

    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    res = Resource(
        id=uuid4(),
        name="Editor",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Apps\Code.exe"},
        context=ctx
    )

    # Tracked process alive, but cmdline has no context args and no windows
    mock_proc = MagicMock()
    mock_proc.is_running.return_value = True
    mock_proc.status.return_value = "running"
    mock_proc.pid = 9999
    mock_proc.name.return_value = "Code.exe"
    mock_proc.exe.return_value = r"C:\Apps\Code.exe"
    mock_proc.cmdline.return_value = [r"C:\Apps\Code.exe"]

    monkeypatch.setattr(provider, "_get_running_process", lambda r: mock_proc)

    state = await provider.detect(res)
    # UNKNOWN must NOT be converted to RUNNING
    assert state != CurrentState.RUNNING.value
    assert state == CurrentState.READY.value


@pytest.mark.asyncio
async def test_17_tracked_process_application_only_running(tmp_path, monkeypatch):
    """
    Application-only resource (no Context configured):
    A valid running tracked process establishes RUNNING.
    """
    provider = GenericApplicationProvider()

    res = Resource(
        id=uuid4(),
        name="Calculator",
        resource_type="application",
        provider_type="generic_application",
        desired_state=DesiredState.RUNNING,
        config={"executable": r"C:\Windows\System32\calc.exe"},
        context=None
    )

    mock_proc = MagicMock()
    mock_proc.is_running.return_value = True
    mock_proc.status.return_value = "running"
    mock_proc.pid = 4444
    mock_proc.name.return_value = "calc.exe"
    mock_proc.exe.return_value = r"C:\Windows\System32\calc.exe"
    mock_proc.cmdline.return_value = [r"C:\Windows\System32\calc.exe"]

    monkeypatch.setattr(provider, "_get_running_process", lambda r: mock_proc)

    state = await provider.detect(res)
    assert state == CurrentState.RUNNING.value


# ---------------------------------------------------------------------------
# 18. General Runtime Identity States
# ---------------------------------------------------------------------------
def test_18_runtime_state_app_not_running():
    detector = RuntimeIdentityDetector(
        process_provider=lambda: [],
        window_provider=lambda: []
    )
    app = ApplicationProfile(
        identity=ApplicationIdentity(id="code", display_name="Code", executable_path=r"C:\Apps\Code.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.FOLDER_WORKSPACE
    )
    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    state = detector.evaluate_runtime_state(app, ctx)
    assert state.status == ContextRuntimeStatus.APP_NOT_RUNNING
    assert state.app_running is False


def test_19_runtime_state_context_match_cmdline():
    detector = RuntimeIdentityDetector(
        process_provider=lambda: [{
            "pid": 1234, "name": "Code.exe", "exe": r"C:\Apps\Code.exe",
            "cmdline": [r"C:\Apps\Code.exe", r"C:\Projects\Aegis"]
        }],
        window_provider=lambda: []
    )
    app = ApplicationProfile(
        identity=ApplicationIdentity(id="code", display_name="Code", executable_path=r"C:\Apps\Code.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.FOLDER_WORKSPACE
    )
    ctx = Context.from_path(r"c:/projects/aegis", is_folder=True)
    state = detector.evaluate_runtime_state(app, ctx)
    assert state.status == ContextRuntimeStatus.CONTEXT_MATCH
    assert state.app_running is True


def test_20_runtime_state_context_match_window_title():
    detector = RuntimeIdentityDetector(
        process_provider=lambda: [{
            "pid": 5678, "name": "Code.exe", "exe": r"C:\Apps\Code.exe", "cmdline": [r"C:\Apps\Code.exe"]
        }],
        window_provider=lambda: [(1001, "Aegis - Visual Studio Code", 5678)]
    )
    app = ApplicationProfile(
        identity=ApplicationIdentity(id="code", display_name="Code", executable_path=r"C:\Apps\Code.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.FOLDER_WORKSPACE
    )
    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    state = detector.evaluate_runtime_state(app, ctx)
    assert state.status == ContextRuntimeStatus.CONTEXT_MATCH
    assert state.observed_title == "Aegis - Visual Studio Code"


def test_21_runtime_state_different_context():
    detector = RuntimeIdentityDetector(
        process_provider=lambda: [{
            "pid": 7890, "name": "Code.exe", "exe": r"C:\Apps\Code.exe", "cmdline": [r"C:\Apps\Code.exe"]
        }],
        window_provider=lambda: [(2002, "OtherWorkspace - Visual Studio Code", 7890)]
    )
    app = ApplicationProfile(
        identity=ApplicationIdentity(id="code", display_name="Code", executable_path=r"C:\Apps\Code.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.FOLDER_WORKSPACE
    )
    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    state = detector.evaluate_runtime_state(app, ctx)
    assert state.status == ContextRuntimeStatus.DIFFERENT_CONTEXT
    assert state.observed_identity == "OtherWorkspace"


def test_22_runtime_state_context_unknown():
    detector = RuntimeIdentityDetector(
        process_provider=lambda: [{
            "pid": 9999, "name": "Code.exe", "exe": r"C:\Apps\Code.exe", "cmdline": [r"C:\Apps\Code.exe"]
        }],
        window_provider=lambda: [(3003, "Visual Studio Code", 9999)]
    )
    app = ApplicationProfile(
        identity=ApplicationIdentity(id="code", display_name="Code", executable_path=r"C:\Apps\Code.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.FOLDER_WORKSPACE
    )
    ctx = Context.from_path(r"C:\Projects\Aegis", is_folder=True)
    state = detector.evaluate_runtime_state(app, ctx)
    assert state.status == ContextRuntimeStatus.CONTEXT_UNKNOWN
    assert state.app_running is True


# ---------------------------------------------------------------------------
# 23. Resource Domain Model Synchronization & IntentResolver
# ---------------------------------------------------------------------------
def test_23_resource_model_and_intent_resolver():
    ctx = Context.from_path(r"C:\Workspace\App", is_folder=True)
    res = Resource(
        id=uuid4(),
        name="My Resource",
        resource_type="application_context",
        provider_type="intent",
        desired_state=DesiredState.RUNNING,
        config={"app_path": r"C:\Apps\Code.exe"},
        context=ctx
    )
    assert res.context is not None
    assert res.context.canonical_id == r"folder:c:\workspace\app"

    resolved = IntentResolver.resolve_resource(res)
    assert resolved.provider_type == "generic_application"
    assert resolved.config["executable"] == r"C:\Apps\Code.exe"
    assert r"C:\Workspace\App" in resolved.config["args"]


# ---------------------------------------------------------------------------
# 24. FastAPI Context Routes
# ---------------------------------------------------------------------------
def test_24_context_api_routes():
    client = TestClient(create_app())

    payload = {
        "context_type": "file_folder",
        "path": r"C:/Projects/Aegis/",
        "is_folder": True
    }
    resp = client.post("/context/identity", json=payload)
    assert resp.status_code == 200
    assert resp.json()["canonical_id"] == r"folder:c:\projects\aegis"

    state_payload = {
        "executable_path": r"C:\Fake\App.exe",
        "display_name": "Fake App",
        "context": payload
    }
    resp_state = client.post("/context/runtime-state", json=state_payload)
    assert resp_state.status_code == 200
    assert resp_state.json()["status"] == "APP_NOT_RUNNING"
