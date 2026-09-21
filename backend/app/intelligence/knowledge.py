import os
from typing import List, Protocol
from app.domain.application import ApplicationProfile
from app.intelligence.domain import (
    CapabilityEvidence, EvidenceReliability, TargetType, Capability, LaunchStrategy
)

class IKnownApplicationRule(Protocol):
    def evaluate(self, profile: ApplicationProfile) -> List[CapabilityEvidence]:
        """Evaluates an application profile and produces capability evidence."""
        ...

class VSCodeRule:
    def evaluate(self, profile: ApplicationProfile) -> List[CapabilityEvidence]:
        exe_path = profile.identity.executable_path or ""
        exe_lower = exe_path.lower()
        exe_base = os.path.basename(exe_lower)
        app_id = (profile.identity.id or "").lower()

        # Exact basename or known application ID / packaged AUMID
        is_vscode = (
            exe_base in ["code.exe", "cursor.exe", "windsurf.exe"]
            or app_id in ["visual-studio-code", "vscode", "cursor", "windsurf"]
            or "microsoft.visualstudiocode" in exe_lower
        )
        if is_vscode:
            return [
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="TARGET_SUPPORT",
                    value=TargetType.FOLDER.value,
                    reliability=EvidenceReliability.HIGH,
                    weight=1.0,
                    explanation="VS Code and forks natively support opening folder workspaces."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="TARGET_SUPPORT",
                    value=TargetType.PROJECT.value,
                    reliability=EvidenceReliability.HIGH,
                    weight=1.0,
                    explanation="VS Code handles project workspaces."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="TARGET_SUPPORT",
                    value=TargetType.FILE.value,
                    reliability=EvidenceReliability.HIGH,
                    weight=1.0,
                    explanation="VS Code supports opening single files."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="ARCHITECTURE",
                    value="FOLDER_WORKSPACE",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Primary architecture is folder workspace."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="STRATEGY_SUPPORT",
                    value=f"{TargetType.FOLDER.value}:{Capability.OPEN_FOLDER.value}:{LaunchStrategy.PATH_ARGUMENT.value}",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Supports CLI path arguments for folders."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="STRATEGY_SUPPORT",
                    value=f"{TargetType.PROJECT.value}:{Capability.OPEN_PROJECT.value}:{LaunchStrategy.PATH_ARGUMENT.value}",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Supports CLI path arguments for projects."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="STRATEGY_SUPPORT",
                    value=f"{TargetType.FILE.value}:{Capability.OPEN_FILE.value}:{LaunchStrategy.PATH_ARGUMENT.value}",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Supports CLI path arguments for files."
                )
            ]
        return []

class AndroidStudioRule:
    def evaluate(self, profile: ApplicationProfile) -> List[CapabilityEvidence]:
        exe_path = profile.identity.executable_path or ""
        exe_lower = exe_path.lower()
        exe_base = os.path.basename(exe_lower)
        app_id = (profile.identity.id or "").lower()

        is_android_studio = (
            exe_base in ["studio64.exe", "studio.exe"]
            or "android-studio" in app_id
        )
        if is_android_studio:
            return [
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="TARGET_SUPPORT",
                    value=TargetType.PROJECT.value,
                    reliability=EvidenceReliability.HIGH,
                    weight=1.0,
                    explanation="Android Studio natively supports opening projects."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="TARGET_SUPPORT",
                    value=TargetType.FOLDER.value,
                    reliability=EvidenceReliability.HIGH,
                    weight=1.0,
                    explanation="Android Studio natively supports opening folders."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="ARCHITECTURE",
                    value="FOLDER_WORKSPACE",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Primary architecture is folder workspace."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="STRATEGY_SUPPORT",
                    value=f"{TargetType.PROJECT.value}:{Capability.OPEN_PROJECT.value}:{LaunchStrategy.PATH_ARGUMENT.value}",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Supports CLI path arguments for projects."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="STRATEGY_SUPPORT",
                    value=f"{TargetType.FOLDER.value}:{Capability.OPEN_FOLDER.value}:{LaunchStrategy.PATH_ARGUMENT.value}",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Supports CLI path arguments for folders."
                )
            ]
        return []

class ObsidianRule:
    def evaluate(self, profile: ApplicationProfile) -> List[CapabilityEvidence]:
        exe_path = profile.identity.executable_path or ""
        exe_base = os.path.basename(exe_path.lower())
        app_id = (profile.identity.id or "").lower()

        if exe_base == "obsidian.exe" or app_id == "obsidian":
            return [
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="TARGET_SUPPORT",
                    value=TargetType.VAULT.value,
                    reliability=EvidenceReliability.HIGH,
                    weight=1.0,
                    explanation="Obsidian opens knowledge vaults."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="ARCHITECTURE",
                    value="VAULT_KNOWLEDGE",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Primary architecture is knowledge vault."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="STRATEGY_SUPPORT",
                    value=f"{TargetType.VAULT.value}:{Capability.OPEN_VAULT.value}:{LaunchStrategy.URI_PROTOCOL.value}",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Supports obsidian://open?path= protocol."
                )
            ]
        return []

class VirtualBoxRule:
    def evaluate(self, profile: ApplicationProfile) -> List[CapabilityEvidence]:
        exe_path = profile.identity.executable_path or ""
        exe_base = os.path.basename(exe_path.lower())
        app_id = (profile.identity.id or "").lower()

        if exe_base in ["virtualbox.exe", "vboxmanage.exe"] or "virtualbox" in app_id:
            return [
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="TARGET_SUPPORT",
                    value=TargetType.VIRTUAL_MACHINE.value,
                    reliability=EvidenceReliability.HIGH,
                    weight=1.0,
                    explanation="VirtualBox runs virtual machines."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="ARCHITECTURE",
                    value="MANAGED_RESOURCE",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Primary architecture is managed resources."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="STRATEGY_SUPPORT",
                    value=f"{TargetType.VIRTUAL_MACHINE.value}:{Capability.START_MANAGED_RESOURCE.value}:{LaunchStrategy.MANAGED_RESOURCE_COMMAND.value}",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Supports VBoxManage CLI or direct start."
                )
            ]
        return []

class MicrosoftWordRule:
    def evaluate(self, profile: ApplicationProfile) -> List[CapabilityEvidence]:
        exe_path = profile.identity.executable_path or ""
        exe_base = os.path.basename(exe_path.lower())
        app_id = (profile.identity.id or "").lower()

        if exe_base == "winword.exe" or "winword" in app_id or app_id == "microsoft-word":
            return [
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="TARGET_SUPPORT",
                    value=TargetType.FILE.value,
                    reliability=EvidenceReliability.HIGH,
                    weight=1.0,
                    explanation="Word opens documents."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="ARCHITECTURE",
                    value="DOCUMENT_FILE",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Primary architecture is document file."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="STRATEGY_SUPPORT",
                    value=f"{TargetType.FILE.value}:{Capability.OPEN_FILE.value}:{LaunchStrategy.PATH_ARGUMENT.value}",
                    reliability=EvidenceReliability.HIGH,
                    weight=1.0,
                    explanation="Supports opening documents via path argument."
                ),
                # Explicit negative evidence for project support
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="TARGET_SUPPORT",
                    value=TargetType.PROJECT.value,
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=-1.0,
                    explanation="Word does not support project folders."
                )
            ]
        return []

class CalculatorRule:
    def evaluate(self, profile: ApplicationProfile) -> List[CapabilityEvidence]:
        exe_path = profile.identity.executable_path or ""
        exe_lower = exe_path.lower()
        exe_base = os.path.basename(exe_lower)
        app_id = (profile.identity.id or "").lower()

        if exe_base == "calc.exe" or "calculator" in app_id or "calculatorapp" in exe_lower:
            return [
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="ARCHITECTURE",
                    value="APPLICATION_ONLY",
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=1.0,
                    explanation="Calculator operates independently of resources."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="TARGET_SUPPORT",
                    value=TargetType.PROJECT.value,
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=-1.0,
                    explanation="Cannot open projects."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="TARGET_SUPPORT",
                    value=TargetType.FOLDER.value,
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=-1.0,
                    explanation="Cannot open folders."
                ),
                CapabilityEvidence(
                    source="KNOWN_APPLICATION_PROFILE",
                    type="TARGET_SUPPORT",
                    value=TargetType.FILE.value,
                    reliability=EvidenceReliability.VERY_HIGH,
                    weight=-1.0,
                    explanation="Cannot open files."
                )
            ]
        return []

class KnownApplicationManager:
    def __init__(self):
        self.rules: List[IKnownApplicationRule] = [
            VSCodeRule(),
            AndroidStudioRule(),
            ObsidianRule(),
            VirtualBoxRule(),
            MicrosoftWordRule(),
            CalculatorRule()
        ]
        
    def evaluate_all(self, profile: ApplicationProfile) -> List[CapabilityEvidence]:
        all_evidence = []
        for rule in self.rules:
            all_evidence.extend(rule.evaluate(profile))
        return all_evidence
