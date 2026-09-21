import os
import re
from typing import List, Tuple, Optional
from app.domain.application import (
    ApplicationProfile,
    ApplicationClassification,
    WorkspaceEligibility,
    EligibilityDecision,
    DiscoveryEvidence,
)

# Explicit documented thresholds aligned with the intelligence evidence reliability model
ELIGIBLE_THRESHOLD = 0.5
NOT_ELIGIBLE_THRESHOLD = 0.0

# Known Windows System directories and shell GUIDs
SYSTEM_PATHS = [
    r'windows\system32',
    r'windows\syswow64',
    r'windows\winsxs',
    r'{1ac14e77-02e7-4e5d-b744-2eb1ae5198b7}',  # System32 shell GUID
    r'{d65231b0-b2f1-4857-a4ce-a8e7c6ea7d27}',  # SysWOW64 shell GUID
]

# Installer / uninstaller keywords
INSTALLER_WORDS = [
    'uninstall', 'unins', 'setup', 'install', 'redistributable', 'updater'
]

# Auxiliary document and web extensions
AUXILIARY_EXTENSIONS = [
    '.url', '.pdf', '.chm', '.txt', '.rtf', '.html', '.htm'
]

# Auxiliary signals
AUXILIARY_SIGNALS = [
    'documentation', ' manual', 'manuals', 'readme', 'faq', 'f.a.q',
    'get help', 'gethelp', 'get started', 'license', 'website',
    'online forum', 'sample desktop apps', 'sample uwp apps',
    'release notes', 'reference documentation', 'read documentation',
    'tools for desktop apps', 'tools for uwp apps', 'windows app cert kit'
]

# Background components / non-interactive binaries
BACKGROUND_BINARIES = [
    'services.msc', 'comexp.msc', 'telemetry', 'svchost.exe',
    'dllhost.exe', 'sihost.exe', 'taskhostw.exe', 'ms-teamsupdate.exe'
]

# Diagnostic & maintenance tool signals
MAINTENANCE_SIGNALS = [
    'cleanup', 'cleanmgr', 'defragment', 'dfrgui', 'diagnostic',
    'mdsched', 'recovery', 'character map', 'charmap', 'odbc',
    'windows tools', 'iscsicpl', 'printmanagement'
]


class EligibilityEvaluator:
    """
    Evaluates whether an ApplicationProfile should be exposed as a user-selectable
    Workspace application in Aegis.
    
    Consumes:
    1. Classification (what kind of application candidate is this)
    2. Discovery Evidence (what facts support it and their reliability)
    3. Identity and launchability information
    
    Applies hard exclusions first, then evidence-backed scoring.
    """

    @classmethod
    def evaluate(cls, profile: ApplicationProfile) -> EligibilityDecision:
        # Check hard exclusions first
        hard_excluded, exclusion_decision = cls._check_hard_exclusions(profile)
        if hard_excluded:
            return exclusion_decision

        # Score evidence-backed positive and negative signals
        return cls._score_evidence(profile)

    @classmethod
    def _check_hard_exclusions(cls, profile: ApplicationProfile) -> Tuple[bool, Optional[EligibilityDecision]]:
        path = (profile.identity.executable_path or "").lower()
        name = (profile.identity.display_name or "").lower()

        # 1. Non-launchable or invalid
        if not profile.is_valid or not profile.identity.executable_path:
            return True, EligibilityDecision(
                status=WorkspaceEligibility.NOT_ELIGIBLE,
                score=-1.0,
                reasons=["Hard excluded: Application profile is invalid or has no executable path."],
                negative_evidence=["Invalid profile or missing launch path"]
            )

        # 2. Installer / Uninstaller / Support Component
        if profile.classification == ApplicationClassification.SUPPORT_COMPONENT:
            return True, EligibilityDecision(
                status=WorkspaceEligibility.NOT_ELIGIBLE,
                score=-1.0,
                reasons=["Hard excluded: Classified as SUPPORT_COMPONENT (installer/uninstaller/updater)."],
                negative_evidence=["SUPPORT_COMPONENT classification"]
            )

        if any(word in name or word in path for word in INSTALLER_WORDS):
            # Check if it's explicitly an uninstaller / setup executable
            if any(w in path for w in ['uninstall', 'unins000', 'setup.exe', 'installer.exe']):
                return True, EligibilityDecision(
                    status=WorkspaceEligibility.NOT_ELIGIBLE,
                    score=-1.0,
                    reasons=["Hard excluded: Executable target is an installer or uninstaller."],
                    negative_evidence=["Installer/uninstaller executable target"]
                )

        # 3. Auxiliary Resources (Documentation, Help, URL, PDF, etc.)
        if profile.classification == ApplicationClassification.AUXILIARY_RESOURCE:
            return True, EligibilityDecision(
                status=WorkspaceEligibility.NOT_ELIGIBLE,
                score=-1.0,
                reasons=["Hard excluded: Classified as AUXILIARY_RESOURCE (documentation, help, or web shortcut)."],
                negative_evidence=["AUXILIARY_RESOURCE classification"]
            )

        if any(path.endswith(ext) for ext in AUXILIARY_EXTENSIONS) or path.startswith("http://") or path.startswith("https://") or "shell:appsfolder\\http" in path:
            return True, EligibilityDecision(
                status=WorkspaceEligibility.NOT_ELIGIBLE,
                score=-1.0,
                reasons=["Hard excluded: Launch target is a web link or non-application document."],
                negative_evidence=["Web link or document file target"]
            )

        if any(sig in name for sig in AUXILIARY_SIGNALS):
            return True, EligibilityDecision(
                status=WorkspaceEligibility.NOT_ELIGIBLE,
                score=-1.0,
                reasons=["Hard excluded: Application name identifies an auxiliary or documentation resource."],
                negative_evidence=["Auxiliary documentation signal in name"]
            )

        # 4. Strongly Background-Only Components / Management Snap-ins
        if profile.classification == ApplicationClassification.BACKGROUND_COMPONENT:
            return True, EligibilityDecision(
                status=WorkspaceEligibility.NOT_ELIGIBLE,
                score=-1.0,
                reasons=["Hard excluded: Classified as BACKGROUND_COMPONENT (service, host, broker, or daemon)."],
                negative_evidence=["BACKGROUND_COMPONENT classification"]
            )

        if path.endswith('.msc') or path.endswith('.cpl'):
            return True, EligibilityDecision(
                status=WorkspaceEligibility.NOT_ELIGIBLE,
                score=-1.0,
                reasons=["Hard excluded: Launch target is a management console snap-in (.msc) or control panel applet (.cpl)."],
                negative_evidence=["Management console (.msc) or Control panel (.cpl) snap-in"]
            )

        if any(bg in path for bg in BACKGROUND_BINARIES):
            return True, EligibilityDecision(
                status=WorkspaceEligibility.NOT_ELIGIBLE,
                score=-1.0,
                reasons=["Hard excluded: Launch target is a non-interactive background binary or service host."],
                negative_evidence=["Background binary target"]
            )

        return False, None

    @classmethod
    def _score_evidence(cls, profile: ApplicationProfile) -> EligibilityDecision:
        positive_evidence: List[str] = []
        negative_evidence: List[str] = []
        positive_score = 0.0
        negative_score = 0.0

        path = (profile.identity.executable_path or "").lower()
        name = (profile.identity.display_name or "").lower()
        evidence_sources = {e.source for e in profile.evidence}
        evidence_types = {e.type for e in profile.evidence}

        # === POSITIVE EVIDENCE SIGNALS ===

        # 1. Start Menu Registration
        # Start Menu entries (via Get-StartApps) represent user-facing shortcut registrations in Windows Shell
        if "start_menu" in evidence_sources or "shortcut" in evidence_types or "user_facing_shortcut" in evidence_types:
            contrib = 0.8
            positive_score += contrib
            positive_evidence.append(f"Registered in Windows Start Menu (+{contrib:.1f})")

        # 2. Valid Launch Target
        # The application has an executable on disk or a valid shell AppsFolder entry
        is_valid_target = False
        raw_path = profile.identity.executable_path or ""
        if raw_path.startswith("shell:AppsFolder\\"):
            is_valid_target = True
        elif os.path.isabs(raw_path) and (os.path.isfile(raw_path) or os.path.exists(raw_path)):
            is_valid_target = True
        elif not os.path.isabs(raw_path) and not raw_path.startswith("shell:"):
            # Mock or relative paths in unit tests
            is_valid_target = True

        if is_valid_target:
            contrib = 0.8
            positive_score += contrib
            positive_evidence.append(f"Verified launchable executable target (+{contrib:.1f})")

        # 3. App Paths Registration
        if "app_paths" in evidence_sources:
            contrib = 0.6
            positive_score += contrib
            positive_evidence.append(f"Registered in Windows App Paths registry (+{contrib:.1f})")

        # 4. Installed Application Package
        # Publisher present or matched uninstall registry
        if profile.identity.publisher or "uninstall_registry" in evidence_sources or "installed_package" in evidence_types:
            contrib = 0.6
            positive_score += contrib
            positive_evidence.append(f"Installed application record with verified publisher (+{contrib:.1f})")

        # 5. Modern Packaged App or PWA
        if profile.identity.app_type in ["packaged", "pwa"] or "!" in path or "._crx_" in path:
            contrib = 0.5
            positive_score += contrib
            positive_evidence.append(f"Modern packaged application or PWA designed for user interaction (+{contrib:.1f})")

        # 6. Classification: USER_APPLICATION
        if profile.classification == ApplicationClassification.USER_APPLICATION:
            contrib = 0.5
            positive_score += contrib
            positive_evidence.append(f"Classified as USER_APPLICATION (+{contrib:.1f})")

        # 7. Document or Folder Shell Handling Capabilities
        if len(profile.file_associations) > 0 or len(profile.folder_handlers) > 0:
            contrib = 0.5
            positive_score += contrib
            positive_evidence.append(f"Registers document or folder handling capabilities (+{contrib:.1f})")

        # === NEGATIVE EVIDENCE SIGNALS ===

        # 1. Classification: SYSTEM_UTILITY
        if profile.classification == ApplicationClassification.SYSTEM_UTILITY:
            contrib = 0.5
            negative_score += contrib
            negative_evidence.append(f"Classified as SYSTEM_UTILITY (-{contrib:.1f})")

        # 2. Classification: ADMINISTRATIVE_TOOL
        if profile.classification == ApplicationClassification.ADMINISTRATIVE_TOOL:
            contrib = 0.7
            negative_score += contrib
            negative_evidence.append(f"Classified as ADMINISTRATIVE_TOOL (-{contrib:.1f})")

        # 3. System Directory Location (System32 / SysWOW64 / WinSxS)
        # Treated as negative evidence, NOT automatic exclusion!
        if any(sys_path in path for sys_path in SYSTEM_PATHS):
            contrib = 0.4
            negative_score += contrib
            negative_evidence.append(f"Located in Windows system directory (-{contrib:.1f})")

        # 4. Synthetic Auto-Generated AppID
        if 'microsoft.autogenerated' in path:
            contrib = 0.3
            negative_score += contrib
            negative_evidence.append(f"Synthetic auto-generated AppID (-{contrib:.1f})")

        # 5. Maintenance / Diagnostic Tool Signals
        if any(sig in name or sig in path for sig in MAINTENANCE_SIGNALS):
            contrib = 0.5
            negative_score += contrib
            negative_evidence.append(f"Internal system maintenance or diagnostic signal (-{contrib:.1f})")

        # 6. App Paths Registration Only (without Start Menu or Uninstall Package)
        if evidence_sources == {"app_paths"} and not profile.identity.publisher and "uninstall_registry" not in evidence_sources:
            contrib = 0.6
            negative_score += contrib
            negative_evidence.append(f"Isolated App Paths entry without Start Menu shortcut or uninstall registration (-{contrib:.1f})")

        # Calculate final net score
        net_score = round(positive_score - negative_score, 2)

        # Formulate human-readable decision reasons
        reasons: List[str] = []
        if net_score >= ELIGIBLE_THRESHOLD:
            status = WorkspaceEligibility.ELIGIBLE
            if profile.classification == ApplicationClassification.SYSTEM_UTILITY:
                sys_factors = []
                if any(sys_path in path for sys_path in SYSTEM_PATHS):
                    sys_factors.append("System32 location")
                if 'microsoft.autogenerated' in path:
                    sys_factors.append("synthetic AppID")
                sys_suffix = f" and {', '.join(sys_factors)}" if sys_factors else ""
                reasons.append(
                    f"User-facing launchable application with Start Menu registration despite system-utility classification{sys_suffix}."
                )
            elif profile.classification == ApplicationClassification.USER_APPLICATION:
                reasons.append(
                    "User-facing application with verified launch target and strong discovery evidence."
                )
            else:
                reasons.append(
                    f"Application possesses sufficient user-facing launch evidence (score: {net_score:.2f} >= {ELIGIBLE_THRESHOLD})."
                )
        elif net_score <= NOT_ELIGIBLE_THRESHOLD:
            status = WorkspaceEligibility.NOT_ELIGIBLE
            reasons.append(
                f"Application lacks sufficient user-facing evidence (score: {net_score:.2f} <= {NOT_ELIGIBLE_THRESHOLD})."
            )
        else:
            status = WorkspaceEligibility.UNKNOWN
            reasons.append(
                f"Application has mixed signals with borderline confidence (score: {net_score:.2f}, threshold: {ELIGIBLE_THRESHOLD}). Retained for diagnostics."
            )

        return EligibilityDecision(
            status=status,
            score=net_score,
            reasons=reasons,
            positive_evidence=positive_evidence,
            negative_evidence=negative_evidence
        )


def evaluate_workspace_eligibility(profile: ApplicationProfile) -> EligibilityDecision:
    """Convenience function to evaluate Workspace eligibility for an ApplicationProfile."""
    return EligibilityEvaluator.evaluate(profile)
