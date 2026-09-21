import pytest
from app.domain.application import (
    ApplicationProfile, ApplicationIdentity, ApplicationClassification, ApplicationArchitecture,
    FileAssociationEvidence, FolderHandlerEvidence
)
from app.discovery.capabilities import CapabilityProfile
from app.intelligence.domain import (
    TargetType, Capability, LaunchStrategy, SupportStatus,
    CapabilityEvidence, EvidenceReliability, RelationshipRecord
)
from app.intelligence.evidence import EvidenceFusionAlgorithm
from app.intelligence.inference import InferenceEngine
from app.intelligence.graph import ApplicationResourceGraph, CandidateRanker, CompatibilityEvaluator

@pytest.fixture
def inference_engine():
    return InferenceEngine()

@pytest.fixture
def app_graph():
    return ApplicationResourceGraph()

# ---------------------------------------------------------------------------
# 1. Domain Vocabulary Exists
# ---------------------------------------------------------------------------
def test_1_domain_vocabulary_exists():
    assert TargetType.APPLICATION.value == "APPLICATION"
    assert TargetType.FOLDER.value == "FOLDER"
    assert TargetType.FILE.value == "FILE"
    assert TargetType.PROJECT.value == "PROJECT"
    assert TargetType.VAULT.value == "VAULT"
    assert TargetType.URL.value == "URL"
    assert TargetType.VIRTUAL_MACHINE.value == "VIRTUAL_MACHINE"
    assert TargetType.UNKNOWN.value == "UNKNOWN"

    assert Capability.LAUNCH_APPLICATION.value == "LAUNCH_APPLICATION"
    assert Capability.OPEN_FOLDER.value == "OPEN_FOLDER"
    assert Capability.OPEN_FILE.value == "OPEN_FILE"
    assert Capability.OPEN_PROJECT.value == "OPEN_PROJECT"
    assert Capability.OPEN_VAULT.value == "OPEN_VAULT"
    assert Capability.OPEN_URL.value == "OPEN_URL"
    assert Capability.START_MANAGED_RESOURCE.value == "START_MANAGED_RESOURCE"
    assert Capability.UNKNOWN.value == "UNKNOWN"

    assert LaunchStrategy.PATH_ARGUMENT.value == "PATH_ARGUMENT"
    assert LaunchStrategy.FILE_ASSOCIATION.value == "FILE_ASSOCIATION"
    assert LaunchStrategy.SHELL_VERB.value == "SHELL_VERB"
    assert LaunchStrategy.URI_PROTOCOL.value == "URI_PROTOCOL"
    assert LaunchStrategy.CLI_COMMAND.value == "CLI_COMMAND"
    assert LaunchStrategy.MANAGED_RESOURCE_COMMAND.value == "MANAGED_RESOURCE_COMMAND"
    assert LaunchStrategy.GUI_PROJECT_SELECTOR.value == "GUI_PROJECT_SELECTOR"
    assert LaunchStrategy.UNKNOWN.value == "UNKNOWN"

    assert SupportStatus.SUPPORTED.value == "SUPPORTED"
    assert SupportStatus.UNSUPPORTED.value == "UNSUPPORTED"
    assert SupportStatus.UNKNOWN.value == "UNKNOWN"

# ---------------------------------------------------------------------------
# 2. Evidence Fusion Thresholds Work
# ---------------------------------------------------------------------------
def test_2_evidence_fusion_thresholds():
    assert EvidenceFusionAlgorithm.SUPPORTED_THRESHOLD == 0.5
    assert EvidenceFusionAlgorithm.UNSUPPORTED_THRESHOLD == -0.5

    # Boundary at +0.5
    ev_bound_pos = [CapabilityEvidence(source="TEST", type="TEST", value="VAL", reliability=0.5, weight=1.0)]
    status, conf = EvidenceFusionAlgorithm.evaluate(ev_bound_pos)
    assert status == SupportStatus.SUPPORTED
    assert conf == 0.5

    # Boundary at -0.5
    ev_bound_neg = [CapabilityEvidence(source="TEST", type="TEST", value="VAL", reliability=0.5, weight=-1.0)]
    status, conf = EvidenceFusionAlgorithm.evaluate(ev_bound_neg)
    assert status == SupportStatus.UNSUPPORTED
    assert conf == -0.5

    # Just below +0.5 (e.g. 0.49)
    ev_sub = [CapabilityEvidence(source="TEST", type="TEST", value="VAL", reliability=0.49, weight=1.0)]
    status, conf = EvidenceFusionAlgorithm.evaluate(ev_sub)
    assert status == SupportStatus.UNKNOWN
    assert conf == 0.49

# ---------------------------------------------------------------------------
# 3. Positive Evidence Produces SUPPORTED
# ---------------------------------------------------------------------------
def test_3_positive_evidence_produces_supported():
    ev_list = [
        CapabilityEvidence(source="SRC1", type="TARGET_SUPPORT", value="PROJECT", reliability=0.8, weight=1.0),
        CapabilityEvidence(source="SRC2", type="TARGET_SUPPORT", value="PROJECT", reliability=0.5, weight=1.0)
    ]
    status, conf = EvidenceFusionAlgorithm.evaluate(ev_list)
    assert status == SupportStatus.SUPPORTED
    assert conf == 1.0  # Clamped to 1.0

# ---------------------------------------------------------------------------
# 4. Negative Evidence Can Produce UNSUPPORTED
# ---------------------------------------------------------------------------
def test_4_negative_evidence_produces_unsupported():
    ev_list = [
        CapabilityEvidence(source="SRC1", type="TARGET_SUPPORT", value="PROJECT", reliability=1.0, weight=-1.0)
    ]
    status, conf = EvidenceFusionAlgorithm.evaluate(ev_list)
    assert status == SupportStatus.UNSUPPORTED
    assert conf == -1.0

# ---------------------------------------------------------------------------
# 5. Weak / Conflicting Evidence Produces UNKNOWN
# ---------------------------------------------------------------------------
def test_5_weak_conflicting_evidence_produces_unknown():
    # Empty
    status, conf = EvidenceFusionAlgorithm.evaluate([])
    assert status == SupportStatus.UNKNOWN
    assert conf == 0.0

    # Weak (reliability 0.3)
    weak_ev = [CapabilityEvidence(source="SRC1", type="TARGET_SUPPORT", value="PROJECT", reliability=0.3, weight=1.0)]
    status, conf = EvidenceFusionAlgorithm.evaluate(weak_ev)
    assert status == SupportStatus.UNKNOWN
    assert conf == 0.3

    # Conflicting (+0.8 and -0.7 -> net +0.1)
    conflict_ev = [
        CapabilityEvidence(source="SRC1", type="TARGET_SUPPORT", value="PROJECT", reliability=0.8, weight=1.0),
        CapabilityEvidence(source="SRC2", type="TARGET_SUPPORT", value="PROJECT", reliability=0.7, weight=-1.0)
    ]
    status, conf = EvidenceFusionAlgorithm.evaluate(conflict_ev)
    assert status == SupportStatus.UNKNOWN
    assert abs(conf - 0.1) < 1e-4

# ---------------------------------------------------------------------------
# 6. File Evidence Becomes FILE / OPEN_FILE
# ---------------------------------------------------------------------------
def test_6_file_evidence_becomes_file_open_file(inference_engine):
    profile = ApplicationProfile(
        identity=ApplicationIdentity(
            id="text-editor",
            display_name="Text Editor",
            executable_path="C:\\Apps\\editor.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        file_associations=[
            FileAssociationEvidence(
                application_id="text-editor",
                extension=".txt",
                prog_id="txtfile",
                command='"C:\\Apps\\editor.exe" "%1"',
                executable="C:\\Apps\\editor.exe",
                source="HKCR\\.txt\\OpenWithProgids",
                verb="open",
                reliability=1.0
            )
        ]
    )

    rels = inference_engine.generate_relationships(profile)
    file_rels = [r for r in rels if r.target_type == TargetType.FILE]
    assert len(file_rels) == 1
    assert file_rels[0].capability == Capability.OPEN_FILE
    assert file_rels[0].support_status == SupportStatus.SUPPORTED
    assert file_rels[0].strategy in [LaunchStrategy.FILE_ASSOCIATION, LaunchStrategy.PATH_ARGUMENT]

# ---------------------------------------------------------------------------
# 7. Folder Evidence Becomes FOLDER / OPEN_FOLDER
# ---------------------------------------------------------------------------
def test_7_folder_evidence_becomes_folder_open_folder(inference_engine):
    profile = ApplicationProfile(
        identity=ApplicationIdentity(
            id="folder-viewer",
            display_name="Folder Viewer",
            executable_path="C:\\Apps\\viewer.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        folder_handlers=[
            FolderHandlerEvidence(
                application_id="folder-viewer",
                verb="open_folder",
                command='"C:\\Apps\\viewer.exe" "%1"',
                executable="C:\\Apps\\viewer.exe",
                source="Directory\\shell\\open_folder\\command",
                reliability=1.0
            )
        ]
    )

    rels = inference_engine.generate_relationships(profile)
    folder_rels = [r for r in rels if r.target_type == TargetType.FOLDER]
    assert len(folder_rels) == 1
    assert folder_rels[0].capability == Capability.OPEN_FOLDER
    assert folder_rels[0].support_status == SupportStatus.SUPPORTED

# ---------------------------------------------------------------------------
# 8. Generic Folder Evidence Does NOT Become PROJECT
# ---------------------------------------------------------------------------
def test_8_generic_folder_does_not_imply_project(inference_engine):
    profile = ApplicationProfile(
        identity=ApplicationIdentity(
            id="git-gui",
            display_name="Git GUI",
            executable_path="C:\\Git\\cmd\\git-gui.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        folder_handlers=[
            FolderHandlerEvidence(
                application_id="git-gui",
                verb="git_gui",
                command='"C:\\Git\\cmd\\git-gui.exe" "--working-dir" "%1"',
                executable="C:\\Git\\cmd\\git-gui.exe",
                source="Directory\\shell\\git_gui\\command",
                reliability=1.0
            )
        ]
    )

    rels = inference_engine.generate_relationships(profile)
    # FOLDER must be supported
    assert any(r.target_type == TargetType.FOLDER and r.support_status == SupportStatus.SUPPORTED for r in rels)
    # PROJECT must NOT be supported
    assert not any(r.target_type == TargetType.PROJECT for r in rels)

# ---------------------------------------------------------------------------
# 9. VS Code-Like Application Produces PROJECT Support
# ---------------------------------------------------------------------------
def test_9_vscode_like_app_produces_project_support(inference_engine):
    profile = ApplicationProfile(
        identity=ApplicationIdentity(
            id="vscode",
            display_name="Visual Studio Code",
            executable_path="C:\\Users\\home\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )

    rels = inference_engine.generate_relationships(profile)
    assert profile.architecture == ApplicationArchitecture.FOLDER_WORKSPACE

    project_rel = next((r for r in rels if r.target_type == TargetType.PROJECT), None)
    assert project_rel is not None
    assert project_rel.capability == Capability.OPEN_PROJECT
    assert project_rel.strategy == LaunchStrategy.PATH_ARGUMENT
    assert project_rel.support_status == SupportStatus.SUPPORTED

    # Also supports FOLDER and FILE
    assert any(r.target_type == TargetType.FOLDER for r in rels)
    assert any(r.target_type == TargetType.FILE for r in rels)
    # Distinct APPLICATION relationship
    assert any(r.target_type == TargetType.APPLICATION for r in rels)

# ---------------------------------------------------------------------------
# 10. Android Studio Produces PROJECT Support
# ---------------------------------------------------------------------------
def test_10_android_studio_produces_project_support(inference_engine):
    profile = ApplicationProfile(
        identity=ApplicationIdentity(
            id="android-studio",
            display_name="Android Studio",
            executable_path="C:\\Program Files\\Android\\Android Studio\\bin\\studio64.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )

    rels = inference_engine.generate_relationships(profile)
    assert profile.architecture == ApplicationArchitecture.FOLDER_WORKSPACE

    project_rel = next((r for r in rels if r.target_type == TargetType.PROJECT), None)
    assert project_rel is not None
    assert project_rel.capability == Capability.OPEN_PROJECT
    assert project_rel.strategy == LaunchStrategy.PATH_ARGUMENT
    assert project_rel.support_status == SupportStatus.SUPPORTED

# ---------------------------------------------------------------------------
# 11. Obsidian Produces VAULT Support
# ---------------------------------------------------------------------------
def test_11_obsidian_produces_vault_support(inference_engine):
    profile = ApplicationProfile(
        identity=ApplicationIdentity(
            id="obsidian",
            display_name="Obsidian",
            executable_path="C:\\Users\\home\\AppData\\Local\\Programs\\Obsidian\\Obsidian.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )

    rels = inference_engine.generate_relationships(profile)
    assert profile.architecture == ApplicationArchitecture.VAULT_KNOWLEDGE

    vault_rel = next((r for r in rels if r.target_type == TargetType.VAULT), None)
    assert vault_rel is not None
    assert vault_rel.capability == Capability.OPEN_VAULT
    assert vault_rel.strategy == LaunchStrategy.URI_PROTOCOL
    assert vault_rel.support_status == SupportStatus.SUPPORTED

    # Does NOT treat vault as generic project
    assert not any(r.target_type == TargetType.PROJECT for r in rels)

# ---------------------------------------------------------------------------
# 12. VirtualBox Produces VIRTUAL_MACHINE Support
# ---------------------------------------------------------------------------
def test_12_virtualbox_produces_virtual_machine_support(inference_engine):
    profile = ApplicationProfile(
        identity=ApplicationIdentity(
            id="virtualbox",
            display_name="Oracle VM VirtualBox",
            executable_path="C:\\Program Files\\Oracle\\VirtualBox\\VirtualBox.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )

    rels = inference_engine.generate_relationships(profile)
    assert profile.architecture == ApplicationArchitecture.MANAGED_RESOURCE

    vm_rel = next((r for r in rels if r.target_type == TargetType.VIRTUAL_MACHINE), None)
    assert vm_rel is not None
    assert vm_rel.capability == Capability.START_MANAGED_RESOURCE
    assert vm_rel.strategy == LaunchStrategy.MANAGED_RESOURCE_COMMAND
    assert vm_rel.support_status == SupportStatus.SUPPORTED

    # Does NOT treat VM as generic file or project
    assert not any(r.target_type == TargetType.PROJECT for r in rels)

# ---------------------------------------------------------------------------
# 13. Word-Like Applications Do NOT Gain PROJECT Merely from FILE Support
# ---------------------------------------------------------------------------
def test_13_word_does_not_gain_project_merely_from_file_support(inference_engine):
    profile = ApplicationProfile(
        identity=ApplicationIdentity(
            id="microsoft-word",
            display_name="Microsoft Word",
            executable_path="C:\\Program Files\\Microsoft Office\\root\\Office16\\WINWORD.EXE"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        file_associations=[
            FileAssociationEvidence(
                application_id="microsoft-word",
                extension=".docx",
                prog_id="Word.Document.12",
                command='"C:\\Program Files\\Microsoft Office\\root\\Office16\\WINWORD.EXE" /n "%1"',
                executable="C:\\Program Files\\Microsoft Office\\root\\Office16\\WINWORD.EXE",
                source="HKCR\\.docx\\OpenWithProgids",
                verb="open",
                reliability=1.0
            )
        ]
    )

    rels = inference_engine.generate_relationships(profile)
    assert profile.architecture == ApplicationArchitecture.DOCUMENT_FILE

    # Must support FILE
    assert any(r.target_type == TargetType.FILE and r.support_status == SupportStatus.SUPPORTED for r in rels)
    # Must NOT support PROJECT
    assert not any(r.target_type == TargetType.PROJECT for r in rels)

# ---------------------------------------------------------------------------
# 14. Application-Only Utilities Reject PROJECT
# ---------------------------------------------------------------------------
def test_14_application_only_utilities_reject_project(inference_engine):
    profile = ApplicationProfile(
        identity=ApplicationIdentity(
            id="calculator",
            display_name="Calculator",
            executable_path="C:\\Windows\\System32\\calc.exe"
        ),
        classification=ApplicationClassification.SYSTEM_UTILITY,
        architecture=ApplicationArchitecture.UNKNOWN
    )

    rels = inference_engine.generate_relationships(profile)
    assert profile.architecture == ApplicationArchitecture.APPLICATION_ONLY

    # Calculator has APPLICATION launch relationship, but NO file/folder/project relationships
    assert any(r.target_type == TargetType.APPLICATION for r in rels)
    assert not any(r.target_type == TargetType.PROJECT for r in rels)
    assert not any(r.target_type == TargetType.FOLDER for r in rels)
    assert not any(r.target_type == TargetType.FILE for r in rels)

# ---------------------------------------------------------------------------
# 15. Launch Strategies Are Correctly Assigned
# ---------------------------------------------------------------------------
def test_15_launch_strategies_correctly_assigned(inference_engine):
    # VS Code -> PATH_ARGUMENT
    p_code = ApplicationProfile(
        identity=ApplicationIdentity(id="code", display_name="Code", executable_path="C:\\Code\\code.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )
    rels_code = inference_engine.generate_relationships(p_code)
    p_rel = next(r for r in rels_code if r.target_type == TargetType.PROJECT)
    assert p_rel.strategy == LaunchStrategy.PATH_ARGUMENT

    # Obsidian -> URI_PROTOCOL
    p_obs = ApplicationProfile(
        identity=ApplicationIdentity(id="obsidian", display_name="Obsidian", executable_path="C:\\Obsidian\\obsidian.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )
    rels_obs = inference_engine.generate_relationships(p_obs)
    v_rel = next(r for r in rels_obs if r.target_type == TargetType.VAULT)
    assert v_rel.strategy == LaunchStrategy.URI_PROTOCOL

    # VirtualBox -> MANAGED_RESOURCE_COMMAND
    p_vbox = ApplicationProfile(
        identity=ApplicationIdentity(id="vbox", display_name="VirtualBox", executable_path="C:\\VBox\\virtualbox.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )
    rels_vbox = inference_engine.generate_relationships(p_vbox)
    vm_rel = next(r for r in rels_vbox if r.target_type == TargetType.VIRTUAL_MACHINE)
    assert vm_rel.strategy == LaunchStrategy.MANAGED_RESOURCE_COMMAND

# ---------------------------------------------------------------------------
# 16. Architecture Inference Is Deterministic
# ---------------------------------------------------------------------------
def test_16_architecture_inference_is_deterministic(inference_engine):
    def make_profile(exe):
        return ApplicationProfile(
            identity=ApplicationIdentity(id="test", display_name="Test", executable_path=exe),
            classification=ApplicationClassification.USER_APPLICATION,
            architecture=ApplicationArchitecture.UNKNOWN
        )

    # Re-evaluating 5 times yields identical architectures
    for _ in range(5):
        p1 = make_profile("C:\\Code\\code.exe")
        inference_engine.generate_relationships(p1)
        assert p1.architecture == ApplicationArchitecture.FOLDER_WORKSPACE

        p2 = make_profile("C:\\Obsidian\\obsidian.exe")
        inference_engine.generate_relationships(p2)
        assert p2.architecture == ApplicationArchitecture.VAULT_KNOWLEDGE

        p3 = make_profile("C:\\Office\\winword.exe")
        inference_engine.generate_relationships(p3)
        assert p3.architecture == ApplicationArchitecture.DOCUMENT_FILE

# ---------------------------------------------------------------------------
# 17. Application Resource Graph Indexes Relationships Correctly
# ---------------------------------------------------------------------------
def test_17_application_resource_graph_indexes_correctly(inference_engine, app_graph):
    p_code = ApplicationProfile(
        identity=ApplicationIdentity(id="code", display_name="Code", executable_path="C:\\Code\\code.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )
    p_obs = ApplicationProfile(
        identity=ApplicationIdentity(id="obsidian", display_name="Obsidian", executable_path="C:\\Obsidian\\obsidian.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )

    rels_code = inference_engine.generate_relationships(p_code)
    rels_obs = inference_engine.generate_relationships(p_obs)

    app_graph.build([p_code, p_obs], rels_code + rels_obs)

    # applications_by_id
    assert app_graph.indexes.applications_by_id["code"] == p_code
    assert app_graph.indexes.applications_by_id["obsidian"] == p_obs

    # applications_by_target
    assert "code" in app_graph.indexes.applications_by_target[TargetType.PROJECT]
    assert "code" in app_graph.indexes.applications_by_target[TargetType.FOLDER]
    assert "obsidian" in app_graph.indexes.applications_by_target[TargetType.VAULT]
    assert "obsidian" not in app_graph.indexes.applications_by_target.get(TargetType.PROJECT, [])

    # applications_by_capability
    assert "code" in app_graph.indexes.applications_by_capability[Capability.OPEN_PROJECT]
    assert "obsidian" in app_graph.indexes.applications_by_capability[Capability.OPEN_VAULT]

    # applications_by_architecture
    assert "code" in app_graph.indexes.applications_by_architecture[ApplicationArchitecture.FOLDER_WORKSPACE]
    assert "obsidian" in app_graph.indexes.applications_by_architecture[ApplicationArchitecture.VAULT_KNOWLEDGE]

    # applications_by_strategy
    assert "code" in app_graph.indexes.applications_by_strategy[LaunchStrategy.PATH_ARGUMENT]
    assert "obsidian" in app_graph.indexes.applications_by_strategy[LaunchStrategy.URI_PROTOCOL]

# ---------------------------------------------------------------------------
# 18. Rebuilding the Graph Does Not Create Duplicates
# ---------------------------------------------------------------------------
def test_18_rebuilding_graph_does_not_create_duplicates(inference_engine, app_graph):
    p_code = ApplicationProfile(
        identity=ApplicationIdentity(id="code", display_name="Code", executable_path="C:\\Code\\code.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )
    rels = inference_engine.generate_relationships(p_code)

    # Build once
    app_graph.build([p_code], rels)
    count1 = len(app_graph.indexes.relationships_by_app_id["code"])

    # Build twice with duplicate list
    app_graph.build([p_code], rels + rels)
    count2 = len(app_graph.indexes.relationships_by_app_id["code"])

    assert count1 == count2
    assert len(app_graph.indexes.applications_by_target[TargetType.PROJECT]) == 1

# ---------------------------------------------------------------------------
# 19. CompatibilityEvaluator Exact Match (No Project Fallback)
# ---------------------------------------------------------------------------
def test_19_compatibility_evaluator_exact_match_no_project_fallback(inference_engine, app_graph):
    # App A: opens folders (like Explorer or Git GUI)
    p_folder = ApplicationProfile(
        identity=ApplicationIdentity(id="folder-app", display_name="Folder App", executable_path="C:\\f.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        folder_handlers=[
            FolderHandlerEvidence(
                application_id="folder-app", verb="open", command='"C:\\f.exe" "%1"',
                executable="C:\\f.exe", source="Directory\\shell\\open\\command", reliability=1.0
            )
        ]
    )

    # App B: opens files (like Notepad)
    p_file = ApplicationProfile(
        identity=ApplicationIdentity(id="file-app", display_name="File App", executable_path="C:\\e.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        file_associations=[
            FileAssociationEvidence(
                application_id="file-app", extension=".txt", prog_id="txt", command='"C:\\e.exe" "%1"',
                executable="C:\\e.exe", source="HKCR\\.txt", verb="open", reliability=1.0
            )
        ]
    )

    # App C: opens projects (like VS Code)
    p_proj = ApplicationProfile(
        identity=ApplicationIdentity(id="proj-app", display_name="Code App", executable_path="C:\\code.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )

    rels = (
        inference_engine.generate_relationships(p_folder)
        + inference_engine.generate_relationships(p_file)
        + inference_engine.generate_relationships(p_proj)
    )
    app_graph.build([p_folder, p_file, p_proj], rels)

    evaluator = CompatibilityEvaluator(app_graph)

    # Query PROJECT: only proj-app must return; folder-app and file-app must NEVER satisfy it
    proj_candidates = evaluator.find_best_candidates(TargetType.PROJECT, Capability.OPEN_PROJECT)
    proj_ids = [c[0].identity.id for c in proj_candidates]
    assert proj_ids == ["proj-app"]

    # Query FOLDER: folder-app and proj-app return; file-app does not
    folder_candidates = evaluator.find_best_candidates(TargetType.FOLDER, Capability.OPEN_FOLDER)
    folder_ids = [c[0].identity.id for c in folder_candidates]
    assert "folder-app" in folder_ids
    assert "proj-app" in folder_ids
    assert "file-app" not in folder_ids

    # Query FILE: file-app and proj-app return; folder-app does not
    file_candidates = evaluator.find_best_candidates(TargetType.FILE, Capability.OPEN_FILE)
    file_ids = [c[0].identity.id for c in file_candidates]
    assert "file-app" in file_ids
    assert "proj-app" in file_ids
    assert "folder-app" not in file_ids

# ---------------------------------------------------------------------------
# 20. Candidate Ranking Is Deterministic
# ---------------------------------------------------------------------------
def test_20_candidate_ranking_is_deterministic(app_graph):
    # App 1: Generic editor with FOLDER support (architecture UNKNOWN, confidence 0.8)
    p1 = ApplicationProfile(
        identity=ApplicationIdentity(id="app1", display_name="Z Generic", executable_path="C:\\z.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN
    )
    r1 = RelationshipRecord(
        application_id="app1", target_type=TargetType.FOLDER, capability=Capability.OPEN_FOLDER,
        strategy=LaunchStrategy.PATH_ARGUMENT, support_status=SupportStatus.SUPPORTED, confidence=0.8
    )

    # App 2: Workspace IDE with FOLDER support (architecture FOLDER_WORKSPACE, confidence 0.8)
    # Affinity bonus: +0.5 -> effective score 1.3
    p2 = ApplicationProfile(
        identity=ApplicationIdentity(id="app2", display_name="A IDE", executable_path="C:\\a.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.FOLDER_WORKSPACE
    )
    r2 = RelationshipRecord(
        application_id="app2", target_type=TargetType.FOLDER, capability=Capability.OPEN_FOLDER,
        strategy=LaunchStrategy.PATH_ARGUMENT, support_status=SupportStatus.SUPPORTED, confidence=0.8
    )

    ranked = CandidateRanker.rank([(p1, r1), (p2, r2)])
    assert ranked[0][0].identity.id == "app2"  # IDE ranked higher due to architectural affinity
    assert ranked[1][0].identity.id == "app1"

# ---------------------------------------------------------------------------
# 21. Application Identity Remains Intact
# ---------------------------------------------------------------------------
def test_21_application_identity_remains_intact(inference_engine):
    p_alpha = ApplicationProfile(
        identity=ApplicationIdentity(id="app-alpha", display_name="Alpha", executable_path="C:\\AppA\\app.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        file_associations=[
            FileAssociationEvidence(
                application_id="app-alpha", extension=".alpha", command='"C:\\AppA\\app.exe" "%1"',
                executable="C:\\AppA\\app.exe", source="HKCR\\.alpha", verb="open", reliability=1.0
            )
        ]
    )

    rels = inference_engine.generate_relationships(p_alpha)
    for r in rels:
        assert r.application_id == "app-alpha"
        for ev in r.evidence:
            if ev.metadata.get("application_id"):
                assert ev.metadata["application_id"] == "app-alpha"

# ---------------------------------------------------------------------------
# 22. Step 1 Structured Evidence Survives into Intelligence Relationships
# ---------------------------------------------------------------------------
def test_22_step1_structured_evidence_survives_into_intelligence(inference_engine):
    fa = FileAssociationEvidence(
        application_id="test-app",
        extension=".code-workspace",
        prog_id="VSCode.code-workspace",
        command='"C:\\Code\\code.exe" "%1"',
        executable="C:\\Code\\code.exe",
        source="HKCR\\VSCode.code-workspace\\shell\\open\\command",
        verb="open",
        reliability=1.0
    )

    fh = FolderHandlerEvidence(
        application_id="test-app",
        verb="git_gui",
        command='"C:\\Git\\cmd\\git-gui.exe" "--working-dir" "%1"',
        executable="C:\\Git\\cmd\\git-gui.exe",
        source="Directory\\shell\\git_gui\\command",
        reliability=1.0
    )

    profile = ApplicationProfile(
        identity=ApplicationIdentity(id="test-app", display_name="Test App", executable_path="C:\\app.exe"),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        file_associations=[fa],
        folder_handlers=[fh]
    )

    rels = inference_engine.generate_relationships(profile)
    file_rel = next(r for r in rels if r.target_type == TargetType.FILE)
    folder_rel = next(r for r in rels if r.target_type == TargetType.FOLDER)

    # Check File Evidence Survival
    ev_file = next(e for e in file_rel.evidence if e.metadata.get("extension") == ".code-workspace")
    assert ev_file.metadata["progid"] == "VSCode.code-workspace"
    assert ev_file.metadata["source_registry"] == "HKCR\\VSCode.code-workspace\\shell\\open\\command"
    assert ev_file.metadata["command"] == '"C:\\Code\\code.exe" "%1"'

    # Check Folder Evidence Survival
    ev_folder = next(e for e in folder_rel.evidence if e.metadata.get("shell_verb") == "git_gui")
    assert ev_folder.metadata["source_registry"] == "Directory\\shell\\git_gui\\command"
    assert ev_folder.metadata["command"] == '"C:\\Git\\cmd\\git-gui.exe" "--working-dir" "%1"'

# ---------------------------------------------------------------------------
# 23. Unknown Applications Are Not Incorrectly Promoted to Project-Capable
# ---------------------------------------------------------------------------
def test_23_unknown_apps_not_promoted_to_project_capable(inference_engine, app_graph):
    unknown_app = ApplicationProfile(
        identity=ApplicationIdentity(
            id="unknown-tool",
            display_name="Random Tool",
            executable_path="C:\\Tools\\random.exe"
        ),
        classification=ApplicationClassification.USER_APPLICATION,
        architecture=ApplicationArchitecture.UNKNOWN,
        capabilities=CapabilityProfile(open_folder="UNKNOWN", open_file="UNKNOWN")
    )

    rels = inference_engine.generate_relationships(unknown_app)

    # Should NOT have any PROJECT relationship
    assert not any(r.target_type == TargetType.PROJECT for r in rels)

    app_graph.build([unknown_app], rels)
    evaluator = CompatibilityEvaluator(app_graph)

    # Compatibility check should be UNKNOWN or UNSUPPORTED, NEVER SUPPORTED
    status, conf, strat = evaluator.can_handle("unknown-tool", TargetType.PROJECT, Capability.OPEN_PROJECT)
    assert status != SupportStatus.SUPPORTED
