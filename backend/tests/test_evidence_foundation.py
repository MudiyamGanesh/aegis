import pytest
from unittest.mock import patch, MagicMock
from contextlib import contextmanager
import winreg
from app.domain.application import (
    ApplicationProfile,
    ApplicationIdentity,
    ApplicationClassification,
    ApplicationArchitecture,
    FileAssociationEvidence,
    FolderHandlerEvidence
)
from app.discovery.capabilities import (
    evaluate_capabilities,
    CapabilityResult,
    _check_registry_file_capability,
    _check_registry_folder_capability,
    extract_executable_from_command,
    _matches_application_executable
)
import app.discovery.capabilities as capabilities_module
from app.intelligence.domain import TargetType, Capability, SupportStatus
from app.intelligence.inference import InferenceEngine
from app.discovery.application import discover_applications, merge_application_profiles

@pytest.fixture(autouse=True)
def clear_evidence_cache():
    capabilities_module._registry_file_evidence_cache = None
    yield
    capabilities_module._registry_file_evidence_cache = None

def build_mock_winreg(registry_dict):
    """
    Builds mock winreg functions mimicking registry_dict structure.
    registry_dict maps path -> dict with 'subkeys', 'values', and default value ""
    """
    class MockKey:
        def __init__(self, path):
            self.path = path.strip('\\')
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass

    def mock_open_key(hive, subkey, *args, **kwargs):
        if hasattr(hive, 'path') and hive.path:
            norm = f"{hive.path}\\{subkey}".strip('\\')
        else:
            norm = subkey.strip('\\')
        if norm == "" or norm in registry_dict:
            return MockKey(norm)
        raise OSError(f"Key not found: {norm}")

    def mock_query_info_key(key):
        item = registry_dict.get(key.path, {})
        if isinstance(item, dict):
            subkeys = item.get("subkeys", [])
            values = item.get("values", [])
            return (len(subkeys), len(values), 0)
        return (0, 0, 0)

    def mock_enum_key(key, index):
        item = registry_dict.get(key.path, {})
        if isinstance(item, dict):
            subkeys = item.get("subkeys", [])
            if index < len(subkeys):
                return subkeys[index]
        raise OSError("No more keys")

    def mock_enum_value(key, index):
        item = registry_dict.get(key.path, {})
        if isinstance(item, dict):
            values = item.get("values", [])
            if index < len(values):
                val_tuple = values[index]
                return (val_tuple[0], val_tuple[1], 1)
        raise OSError("No more values")

    def mock_query_value_ex(key, value_name):
        item = registry_dict.get(key.path, {})
        if isinstance(item, dict):
            if value_name in item:
                return (item[value_name], 1)
            if value_name == "" and "" in item:
                return (item[""], 1)
        raise OSError(f"Value '{value_name}' not found in {key.path}")

    return mock_open_key, mock_query_info_key, mock_enum_key, mock_enum_value, mock_query_value_ex

@contextmanager
def patch_registry(registry_dict):
    open_key, query_info, enum_k, enum_v, query_v = build_mock_winreg(registry_dict)
    with patch('app.discovery.capabilities.winreg.OpenKey', side_effect=open_key), \
         patch('app.discovery.capabilities.winreg.QueryInfoKey', side_effect=query_info), \
         patch('app.discovery.capabilities.winreg.EnumKey', side_effect=enum_k), \
         patch('app.discovery.capabilities.winreg.EnumValue', side_effect=enum_v), \
         patch('app.discovery.capabilities.winreg.QueryValueEx', side_effect=query_v), \
         patch('winreg.OpenKey', side_effect=open_key), \
         patch('winreg.QueryInfoKey', side_effect=query_info), \
         patch('winreg.EnumKey', side_effect=enum_k), \
         patch('winreg.EnumValue', side_effect=enum_v), \
         patch('winreg.QueryValueEx', side_effect=query_v), \
         patch('platform.system', return_value='Windows'):
        yield


# TEST 1 — FILE EXTENSION PRESERVATION
def test_1_file_extension_preservation():
    """
    Given .sln -> ProgID -> open command -> Visual Studio executable,
    the structured evidence retains extension, ProgID, command, application identity,
    and source, without collapsing only to open_file = SUPPORTED.
    """
    mock_data = {
        "": {"subkeys": [".sln"], "values": []},
        ".sln": {"": "VisualStudio.sln.mock", "subkeys": [], "values": []},
        "VisualStudio.sln.mock": {"subkeys": ["shell"], "values": []},
        "VisualStudio.sln.mock\\shell": {"subkeys": ["open"], "values": []},
        "VisualStudio.sln.mock\\shell\\open": {"subkeys": ["command"], "values": []},
        "VisualStudio.sln.mock\\shell\\open\\command": {
            "": '"C:\\Program Files\\Microsoft Visual Studio\\2022\\Community\\Common7\\IDE\\devenv.exe" "%1"',
            "subkeys": [],
            "values": []
        }
    }

    with patch_registry(mock_data):
        profile = evaluate_capabilities(
            executable_path="C:\\Program Files\\Microsoft Visual Studio\\2022\\Community\\Common7\\IDE\\devenv.exe",
            classification="USER_APPLICATION",
            display_name="Visual Studio Community 2022",
            app_id="visual-studio-community-2022"
        )

        assert profile.open_file == CapabilityResult.SUPPORTED
        assert len(profile.file_associations) == 1

        assoc = profile.file_associations[0]
        assert assoc.application_id == "visual-studio-community-2022"
        assert assoc.extension == ".sln"
        assert assoc.prog_id == "VisualStudio.sln.mock"
        assert "devenv.exe" in assoc.command
        assert assoc.command == '"C:\\Program Files\\Microsoft Visual Studio\\2022\\Community\\Common7\\IDE\\devenv.exe" "%1"'
        assert assoc.executable == "C:\\Program Files\\Microsoft Visual Studio\\2022\\Community\\Common7\\IDE\\devenv.exe"
        assert assoc.source == "HKCR\\VisualStudio.sln.mock\\shell\\open\\command"
        assert assoc.verb == "open"
        assert assoc.reliability == 1.0


# TEST 2 — MULTIPLE EXTENSIONS
def test_2_multiple_extensions():
    """
    Given .sln, .slnx, .slnf, each association remains separately identifiable.
    """
    mock_data = {
        "": {"subkeys": [".sln", ".slnx", ".slnf"], "values": []},
        ".sln": {"": "VisualStudio.sln.mock", "subkeys": [], "values": []},
        ".slnx": {"": "VisualStudio.slnx.mock", "subkeys": [], "values": []},
        ".slnf": {"": "VisualStudio.slnf.mock", "subkeys": [], "values": []},
        "VisualStudio.sln.mock\\shell\\open\\command": {
            "": '"C:\\VS\\devenv.exe" "%1"', "subkeys": [], "values": []
        },
        "VisualStudio.slnx.mock\\shell\\open\\command": {
            "": '"C:\\VS\\devenv.exe" "%1"', "subkeys": [], "values": []
        },
        "VisualStudio.slnf.mock\\shell\\open\\command": {
            "": '"C:\\VS\\devenv.exe" "%1"', "subkeys": [], "values": []
        }
    }

    with patch_registry(mock_data):
        profile = evaluate_capabilities(
            executable_path="C:\\VS\\devenv.exe",
            classification="USER_APPLICATION",
            display_name="Visual Studio",
            app_id="visual-studio"
        )

        assert len(profile.file_associations) == 3
        exts = {fa.extension for fa in profile.file_associations}
        assert exts == {".sln", ".slnx", ".slnf"}

        progids = {fa.prog_id for fa in profile.file_associations}
        assert progids == {"VisualStudio.sln.mock", "VisualStudio.slnx.mock", "VisualStudio.slnf.mock"}


# TEST 3 — OPENWITHPROGIDS
def test_3_openwithprogids():
    """
    Given an extension with multiple OpenWithProgids, all relevant application
    associations remain distinguishable and correctly associated.
    """
    mock_data = {
        "": {"subkeys": [".csproj"], "values": []},
        ".csproj": {
            "": "VisualStudio.Launcher.csproj",
            "subkeys": ["OpenWithProgids"],
            "values": []
        },
        ".csproj\\OpenWithProgids": {
            "subkeys": [],
            "values": [
                ("VisualStudio.csproj.mock", ""),
                ("VSCode.csproj", "")
            ]
        },
        "VisualStudio.Launcher.csproj\\shell\\open\\command": {
            "": '"C:\\VS\\VSLauncher.exe" "%1"', "subkeys": [], "values": []
        },
        "VisualStudio.csproj.mock\\shell\\open\\command": {
            "": '"C:\\VS\\devenv.exe" "%1"', "subkeys": [], "values": []
        },
        "VSCode.csproj\\shell\\open\\command": {
            "": '"C:\\VSCode\\Code.exe" "%1"', "subkeys": [], "values": []
        }
    }

    with patch_registry(mock_data):
        vs_profile = evaluate_capabilities(
            executable_path="C:\\VS\\devenv.exe",
            classification="USER_APPLICATION",
            display_name="Visual Studio",
            app_id="visual-studio"
        )
        vscode_profile = evaluate_capabilities(
            executable_path="C:\\VSCode\\Code.exe",
            classification="USER_APPLICATION",
            display_name="Visual Studio Code",
            app_id="visual-studio-code"
        )

        assert len(vs_profile.file_associations) == 1
        assert vs_profile.file_associations[0].extension == ".csproj"
        assert vs_profile.file_associations[0].prog_id == "VisualStudio.csproj.mock"
        assert vs_profile.file_associations[0].command == '"C:\\VS\\devenv.exe" "%1"'
        assert vs_profile.file_associations[0].application_id == "visual-studio"

        assert len(vscode_profile.file_associations) == 1
        assert vscode_profile.file_associations[0].extension == ".csproj"
        assert vscode_profile.file_associations[0].prog_id == "VSCode.csproj"
        assert vscode_profile.file_associations[0].command == '"C:\\VSCode\\Code.exe" "%1"'
        assert vscode_profile.file_associations[0].application_id == "visual-studio-code"


# TEST 4 — APPLICATION-SPECIFIC ASSOCIATION
def test_4_application_specific_association():
    """
    Given Application A -> .abc and Application B -> .xyz,
    the evidence for A does not accidentally appear under B.
    """
    mock_data = {
        "": {"subkeys": [".abc", ".xyz"], "values": []},
        ".abc": {"": "AppA.File", "subkeys": [], "values": []},
        ".xyz": {"": "AppB.File", "subkeys": [], "values": []},
        "AppA.File\\shell\\open\\command": {
            "": '"C:\\AppA\\app_a.exe" "%1"', "subkeys": [], "values": []
        },
        "AppB.File\\shell\\open\\command": {
            "": '"C:\\AppB\\app_b.exe" "%1"', "subkeys": [], "values": []
        }
    }

    with patch_registry(mock_data):
        profile_a = evaluate_capabilities(
            executable_path="C:\\AppA\\app_a.exe",
            classification="USER_APPLICATION",
            display_name="App A",
            app_id="app-a"
        )
        profile_b = evaluate_capabilities(
            executable_path="C:\\AppB\\app_b.exe",
            classification="USER_APPLICATION",
            display_name="App B",
            app_id="app-b"
        )

        assert len(profile_a.file_associations) == 1
        assert profile_a.file_associations[0].extension == ".abc"
        assert profile_a.file_associations[0].application_id == "app-a"

        assert len(profile_b.file_associations) == 1
        assert profile_b.file_associations[0].extension == ".xyz"
        assert profile_b.file_associations[0].application_id == "app-b"


# TEST 5 — FOLDER HANDLER
def test_5_folder_handler():
    """
    Given Directory\\shell\\git_gui\\command, the evidence retains application,
    verb, command, executable, and source.
    """
    mock_data = {
        "": {"subkeys": [], "values": []},
        "Directory\\shell": {"subkeys": ["git_gui"], "values": []},
        "Directory\\shell\\git_gui\\command": {
            "": '"C:\\Git\\cmd\\git-gui.exe" "--working-dir" "%1"', "subkeys": [], "values": []
        }
    }

    with patch_registry(mock_data):
        profile = evaluate_capabilities(
            executable_path="C:\\Git\\cmd\\git-gui.exe",
            classification="USER_APPLICATION",
            display_name="Git GUI",
            app_id="git-gui"
        )

        assert profile.open_folder == CapabilityResult.SUPPORTED
        assert len(profile.folder_handlers) == 1

        fh = profile.folder_handlers[0]
        assert fh.application_id == "git-gui"
        assert fh.verb == "git_gui"
        assert fh.command == '"C:\\Git\\cmd\\git-gui.exe" "--working-dir" "%1"'
        assert fh.executable == "C:\\Git\\cmd\\git-gui.exe"
        assert fh.source == "Directory\\shell\\git_gui\\command"


# TEST 6 — MULTIPLE FOLDER HANDLERS
def test_6_multiple_folder_handlers():
    """
    Multiple folder handlers (e.g. Directory and Directory\\Background) must remain distinguishable.
    """
    mock_data = {
        "": {"subkeys": [], "values": []},
        "Directory\\shell": {"subkeys": ["git_gui"], "values": []},
        "Directory\\shell\\git_gui\\command": {
            "": '"C:\\Git\\cmd\\git-gui.exe" "--working-dir" "%1"', "subkeys": [], "values": []
        },
        "Directory\\Background\\shell": {"subkeys": ["git_gui"], "values": []},
        "Directory\\Background\\shell\\git_gui\\command": {
            "": '"C:\\Git\\cmd\\git-gui.exe" "--working-dir" "%v."', "subkeys": [], "values": []
        }
    }

    with patch_registry(mock_data):
        profile = evaluate_capabilities(
            executable_path="C:\\Git\\cmd\\git-gui.exe",
            classification="USER_APPLICATION",
            display_name="Git GUI",
            app_id="git-gui"
        )

        assert len(profile.folder_handlers) == 2
        commands = {fh.command for fh in profile.folder_handlers}
        sources = {fh.source for fh in profile.folder_handlers}

        assert 'Directory\\shell\\git_gui\\command' in sources
        assert 'Directory\\Background\\shell\\git_gui\\command' in sources
        assert '"C:\\Git\\cmd\\git-gui.exe" "--working-dir" "%1"' in commands
        assert '"C:\\Git\\cmd\\git-gui.exe" "--working-dir" "%v."' in commands


# TEST 7 — PROVENANCE
def test_7_provenance():
    """
    Evidence records preserve their exact Windows registry/source origin.
    """
    fa = FileAssociationEvidence(
        application_id="vscode",
        extension=".py",
        prog_id="VSCode.py",
        command='"C:\\VSCode\\Code.exe" "%1"',
        source="HKCR\\VSCode.py\\shell\\open\\command",
        verb="open",
        reliability=1.0
    )
    assert fa.source == "HKCR\\VSCode.py\\shell\\open\\command"
    dev = fa.to_discovery_evidence()
    assert dev.source == "HKCR\\VSCode.py\\shell\\open\\command"
    assert dev.metadata["source_registry"] == "HKCR\\VSCode.py\\shell\\open\\command"
    assert dev.metadata["application_id"] == "vscode"

    fh = FolderHandlerEvidence(
        application_id="vscode",
        verb="VSCode",
        command='"C:\\VSCode\\Code.exe" "%V"',
        source="Directory\\shell\\VSCode\\command",
        reliability=1.0
    )
    assert fh.source == "Directory\\shell\\VSCode\\command"
    dev_f = fh.to_discovery_evidence()
    assert dev_f.source == "Directory\\shell\\VSCode\\command"
    assert dev_f.metadata["source_registry"] == "Directory\\shell\\VSCode\\command"
    assert dev_f.metadata["application_id"] == "vscode"


# TEST 8 — BACKWARD COMPATIBILITY
def test_8_backward_compatibility():
    """
    Existing open_file, open_folder, open_url, file_template, folder_template,
    and os_evidence behavior continues to work seamlessly.
    """
    mock_data = {
        "": {"subkeys": [".txt"], "values": []},
        ".txt": {"": "txtfile", "subkeys": [], "values": []},
        "txtfile\\shell\\open\\command": {
            "": '"C:\\Windows\\notepad.exe" "%1"', "subkeys": [], "values": []
        },
        "Directory\\shell": {"subkeys": ["open"], "values": []},
        "Directory\\shell\\open\\command": {
            "": '"C:\\Windows\\notepad.exe" "%1"', "subkeys": [], "values": []
        }
    }

    with patch_registry(mock_data):
        profile = evaluate_capabilities(
            executable_path="C:\\Windows\\notepad.exe",
            classification="USER_APPLICATION",
            display_name="Notepad",
            app_id="notepad"
        )

        assert profile.open_file == CapabilityResult.SUPPORTED
        assert profile.open_folder == CapabilityResult.SUPPORTED
        assert profile.open_url == CapabilityResult.UNKNOWN
        assert profile.file_template == '"C:\\Windows\\notepad.exe" "%1"'
        assert profile.folder_template == '"C:\\Windows\\notepad.exe" "%1"'

        # os_evidence has both file and folder items
        assert any(e.value == "FILE" and e.metadata.get("extension") == ".txt" for e in profile.os_evidence)
        assert any(e.value == "FOLDER" and e.metadata.get("shell_verb") == "open" for e in profile.os_evidence)


# TEST 9 — NO PROJECT INFERENCE
def test_9_no_project_inference():
    """
    Given generic folder and file evidence:
    DO NOT create a PROJECT relationship.
    Confirms that preserving rich Windows evidence does NOT alter project semantics.
    """
    fa = FileAssociationEvidence(
        application_id="generic-tool",
        extension=".xyz",
        prog_id="XYZFile",
        command='"C:\\generic.exe" "%1"',
        source="HKCR\\XYZFile\\shell\\open\\command"
    )
    fh = FolderHandlerEvidence(
        application_id="generic-tool",
        verb="open",
        command='"C:\\generic.exe" "%1"',
        source="Directory\\shell\\open\\command"
    )

    profile = ApplicationProfile(
        identity=ApplicationIdentity(
            id="generic-tool",
            display_name="Generic Tool",
            executable_path="C:\\generic.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        file_associations=[fa],
        folder_handlers=[fh],
        os_evidence=[fa.to_discovery_evidence(), fh.to_discovery_evidence()]
    )

    engine = InferenceEngine()
    rels = engine.generate_relationships(profile)

    # Must NOT infer PROJECT
    project_rels = [r for r in rels if r.target_type == TargetType.PROJECT]
    assert len(project_rels) == 0, "Generic file/folder evidence must NOT infer PROJECT capability"

    # Confirms FILE and FOLDER relationships are inferred as expected
    file_rels = [r for r in rels if r.target_type == TargetType.FILE]
    assert len(file_rels) == 1
    assert file_rels[0].support_status == SupportStatus.SUPPORTED

    folder_rels = [r for r in rels if r.target_type == TargetType.FOLDER]
    assert len(folder_rels) == 1
    assert folder_rels[0].support_status == SupportStatus.SUPPORTED


# TEST 10 — EXECUTABLE COLLISION PROTECTION
def test_10_executable_collision_protection():
    """
    Focused regression test proving executable collision protection:
    Exact path and basename matching must NOT allow arbitrary substring matches.
    Specifically:
      Case A: Requested 'code.exe' vs '"C:\\SomeApp\\barcode.exe" "%1"' -> False
      Case B: Requested 'barcode.exe' vs '"C:\\SomeApp\\code.exe" "%1"' -> False
      Case C: Requested 'code.exe' vs '"C:\\SomeApp\\code.exe" "%1"' -> True
      Case D: Requested 'C:\\VS\\devenv.exe' vs '"C:\\VS\\devenv.exe" "%1"' -> True
    """
    # CASE A: Requested 'code.exe', Command has 'barcode.exe'
    assert _matches_application_executable(r'"C:\SomeApp\barcode.exe" "%1"', "code.exe") is False
    assert _matches_application_executable(r'"C:\SomeApp\barcode.exe" "%1"', "code.exe", r"C:\SomeApp\code.exe") is False

    # CASE B: Requested 'barcode.exe', Command has 'code.exe'
    assert _matches_application_executable(r'"C:\SomeApp\code.exe" "%1"', "barcode.exe") is False
    assert _matches_application_executable(r'"C:\SomeApp\code.exe" "%1"', "barcode.exe", r"C:\SomeApp\barcode.exe") is False

    # CASE C: Requested 'code.exe', Command has 'code.exe'
    assert _matches_application_executable(r'"C:\SomeApp\code.exe" "%1"', "code.exe") is True
    assert _matches_application_executable(r'"C:\SomeApp\code.exe" "%1"', "code.exe", r"C:\SomeApp\code.exe") is True

    # CASE D: Requested 'C:\VS\devenv.exe', Command has 'C:\VS\devenv.exe'
    assert _matches_application_executable(r'"C:\VS\devenv.exe" "%1"', "devenv.exe", r"C:\VS\devenv.exe") is True
    assert _matches_application_executable(r'"C:\VS\devenv.exe" "%1"', "", r"C:\VS\devenv.exe") is True

    # Same basename, different explicit absolute path: MUST NOT match (prevents cross-app collision)
    assert _matches_application_executable(r'"C:\AppB\foo.exe" "%1"', "foo.exe", r"C:\AppA\foo.exe") is False

    # Same basename, same explicit absolute path: MUST match
    assert _matches_application_executable(r'"C:\AppA\foo.exe" "%1"', "foo.exe", r"C:\AppA\foo.exe") is True

    # Basename fallback when requested app has NO explicit path: matches on basename
    assert _matches_application_executable(r'"C:\SomeLocation\foo.exe" "%1"', "foo.exe", "") is True

    # Command argument variations must not interfere with matching
    assert _matches_application_executable(r'code.exe "%1"', "code.exe") is True
    assert _matches_application_executable(r'"C:\Program Files\Microsoft VS Code\code.exe" "%1"', "code.exe") is True
    assert _matches_application_executable(r'"C:\Program Files\Microsoft Visual Studio\devenv.exe" "%1"', "devenv.exe") is True
    assert _matches_application_executable(r'"C:\Git\cmd\git-gui.exe" "--working-dir" "%1"', "git-gui.exe") is True
    assert _matches_application_executable(r'"C:\Git\cmd\git-gui.exe" "--working-dir" "%1"', "gui.exe") is False
    assert _matches_application_executable(r'"C:\SomeApp\code.exe" %*', "code.exe") is True
    assert _matches_application_executable(r'"C:\SomeApp\code.exe" %V', "code.exe") is True
    assert _matches_application_executable(r'"C:\SomeApp\code.exe" %v.', "code.exe") is True

    # Registry evaluation integration test: code.exe must NOT match barcode.exe association
    mock_data = {
        "": {"subkeys": [".barcode"], "values": []},
        ".barcode": {"": "BarcodeApp.File", "subkeys": [], "values": []},
        "BarcodeApp.File\\shell\\open\\command": {
            "": r'"C:\SomeApp\barcode.exe" "%1"', "subkeys": [], "values": []
        }
    }
    with patch_registry(mock_data):
        # Direct registry file capability check must be UNKNOWN with no matches
        res, template, evidence = _check_registry_file_capability("code.exe", r"C:\SomeApp\code.exe")
        assert res == CapabilityResult.UNKNOWN
        assert template is None
        assert len(evidence) == 0

        # evaluate_capabilities must NOT associate .barcode with code.exe
        profile = evaluate_capabilities(
            executable_path=r"C:\SomeApp\code.exe",
            classification="USER_APPLICATION",
            display_name="Visual Studio Code",
            app_id="vscode"
        )
        assert profile.file_template is None
        assert len(profile.file_associations) == 0
        assert not any(fa.extension == ".barcode" for fa in profile.file_associations)
        assert not any(e.metadata.get("extension") == ".barcode" for e in profile.os_evidence)


# TEST 11 — HKCR\Applications\<app.exe>\SupportedTypes
def test_11_applications_supported_types_evidence():
    """
    Explicit regression test for HKCR\\Applications\\<app.exe>\\SupportedTypes.
    Verifies that:
      Applications\\example.exe
        SupportedTypes
          .abc
          .xyz
    produces separate structured file-association evidence for .abc and .xyz,
    preserving application identity, extension, command, executable, and registry provenance.
    Also confirms it does NOT infer TargetType.PROJECT.
    """
    mock_data = {
        "": {"subkeys": ["Applications"], "values": []},
        "Applications": {"subkeys": ["example.exe"], "values": []},
        "Applications\\example.exe": {
            "subkeys": ["SupportedTypes", "shell"],
            "values": []
        },
        "Applications\\example.exe\\SupportedTypes": {
            "values": [(".abc", ""), (".xyz", "")],
            "subkeys": [".abc", ".xyz"]
        },
        "Applications\\example.exe\\shell": {
            "subkeys": ["open"],
            "values": []
        },
        "Applications\\example.exe\\shell\\open": {
            "subkeys": ["command"],
            "values": []
        },
        "Applications\\example.exe\\shell\\open\\command": {
            "": r'"C:\Apps\example.exe" "%1"',
            "subkeys": [],
            "values": []
        }
    }

    with patch_registry(mock_data):
        profile = evaluate_capabilities(
            executable_path=r"C:\Apps\example.exe",
            classification="USER_APPLICATION",
            display_name="Example Application",
            app_id="example-app"
        )

        assert profile.open_file == CapabilityResult.SUPPORTED
        assert len(profile.file_associations) == 2

        ext_map = {fa.extension: fa for fa in profile.file_associations}
        assert ".abc" in ext_map
        assert ".xyz" in ext_map

        for ext in [".abc", ".xyz"]:
            fa = ext_map[ext]
            assert fa.application_id == "example-app"
            assert fa.extension == ext
            assert fa.command == r'"C:\Apps\example.exe" "%1"'
            assert fa.executable == r"C:\Apps\example.exe"
            assert fa.source == r"HKCR\Applications\example.exe\shell\open\command"
            assert fa.verb == "open"
            assert fa.reliability == 1.0

        # Confirm evidence preservation does NOT infer TargetType.PROJECT
        engine = InferenceEngine()
        app_profile = ApplicationProfile(
            identity=ApplicationIdentity(
                id="example-app",
                display_name="Example Application",
                executable_path=r"C:\Apps\example.exe"
            ),
            classification=ApplicationClassification.USER_APPLICATION,
            architecture=ApplicationArchitecture.UNKNOWN,
            file_associations=profile.file_associations,
            folder_handlers=profile.folder_handlers,
            os_evidence=profile.os_evidence
        )
        rels = engine.generate_relationships(app_profile)
        project_rels = [r for r in rels if r.target_type == TargetType.PROJECT]
        assert len(project_rels) == 0, "SupportedTypes must NOT infer TargetType.PROJECT"

        file_rels = [r for r in rels if r.target_type == TargetType.FILE]
        assert len(file_rels) == 1
        assert file_rels[0].support_status == SupportStatus.SUPPORTED


# TEST 12 — END-TO-END DISCOVERY EVIDENCE PRESERVATION
def test_12_end_to_end_discovery_preserves_structured_evidence():
    """
    End-to-end test proving that structured evidence survives the entire discovery pipeline:
      registry evidence
          ↓
      evaluate_capabilities()
          ↓
      ApplicationProfile
          ↓
      discover_applications()
          ↓
      deduplication

    Deduplication must NOT discard file_associations or folder_handlers.
    """
    mock_data = {
        # HKCR file association for .code-workspace
        "": {"subkeys": [".code-workspace", "Directory"], "values": []},
        ".code-workspace": {"": "VSCode.code-workspace", "subkeys": [], "values": []},
        "VSCode.code-workspace\\shell\\open\\command": {
            "": r'"C:\Program Files\Microsoft VS Code\Code.exe" "%1"',
            "subkeys": [],
            "values": []
        },
        # HKCR directory shell folder handler
        "Directory\\shell": {"subkeys": ["VSCode"], "values": []},
        "Directory\\shell\\VSCode\\command": {
            "": r'"C:\Program Files\Microsoft VS Code\Code.exe" "%V"',
            "subkeys": [],
            "values": []
        },
        # App Paths
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths": {
            "subkeys": ["Code.exe"],
            "values": []
        },
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\Code.exe": {
            "": r"C:\Program Files\Microsoft VS Code\Code.exe",
            "subkeys": [],
            "values": []
        }
    }

    mock_uninstall = [
        {
            "display_name": "Microsoft Visual Studio Code",
            "install_location": r"C:\Program Files\Microsoft VS Code",
            "display_icon": r"C:\Program Files\Microsoft VS Code\Code.exe",
            "publisher": "Microsoft Corporation"
        }
    ]

    mock_start_apps = [
        {
            "Name": "Visual Studio Code",
            "AppID": r"shell:AppsFolder\Microsoft.VSCode"
        }
    ]

    with patch_registry(mock_data), \
         patch("app.discovery.application.platform.system", return_value="Windows"), \
         patch("app.discovery.application.os.path.exists", return_value=True), \
         patch("app.discovery.application.os.path.isfile", return_value=True), \
         patch("app.discovery.application._get_uninstall_records", return_value=mock_uninstall), \
         patch("app.discovery.application._get_start_apps", return_value=mock_start_apps):

        apps = discover_applications()
        assert len(apps) >= 1

        vscode_apps = [a for a in apps if "Code" in a.identity.display_name or a.identity.id == "visual-studio-code"]
        assert len(vscode_apps) == 1, "Deduplication must unify Start Menu and App Paths entries into one profile"

        vscode = vscode_apps[0]
        # Identity verified
        assert vscode.identity.id == "visual-studio-code"
        assert vscode.identity.executable_path == r"C:\Program Files\Microsoft VS Code\Code.exe"

        # Structured file associations preserved through discovery and deduplication
        assert len(vscode.file_associations) >= 1
        ws_fa = next((fa for fa in vscode.file_associations if fa.extension == ".code-workspace"), None)
        assert ws_fa is not None, "Structured file association for .code-workspace must survive discovery"
        assert ws_fa.application_id == "visual-studio-code"
        assert ws_fa.command == r'"C:\Program Files\Microsoft VS Code\Code.exe" "%1"'
        assert ws_fa.executable == r"C:\Program Files\Microsoft VS Code\Code.exe"
        assert ws_fa.source == r"HKCR\VSCode.code-workspace\shell\open\command"

        # Structured folder handlers preserved through discovery and deduplication
        assert len(vscode.folder_handlers) >= 1
        dir_fh = next((fh for fh in vscode.folder_handlers if fh.verb == "VSCode"), None)
        assert dir_fh is not None, "Structured folder handler for VSCode must survive discovery"
        assert dir_fh.application_id == "visual-studio-code"
        assert dir_fh.command == r'"C:\Program Files\Microsoft VS Code\Code.exe" "%V"'
        assert dir_fh.executable == r"C:\Program Files\Microsoft VS Code\Code.exe"
        assert dir_fh.source == r"Directory\shell\VSCode\command"

        # Capabilities object also holds structured evidence
        assert any(fa.extension == ".code-workspace" for fa in vscode.capabilities.file_associations)
        assert any(fh.verb == "VSCode" for fh in vscode.capabilities.folder_handlers)


# TEST 13 — WINDOWS PATH HANDLING, SPACES, AND TARGET PLACEHOLDERS
def test_13_windows_path_handling_and_placeholders():
    """
    Focused regression test covering Windows path handling:
    - Quoted executable paths with spaces (VS Code, Visual Studio)
    - Folder handlers with arguments (--working-dir)
    - Target placeholders (%1, %*, %V, %v.)
    - Non-splitting of legitimate target paths with spaces
    """
    # CASE A — Quoted executable path containing spaces
    cmd_a = r'"C:\Program Files\Microsoft VS Code\Code.exe" "%1"'
    assert extract_executable_from_command(cmd_a) == r"C:\Program Files\Microsoft VS Code\Code.exe"

    # CASE B — Visual Studio style path
    cmd_b = r'"C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\devenv.exe" "%1"'
    assert extract_executable_from_command(cmd_b) == r"C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\devenv.exe"

    # CASE C — Folder handler with arguments
    cmd_c = r'"C:\Program Files\Git\cmd\git-gui.exe" "--working-dir" "%1"'
    assert extract_executable_from_command(cmd_c) == r"C:\Program Files\Git\cmd\git-gui.exe"

    # CASE D — Quoted command with %*
    cmd_d = r'"C:\Path With Spaces\app.exe" %*'
    assert extract_executable_from_command(cmd_d) == r"C:\Path With Spaces\app.exe"

    # CASE E — Quoted command with %V
    cmd_e = r'"C:\Path With Spaces\app.exe" "%V"'
    assert extract_executable_from_command(cmd_e) == r"C:\Path With Spaces\app.exe"

    # CASE F — Quoted command with %v.
    cmd_f = r'"C:\Path With Spaces\app.exe" "%v."'
    assert extract_executable_from_command(cmd_f) == r"C:\Path With Spaces\app.exe"

    # CASE G — False collision
    assert _matches_application_executable(r'"C:\SomeApp\barcode.exe" "%1"', "code.exe") is False

    # CASE H — Legitimate basename match
    assert _matches_application_executable(r'"C:\Program Files\Microsoft VS Code\code.exe" "%1"', "code.exe") is True

    # CASE I — Legitimate Windows target path containing spaces
    target_path = r"C:\Users\Ram\My Projects\Aegis"
    fa = FileAssociationEvidence(
        application_id="vscode",
        extension=".py",
        prog_id="VSCode.py",
        command=cmd_a,
        executable=r"C:\Program Files\Microsoft VS Code\Code.exe",
        source=r"HKCR\VSCode.py\shell\open\command"
    )
    # The evidence layer retains original command string verbatim
    assert fa.command == cmd_a
    # Executable extraction is unaffected by arguments or potential target path shape
    assert extract_executable_from_command(fa.command) == r"C:\Program Files\Microsoft VS Code\Code.exe"
    # Target replacement maintains quote encapsulation; spaces in target path are preserved without splitting
    instantiated = fa.command.replace("%1", target_path)
    assert instantiated == r'"C:\Program Files\Microsoft VS Code\Code.exe" "C:\Users\Ram\My Projects\Aegis"'


# TEST 14 — REGISTRY PROVENANCE PRESERVATION AND DEDUPLICATION
def test_14_registry_provenance_distinct_records_and_deduplication():
    """
    Proves that records with the same command but different provenance/ProgID
    remain distinct, while exact duplicate observations are eliminated.
    - File: same extension (.foo) and command, but different ProgID and registry source -> 2 records
    - Folder: same verb (open) and command, but Directory\\shell vs Directory\\Background\\shell -> 2 records
    - Exact duplicate observation -> 1 record
    """
    mock_data = {
        # HKCR has .foo with default ProgID Foo.Primary and OpenWithProgids with Foo.Alternate
        "": {"subkeys": [".foo", "Directory"], "values": []},
        ".foo": {"": "Foo.Primary", "subkeys": ["OpenWithProgids"], "values": []},
        ".foo\\OpenWithProgids": {
            "values": [("Foo.Alternate", "")],
            "subkeys": []
        },
        "Foo.Primary\\shell\\open\\command": {
            "": r'"C:\Apps\foo.exe" "%1"', "subkeys": [], "values": []
        },
        "Foo.Alternate\\shell\\open\\command": {
            "": r'"C:\Apps\foo.exe" "%1"', "subkeys": [], "values": []
        },
        # Folder handlers: Directory\shell\open and Directory\Background\shell\open
        "Directory\\shell": {"subkeys": ["open"], "values": []},
        "Directory\\shell\\open\\command": {
            "": r'"C:\Apps\foo.exe" "%1"', "subkeys": [], "values": []
        },
        "Directory\\Background\\shell": {"subkeys": ["open"], "values": []},
        "Directory\\Background\\shell\\open\\command": {
            "": r'"C:\Apps\foo.exe" "%1"', "subkeys": [], "values": []
        }
    }

    with patch_registry(mock_data):
        profile = evaluate_capabilities(
            executable_path=r"C:\Apps\foo.exe",
            classification="USER_APPLICATION",
            display_name="Foo App",
            app_id="foo-app"
        )

        # File evidence: 2 distinct records because ProgID and Source differ
        assert len(profile.file_associations) == 2, "Distinct ProgID/Source must NOT be collapsed"
        prog_ids = {fa.prog_id for fa in profile.file_associations}
        assert prog_ids == {"Foo.Primary", "Foo.Alternate"}
        sources = {fa.source for fa in profile.file_associations}
        assert sources == {
            r"HKCR\Foo.Primary\shell\open\command",
            r"HKCR\Foo.Alternate\shell\open\command"
        }

        # Folder evidence: 2 distinct records because Directory\\shell vs Directory\\Background\\shell differ
        assert len(profile.folder_handlers) == 2, "Distinct folder registry sources must NOT be collapsed"
        folder_sources = {fh.source for fh in profile.folder_handlers}
        assert folder_sources == {
            r"Directory\shell\open\command",
            r"Directory\Background\shell\open\command"
        }

    # Exact duplicate test: Deduplicating identical evidence yields 1 record
    fa1 = FileAssociationEvidence(
        application_id="foo-app",
        extension=".foo",
        prog_id="Foo.Primary",
        command=r'"C:\Apps\foo.exe" "%1"',
        executable=r"C:\Apps\foo.exe",
        source=r"HKCR\Foo.Primary\shell\open\command"
    )
    fa2 = FileAssociationEvidence(
        application_id="foo-app",
        extension=".foo",
        prog_id="Foo.Primary",
        command=r'"C:\Apps\foo.exe" "%1"',
        executable=r"C:\Apps\foo.exe",
        source=r"HKCR\Foo.Primary\shell\open\command"
    )
    assert fa1.get_dedup_key() == fa2.get_dedup_key()


# TEST 15 — APPLICATION IDENTITY ISOLATION DURING DEDUPLICATION
def test_15_application_identity_isolation_during_deduplication():
    """
    Proves that deduplication and profile merging never allows evidence from one application
    to migrate into another, even when commands, extensions, verbs, and executables are identical.
    Exercises the real production merge mechanism (merge_application_profiles) and discover_applications.
    """
    # 1. Real production merge isolation test
    fa_alpha = FileAssociationEvidence(
        application_id="app-alpha",
        extension=".alpha",
        prog_id="AlphaDoc",
        command=r'"C:\AppA\app.exe" "%1"',
        executable=r"C:\AppA\app.exe",
        source=r"HKCR\AlphaDoc\shell\open\command"
    )
    fh_alpha = FolderHandlerEvidence(
        application_id="app-alpha",
        verb="open",
        command=r'"C:\AppA\app.exe" "%1"',
        executable=r"C:\AppA\app.exe",
        source=r"Directory\shell\open\command"
    )
    profile_alpha = ApplicationProfile(
        identity=ApplicationIdentity(
            id="app-alpha",
            display_name="App Alpha",
            executable_path=r"C:\AppA\app.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        file_associations=[fa_alpha],
        folder_handlers=[fh_alpha],
        os_evidence=[fa_alpha.to_discovery_evidence(), fh_alpha.to_discovery_evidence()]
    )

    fa_beta = FileAssociationEvidence(
        application_id="app-beta",
        extension=".beta",
        prog_id="BetaDoc",
        command=r'"C:\AppB\app.exe" "%1"',
        executable=r"C:\AppB\app.exe",
        source=r"HKCR\BetaDoc\shell\open\command"
    )
    fh_beta = FolderHandlerEvidence(
        application_id="app-beta",
        verb="open",
        command=r'"C:\AppB\app.exe" "%1"',
        executable=r"C:\AppB\app.exe",
        source=r"Directory\shell\open\command"
    )
    profile_beta = ApplicationProfile(
        identity=ApplicationIdentity(
            id="app-beta",
            display_name="App Beta",
            executable_path=r"C:\AppB\app.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        file_associations=[fa_beta],
        folder_handlers=[fh_beta],
        os_evidence=[fa_beta.to_discovery_evidence(), fh_beta.to_discovery_evidence()]
    )

    # Exercise the REAL production merge mechanism: attempt merging Beta into Alpha
    merged_alpha = merge_application_profiles(profile_alpha, profile_beta)

    # Verify Alpha strictly retains ONLY Alpha evidence
    assert merged_alpha.identity.id == "app-alpha"
    assert len(merged_alpha.file_associations) == 1
    assert len(merged_alpha.folder_handlers) == 1
    assert all(fa.application_id == "app-alpha" for fa in merged_alpha.file_associations)
    assert all(fh.application_id == "app-alpha" for fh in merged_alpha.folder_handlers)
    assert not any(fa.application_id == "app-beta" for fa in merged_alpha.file_associations)
    assert not any(fh.application_id == "app-beta" for fh in merged_alpha.folder_handlers)
    assert not any(fa.extension == ".beta" for fa in merged_alpha.file_associations)

    # 2. Exercise discovery pipeline end-to-end with two applications sharing the same executable name (app.exe)
    # but having different absolute paths
    mock_data = {
        "": {"subkeys": [".alpha", ".beta"], "values": []},
        ".alpha": {"": "AlphaDoc", "subkeys": [], "values": []},
        "AlphaDoc\\shell\\open\\command": {
            "": r'"C:\AppA\app.exe" "%1"', "subkeys": [], "values": []
        },
        ".beta": {"": "BetaDoc", "subkeys": [], "values": []},
        "BetaDoc\\shell\\open\\command": {
            "": r'"C:\AppB\app.exe" "%1"', "subkeys": [], "values": []
        }
    }

    mock_uninstall = [
        {"display_name": "App Alpha", "install_location": r"C:\AppA", "display_icon": r"C:\AppA\app.exe", "publisher": "Alpha Corp"},
        {"display_name": "App Beta", "install_location": r"C:\AppB", "display_icon": r"C:\AppB\app.exe", "publisher": "Beta Corp"}
    ]

    mock_start_apps = [
        {"Name": "App Alpha", "AppID": r"C:\AppA\app.exe"},
        {"Name": "App Beta", "AppID": r"C:\AppB\app.exe"}
    ]

    with patch_registry(mock_data), \
         patch("app.discovery.application.platform.system", return_value="Windows"), \
         patch("app.discovery.application.os.path.exists", return_value=True), \
         patch("app.discovery.application.os.path.isfile", return_value=True), \
         patch("app.discovery.application._get_uninstall_records", return_value=mock_uninstall), \
         patch("app.discovery.application._get_start_apps", return_value=mock_start_apps):

        apps = discover_applications()
        disc_alpha = next((a for a in apps if a.identity.id == "app-alpha"), None)
        disc_beta = next((a for a in apps if a.identity.id == "app-beta"), None)

        assert disc_alpha is not None
        assert disc_beta is not None

        # Evidence must remain strictly bound to its own application
        assert all(fa.application_id == "app-alpha" for fa in disc_alpha.file_associations)
        assert all(fa.application_id == "app-beta" for fa in disc_beta.file_associations)
        assert any(fa.extension == ".alpha" for fa in disc_alpha.file_associations)
        assert not any(fa.extension == ".beta" for fa in disc_alpha.file_associations)
        assert any(fa.extension == ".beta" for fa in disc_beta.file_associations)
        assert not any(fa.extension == ".alpha" for fa in disc_beta.file_associations)


# TEST 16 — CONSISTENT PROVENANCE CONVERSION
def test_16_consistent_provenance_conversion():
    """
    Proves that both FileAssociationEvidence and FolderHandlerEvidence
    convert to DiscoveryEvidence consistently without dropping their exact registry source,
    application_id, verb, command, or executable.
    """
    fa = FileAssociationEvidence(
        application_id="my-app",
        extension=".data",
        prog_id="DataFile",
        command=r'"C:\App\data.exe" "%1"',
        executable=r"C:\App\data.exe",
        source=r"HKCR\DataFile\shell\open\command",
        verb="open",
        reliability=0.95
    )
    dev_file = fa.to_discovery_evidence()
    assert dev_file.source == r"HKCR\DataFile\shell\open\command"
    assert dev_file.type == "TARGET_SUPPORT"
    assert dev_file.value == "FILE"
    assert dev_file.reliability == 0.95
    assert dev_file.metadata["source_registry"] == r"HKCR\DataFile\shell\open\command"
    assert dev_file.metadata["application_id"] == "my-app"
    assert dev_file.metadata["command"] == r'"C:\App\data.exe" "%1"'
    assert dev_file.metadata["executable"] == r"C:\App\data.exe"
    assert dev_file.metadata["extension"] == ".data"
    assert dev_file.metadata["progid"] == "DataFile"
    assert dev_file.metadata["shell_verb"] == "open"

    fh = FolderHandlerEvidence(
        application_id="my-app",
        verb="explore",
        command=r'"C:\App\data.exe" "%V"',
        executable=r"C:\App\data.exe",
        source=r"Directory\shell\explore\command",
        reliability=0.95
    )
    dev_folder = fh.to_discovery_evidence()
    # Source is consistently preserved as the actual registry path
    assert dev_folder.source == r"Directory\shell\explore\command"
    assert dev_folder.type == "TARGET_SUPPORT"
    assert dev_folder.value == "FOLDER"
    assert dev_folder.reliability == 0.95
    assert dev_folder.metadata["source_registry"] == r"Directory\shell\explore\command"
    assert dev_folder.metadata["application_id"] == "my-app"
    assert dev_folder.metadata["command"] == r'"C:\App\data.exe" "%V"'
    assert dev_folder.metadata["executable"] == r"C:\App\data.exe"
    assert dev_folder.metadata["shell_verb"] == "explore"


