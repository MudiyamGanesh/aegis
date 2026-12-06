import pytest
from app.discovery.application import AppRecord, discover_applications, _generate_app_id
from app.execution.intent_resolver import IntentResolver
from app.domain.workspace import Workspace
from app.domain.resource import Resource
from app.domain.state import DesiredState
from app.storage.registry import app_registry
import uuid
import os
from app.domain.application import ApplicationIdentity, ApplicationClassification, ApplicationArchitecture, DiscoveryEvidence

@pytest.fixture(autouse=True)
def mock_storage_env(monkeypatch, tmp_path):
    monkeypatch.setenv("AEGIS_DATA_DIR", str(tmp_path))
    import app.storage.paths
    monkeypatch.setattr(app.storage.paths, "get_aegis_data_dir", lambda: tmp_path)
    # Clear registry memory
    app_registry._apps.clear()
    app_registry._registry_file = tmp_path / "registry.json"
    
@pytest.fixture(autouse=True)
def mock_validate_app_path(monkeypatch):
    import app.storage.registry
    monkeypatch.setattr(app.storage.registry, "validate_application_path", lambda path: True)

def test_canonical_id_generation():
    """Test that application IDs are consistently generated from normalized display names."""
    assert _generate_app_id("Visual Studio Code") == "visual-studio-code"
    assert _generate_app_id("Visual Studio Code (User)") == "visual-studio-code"
    assert _generate_app_id("Microsoft Visual Studio Code") == "visual-studio-code"

def test_intent_resolver_legacy_app_recovery():
    """Test that a legacy workspace with app_id like 'microsoft.visualstudiocode' can be recovered."""
    # We simulate a registry with the canonical ID
    canonical_record = AppRecord(
        identity=ApplicationIdentity(
            id="visual-studio-code",
            display_name="Visual Studio Code",
            app_type="desktop",
            executable_path="C:\\Test\\Code.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        evidence=[DiscoveryEvidence(source="app_paths", type="app_paths", value="C:\\Test\\Code.exe", reliability=1.0)]
    )
    app_registry.register(canonical_record)
    
    # We patch discover_applications to return this canonical record
    import app.discovery.application
    
    def fake_discover():
        return [canonical_record]
    
    app.discovery.application.discover_applications = fake_discover
    
    try:
        # User workspace has legacy ID
        res = Resource(
            id=uuid.uuid4(),
            name="My Editor",
            resource_type="application_project",
            provider_type="intent",
            desired_state=DesiredState.RUNNING,
            config={
                "app_id": "microsoft.visualstudiocode",
                "app_path": "shell:AppsFolder\\Microsoft.VisualStudioCode",
                "project_path": "E:\\Projects\\MyProject"
            }
        )
        
        resolved = IntentResolver.resolve_resource(res)
        
        # It should resolve to generic_application, not fail or run command/explorer
        assert resolved.provider_type == "generic_application"
        assert resolved.config["executable"] == "C:\\Test\\Code.exe"
        assert "E:\\Projects\\MyProject" in resolved.config["args"]
        
    finally:
        # Restore mock
        from app.discovery.application import discover_applications
        app.execution.intent_resolver.discover_applications = discover_applications

def test_app_project_does_not_use_explorer():
    """Test that Application + Project does not fallback to explorer if absolute path is found."""
    # Register the app
    canonical_record = AppRecord(
        identity=ApplicationIdentity(
            id="my-app",
            display_name="My App",
            app_type="desktop",
            executable_path="C:\\App\\MyApp.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        evidence=[DiscoveryEvidence(source="manual", type="manual", value="C:\\App\\MyApp.exe", reliability=1.0)]
    )
    app_registry.register(canonical_record)
    
    res = Resource(
        id=uuid.uuid4(),
        name="Test",
        resource_type="application_project",
        provider_type="intent",
        desired_state=DesiredState.RUNNING,
        config={
            "app_id": "my-app",
            "project_path": "E:\\Projects\\MyProject"
        }
    )
    
    resolved = IntentResolver.resolve_resource(res)
    assert resolved.provider_type == "generic_application"
    assert resolved.config["executable"] == "C:\\App\\MyApp.exe"
    assert "E:\\Projects\\MyProject" in resolved.config["args"]
    assert "explorer.exe" not in resolved.config.get("command", [])

def test_app_only_retains_appsfolder_fallback():
    """Test that Application (without Project) still uses AppsFolder via explorer if it is an AppsFolder app."""
    # Register a purely UWP app
    uwp_record = AppRecord(
        identity=ApplicationIdentity(
            id="calculator",
            display_name="Calculator",
            app_type="packaged",
            executable_path="shell:AppsFolder\\Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        evidence=[DiscoveryEvidence(source="start_menu", type="shortcut", value="shell:AppsFolder\\Microsoft.WindowsCalculator_8wekyb3d8bbwe!App", reliability=1.0)]
    )
    app_registry.register(uwp_record)
    
    res = Resource(
        id=uuid.uuid4(),
        name="Test Calc",
        resource_type="application",
        provider_type="intent",
        desired_state=DesiredState.RUNNING,
        config={
            "app_id": "calculator"
        }
    )
    
    resolved = IntentResolver.resolve_resource(res)
    assert resolved.provider_type == "packaged_application"
    assert resolved.config["executable"] == "shell:AppsFolder\\Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"
    assert resolved.config["display_name"] == "Calculator"
    
def test_app_project_rejects_appsfolder_without_absolute():
    """Test that Application + Project throws ValueError if absolute path cannot be found."""
    # Register a purely UWP app
    uwp_record = AppRecord(
        identity=ApplicationIdentity(
            id="camera",
            display_name="Camera",
            app_type="packaged",
            executable_path="shell:AppsFolder\\Microsoft.WindowsCamera_8wekyb3d8bbwe!App"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        evidence=[DiscoveryEvidence(source="start_menu", type="shortcut", value="shell:AppsFolder\\Microsoft.WindowsCamera_8wekyb3d8bbwe!App", reliability=1.0)]
    )
    app_registry.register(uwp_record)
    
    res = Resource(
        id=uuid.uuid4(),
        name="Test Camera",
        resource_type="application_project",
        provider_type="intent",
        desired_state=DesiredState.RUNNING,
        config={
            "app_id": "camera",
            "project_path": "C:\\Photos"
        }
    )
    
    import pytest
    with pytest.raises(ValueError, match="configured as a Windows Store app"):
        IntentResolver.resolve_resource(res)

def test_another_app_cannot_satisfy_resource():
    """Verify that if 'Visual Studio Code' is selected, Android Studio is not launched."""
    vs_code = AppRecord(
        identity=ApplicationIdentity(
            id="visual-studio-code",
            display_name="Visual Studio Code",
            app_type="desktop",
            executable_path="C:\\VSCode\\Code.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        evidence=[DiscoveryEvidence(source="app_paths", type="app_paths", value="C:\\VSCode\\Code.exe", reliability=1.0)]
    )
    android_studio = AppRecord(
        identity=ApplicationIdentity(
            id="android-studio",
            display_name="Android Studio",
            app_type="desktop",
            executable_path="C:\\AndroidStudio\\studio64.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        evidence=[DiscoveryEvidence(source="app_paths", type="app_paths", value="C:\\AndroidStudio\\studio64.exe", reliability=1.0)]
    )
    app_registry.register(vs_code)
    app_registry.register(android_studio)
    
    res = Resource(
        id=uuid.uuid4(),
        name="Editor",
        resource_type="application_project",
        provider_type="intent",
        desired_state=DesiredState.RUNNING,
        config={
            "app_id": "visual-studio-code",
            "project_path": "E:\\wrkspc"
        }
    )
    
    resolved = IntentResolver.resolve_resource(res)
    assert resolved.config["executable"] != "C:\\AndroidStudio\\studio64.exe"
    assert resolved.config["executable"] == "C:\\VSCode\\Code.exe"


def test_windows_path_with_backslash_w_in_template():
    """Verify that Windows paths with backslashes (\\w, \\t, \\1) do not crash re.sub."""
    from app.discovery.capabilities import CapabilityProfile

    app_record = AppRecord(
        identity=ApplicationIdentity(
            id="test-editor",
            display_name="Test Editor",
            app_type="desktop",
            executable_path="C:\\Editor\\editor.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        capabilities=CapabilityProfile(
            file_template='"C:\\Editor\\editor.exe" "%1"',
            folder_template='"C:\\Editor\\editor.exe" "%V"'
        )
    )
    app_registry.register(app_record)

    # Tricky path with \w (e.g. \wrkspc) and \t (e.g. \tools)
    tricky_path = "E:\\wrkspc\\tools\\project"
    res = Resource(
        id=uuid.uuid4(),
        name="Tricky Editor",
        resource_type="application_context",
        provider_type="intent",
        desired_state=DesiredState.RUNNING,
        config={
            "app_id": "test-editor",
            "project_path": tricky_path
        }
    )

    resolved = IntentResolver.resolve_resource(res)
    assert resolved.provider_type == "generic_application"
    assert resolved.config["executable"] == "C:\\Editor\\editor.exe"
    expected_path = os.path.normpath(tricky_path)
    assert expected_path in resolved.config["args"]
    assert resolved.config["command_line"] == f'"C:\\Editor\\editor.exe" "{expected_path}"'


def test_unquoted_template_placeholder():
    """Verify that unquoted %1 template is correctly quoted without double-quoting."""
    from app.discovery.capabilities import CapabilityProfile

    app_record = AppRecord(
        identity=ApplicationIdentity(
            id="notepad",
            display_name="Notepad",
            app_type="desktop",
            executable_path="C:\\Windows\\notepad.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        capabilities=CapabilityProfile(
            file_template='notepad.exe %1'
        )
    )
    app_registry.register(app_record)

    path = "C:\\Users\\test file.txt"
    res = Resource(
        id=uuid.uuid4(),
        name="Notepad Resource",
        resource_type="application_context",
        provider_type="intent",
        desired_state=DesiredState.RUNNING,
        config={
            "app_id": "notepad",
            "project_path": path
        }
    )

    resolved = IntentResolver.resolve_resource(res)
    expected_path = os.path.normpath(path)
    assert resolved.config["command_line"] == f'notepad.exe "{expected_path}"'


def test_custom_user_args_preserved():
    """Verify that user-configured arguments are preserved and not overwritten by context path."""
    app_record = AppRecord(
        identity=ApplicationIdentity(
            id="custom-app",
            display_name="Custom App",
            app_type="desktop",
            executable_path="C:\\App\\app.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )
    app_registry.register(app_record)

    res = Resource(
        id=uuid.uuid4(),
        name="Custom App Res",
        resource_type="application_context",
        provider_type="intent",
        desired_state=DesiredState.RUNNING,
        config={
            "app_id": "custom-app",
            "project_path": "C:\\Docs\\notes.txt",
            "args": ["--verbose", "--port=9000"]
        }
    )

    resolved = IntentResolver.resolve_resource(res)
    expected_path = os.path.normpath("C:\\Docs\\notes.txt")
    assert resolved.config["args"] == ["--verbose", "--port=9000", expected_path]


def test_browser_profile_intents_resolution():
    """Verify browser_profile_website and browser_profile_group resolve with preserved properties."""
    from app.domain.context import ContextType

    res_site = Resource(
        id=uuid.uuid4(),
        name="My Docs Site",
        resource_type="browser_profile_website",
        provider_type="intent",
        desired_state=DesiredState.RUNNING,
        config={
            "url": "https://example.com/docs",
            "browser": "chrome",
            "profile": "Work"
        }
    )

    resolved_site = IntentResolver.resolve_resource(res_site)
    assert resolved_site.provider_type == "browser"
    assert resolved_site.config["url"] == "https://example.com/docs"
    assert resolved_site.config["browser"] == "chrome"
    assert resolved_site.config["profile"] == "Work"
    assert resolved_site.context.context_type == ContextType.BROWSER_PROFILE_WEBSITE

    res_group = Resource(
        id=uuid.uuid4(),
        name="Research Group",
        resource_type="browser_profile_group",
        provider_type="intent",
        desired_state=DesiredState.RUNNING,
        config={
            "group": "Research",
            "browser": "edge",
            "profile": "Default"
        }
    )

    resolved_group = IntentResolver.resolve_resource(res_group)
    assert resolved_group.provider_type == "browser"
    assert resolved_group.config["group"] == "Research"
    assert resolved_group.config["browser"] == "edge"
    assert resolved_group.config["profile"] == "Default"
    assert resolved_group.context.context_type == ContextType.BROWSER_PROFILE_GROUP


def test_standalone_folder_intent_resolution():
    """Verify folder standalone intent normalizes slashes and sets local_file provider."""
    res = Resource(
        id=uuid.uuid4(),
        name="Folder Target",
        resource_type="folder",
        provider_type="intent",
        desired_state=DesiredState.READY,
        config={
            "path": ' "C:/workspace/my_project/" '
        }
    )

    resolved = IntentResolver.resolve_resource(res)
    assert resolved.provider_type == "local_file"
    assert resolved.config["path"] == os.path.normpath("C:/workspace/my_project")
    assert resolved.desired_state == DesiredState.READY

