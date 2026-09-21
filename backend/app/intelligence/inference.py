from typing import List, Optional, Tuple, Dict, Set
from app.domain.application import ApplicationProfile, ApplicationArchitecture, ApplicationClassification
from app.intelligence.domain import (
    TargetType, Capability, LaunchStrategy, SupportStatus, CapabilityEvidence, EvidenceReliability, RelationshipRecord
)
from app.intelligence.evidence import EvidenceFusionAlgorithm
from app.intelligence.knowledge import KnownApplicationManager

class InferenceEngine:
    def __init__(self):
        self.knowledge_manager = KnownApplicationManager()

    def _extract_os_evidence(self, profile: ApplicationProfile) -> List[CapabilityEvidence]:
        """
        Maps Step 1 structured Windows evidence (FileAssociationEvidence, FolderHandlerEvidence)
        and raw discovery evidence into capability evidence without information loss.
        """
        os_evidence: List[CapabilityEvidence] = []
        has_folder_evidence = False
        has_file_evidence = False

        # 1. Consume Step 1 structured FileAssociationEvidence
        for fa in getattr(profile, "file_associations", []):
            has_file_evidence = True
            app_id = fa.application_id or profile.identity.id
            cmd = fa.command or ""
            metadata = {
                "extension": fa.extension,
                "progid": fa.prog_id,
                "command": fa.command,
                "executable": fa.executable,
                "source_registry": fa.source,
                "shell_verb": fa.verb,
                "application_id": app_id
            }
            # Target support evidence
            os_evidence.append(CapabilityEvidence(
                source=fa.source or "OS_REGISTRY",
                type="TARGET_SUPPORT",
                value=TargetType.FILE.value,
                reliability=EvidenceReliability(fa.reliability),
                weight=1.0,
                explanation=f"File association found for {fa.extension}" + (f" ({fa.prog_id})" if fa.prog_id else ""),
                metadata=metadata
            ))
            # Launch strategy evidence
            os_evidence.append(CapabilityEvidence(
                source=fa.source or "OS_REGISTRY",
                type="STRATEGY_SUPPORT",
                value=f"{TargetType.FILE.value}:{Capability.OPEN_FILE.value}:{LaunchStrategy.FILE_ASSOCIATION.value}",
                reliability=EvidenceReliability(fa.reliability),
                weight=1.0,
                explanation="Shell association supports opening via file association.",
                metadata=metadata
            ))
            if "%1" in cmd or "%*" in cmd or "%L" in cmd:
                os_evidence.append(CapabilityEvidence(
                    source=fa.source or "OS_REGISTRY",
                    type="STRATEGY_SUPPORT",
                    value=f"{TargetType.FILE.value}:{Capability.OPEN_FILE.value}:{LaunchStrategy.PATH_ARGUMENT.value}",
                    reliability=EvidenceReliability(fa.reliability),
                    weight=1.0,
                    explanation="File association command contains path argument template.",
                    metadata=metadata
                ))
            if fa.verb and fa.verb.lower() != "open":
                os_evidence.append(CapabilityEvidence(
                    source=fa.source or "OS_REGISTRY",
                    type="STRATEGY_SUPPORT",
                    value=f"{TargetType.FILE.value}:{Capability.OPEN_FILE.value}:{LaunchStrategy.SHELL_VERB.value}",
                    reliability=EvidenceReliability(fa.reliability),
                    weight=1.0,
                    explanation=f"File association uses shell verb {fa.verb}.",
                    metadata=metadata
                ))

        # 2. Consume Step 1 structured FolderHandlerEvidence
        for fh in getattr(profile, "folder_handlers", []):
            has_folder_evidence = True
            app_id = fh.application_id or profile.identity.id
            cmd = fh.command or ""
            metadata = {
                "command": fh.command,
                "executable": fh.executable,
                "source_registry": fh.source,
                "shell_verb": fh.verb,
                "application_id": app_id
            }
            # Target support evidence
            os_evidence.append(CapabilityEvidence(
                source=fh.source or "OS_REGISTRY",
                type="TARGET_SUPPORT",
                value=TargetType.FOLDER.value,
                reliability=EvidenceReliability(fh.reliability),
                weight=1.0,
                explanation=f"Folder shell handler found ({fh.verb})",
                metadata=metadata
            ))
            # Strategy: Shell verb
            os_evidence.append(CapabilityEvidence(
                source=fh.source or "OS_REGISTRY",
                type="STRATEGY_SUPPORT",
                value=f"{TargetType.FOLDER.value}:{Capability.OPEN_FOLDER.value}:{LaunchStrategy.SHELL_VERB.value}",
                reliability=EvidenceReliability(fh.reliability),
                weight=1.0,
                explanation=f"Folder handler registered under verb {fh.verb}.",
                metadata=metadata
            ))
            if "%1" in cmd or "%V" in cmd or "%v." in cmd or "%*" in cmd:
                os_evidence.append(CapabilityEvidence(
                    source=fh.source or "OS_REGISTRY",
                    type="STRATEGY_SUPPORT",
                    value=f"{TargetType.FOLDER.value}:{Capability.OPEN_FOLDER.value}:{LaunchStrategy.PATH_ARGUMENT.value}",
                    reliability=EvidenceReliability(fh.reliability),
                    weight=1.0,
                    explanation="Folder handler command contains folder path template.",
                    metadata=metadata
                ))

        # 3. Consume raw os_evidence if present
        for ev in getattr(profile, "os_evidence", []):
            if ev.value == TargetType.FOLDER.value:
                has_folder_evidence = True
            if ev.value == TargetType.FILE.value:
                has_file_evidence = True

            ce = CapabilityEvidence(
                source=ev.source,
                type=ev.type,
                value=ev.value,
                reliability=EvidenceReliability(ev.reliability),
                weight=1.0,
                explanation=ev.explanation,
                metadata=ev.metadata
            )
            os_evidence.append(ce)

            if ev.type == "TARGET_SUPPORT" and ev.value in [TargetType.FILE.value, TargetType.FOLDER.value]:
                cap_val = Capability.OPEN_FILE.value if ev.value == TargetType.FILE.value else Capability.OPEN_FOLDER.value
                os_evidence.append(CapabilityEvidence(
                    source=ev.source,
                    type="STRATEGY_SUPPORT",
                    value=f"{ev.value}:{cap_val}:{LaunchStrategy.PATH_ARGUMENT.value}",
                    reliability=EvidenceReliability(ev.reliability),
                    weight=1.0,
                    explanation="OS association implies path argument capability.",
                    metadata=ev.metadata
                ))

        # 4. Backward compatibility shims (legacy CapabilityProfile flags)
        if not has_folder_evidence and getattr(profile.capabilities, "open_folder", None) == "SUPPORTED":
            os_evidence.append(CapabilityEvidence(
                source="OS_REGISTRY_HEURISTIC",
                type="TARGET_SUPPORT",
                value=TargetType.FOLDER.value,
                reliability=EvidenceReliability.MEDIUM,
                weight=1.0,
                explanation="Legacy capability shim indicates folder support."
            ))
            os_evidence.append(CapabilityEvidence(
                source="OS_REGISTRY_HEURISTIC",
                type="STRATEGY_SUPPORT",
                value=f"{TargetType.FOLDER.value}:{Capability.OPEN_FOLDER.value}:{LaunchStrategy.PATH_ARGUMENT.value}",
                reliability=EvidenceReliability.MEDIUM,
                weight=1.0,
                explanation="Legacy folder capability implies path argument."
            ))

        if not has_file_evidence and getattr(profile.capabilities, "open_file", None) == "SUPPORTED":
            os_evidence.append(CapabilityEvidence(
                source="OS_REGISTRY_HEURISTIC",
                type="TARGET_SUPPORT",
                value=TargetType.FILE.value,
                reliability=EvidenceReliability.MEDIUM,
                weight=1.0,
                explanation="Legacy capability shim indicates file support."
            ))
            os_evidence.append(CapabilityEvidence(
                source="OS_REGISTRY_HEURISTIC",
                type="STRATEGY_SUPPORT",
                value=f"{TargetType.FILE.value}:{Capability.OPEN_FILE.value}:{LaunchStrategy.PATH_ARGUMENT.value}",
                reliability=EvidenceReliability.MEDIUM,
                weight=1.0,
                explanation="Legacy file capability implies path argument."
            ))

        if getattr(profile.capabilities, "open_url", "UNKNOWN") == "SUPPORTED":
            os_evidence.append(CapabilityEvidence(
                source="OS_REGISTRY",
                type="TARGET_SUPPORT",
                value=TargetType.URL.value,
                reliability=EvidenceReliability.MEDIUM,
                weight=1.0,
                explanation="URL protocol handler found."
            ))
            os_evidence.append(CapabilityEvidence(
                source="OS_REGISTRY",
                type="STRATEGY_SUPPORT",
                value=f"{TargetType.URL.value}:{Capability.OPEN_URL.value}:{LaunchStrategy.URI_PROTOCOL.value}",
                reliability=EvidenceReliability.MEDIUM,
                weight=1.0,
                explanation="URL handler implies URI protocol strategy."
            ))

        # 5. Base APPLICATION launch support for any valid application profile
        if profile.is_valid:
            os_evidence.append(CapabilityEvidence(
                source="APPLICATION_IDENTITY",
                type="TARGET_SUPPORT",
                value=TargetType.APPLICATION.value,
                reliability=EvidenceReliability.VERY_HIGH,
                weight=1.0,
                explanation=f"{profile.identity.display_name} is a discovered desktop application."
            ))
            os_evidence.append(CapabilityEvidence(
                source="APPLICATION_IDENTITY",
                type="STRATEGY_SUPPORT",
                value=f"{TargetType.APPLICATION.value}:{Capability.LAUNCH_APPLICATION.value}:{LaunchStrategy.CLI_COMMAND.value}",
                reliability=EvidenceReliability.VERY_HIGH,
                weight=1.0,
                explanation="Applications support process launch execution."
            ))

        return os_evidence

    def infer_architecture(self, profile: ApplicationProfile, evidence: List[CapabilityEvidence]) -> ApplicationArchitecture:
        arch_evidence = [e for e in evidence if e.type == "ARCHITECTURE"]
        if not arch_evidence:
            if profile.classification == ApplicationClassification.SYSTEM_UTILITY:
                return ApplicationArchitecture.APPLICATION_ONLY
            return ApplicationArchitecture.UNKNOWN

        # Group by architecture value
        scores: Dict[str, float] = {}
        for ev in arch_evidence:
            score = ev.weight * ev.reliability
            scores[ev.value] = scores.get(ev.value, 0.0) + score

        if not scores:
            return ApplicationArchitecture.UNKNOWN

        best_arch_val = max(scores.items(), key=lambda x: x[1])

        if best_arch_val[1] < EvidenceFusionAlgorithm.SUPPORTED_THRESHOLD:
            return ApplicationArchitecture.UNKNOWN

        try:
            return ApplicationArchitecture(best_arch_val[0])
        except ValueError:
            return ApplicationArchitecture.UNKNOWN

    def infer_targets(self, profile: ApplicationProfile, evidence: List[CapabilityEvidence]) -> Dict[TargetType, Tuple[SupportStatus, float]]:
        target_evidence = [e for e in evidence if e.type == "TARGET_SUPPORT"]

        results = {}
        for target_type in TargetType:
            if target_type == TargetType.UNKNOWN:
                continue

            specific_evidence = [e for e in target_evidence if e.value == target_type.value]
            status, conf = EvidenceFusionAlgorithm.evaluate(specific_evidence)

            # If it's an APPLICATION_ONLY architecture, explicitly reject semantic targets if there's no strong evidence
            if status == SupportStatus.UNKNOWN and profile.architecture == ApplicationArchitecture.APPLICATION_ONLY:
                if target_type in [TargetType.PROJECT, TargetType.FOLDER, TargetType.FILE]:
                    status = SupportStatus.UNSUPPORTED
                    conf = -1.0

            results[target_type] = (status, conf)

        return results

    def infer_strategies(self, evidence: List[CapabilityEvidence], target: TargetType, capability: Capability) -> Dict[LaunchStrategy, Tuple[SupportStatus, float]]:
        strategy_evidence = [e for e in evidence if e.type == "STRATEGY_SUPPORT"]
        prefix = f"{target.value}:{capability.value}:"

        results = {}
        for strategy in LaunchStrategy:
            if strategy == LaunchStrategy.UNKNOWN:
                continue

            specific_val = prefix + strategy.value
            specific_evidence = [e for e in strategy_evidence if e.value == specific_val]
            status, conf = EvidenceFusionAlgorithm.evaluate(specific_evidence)
            results[strategy] = (status, conf)

        return results

    def _determine_capability_for_target(self, target: TargetType) -> Capability:
        mapping = {
            TargetType.APPLICATION: Capability.LAUNCH_APPLICATION,
            TargetType.FOLDER: Capability.OPEN_FOLDER,
            TargetType.FILE: Capability.OPEN_FILE,
            TargetType.PROJECT: Capability.OPEN_PROJECT,
            TargetType.VAULT: Capability.OPEN_VAULT,
            TargetType.URL: Capability.OPEN_URL,
            TargetType.VIRTUAL_MACHINE: Capability.START_MANAGED_RESOURCE
        }
        return mapping.get(target, Capability.UNKNOWN)

    def generate_relationships(self, profile: ApplicationProfile) -> List[RelationshipRecord]:
        """
        Main entry point. Takes an ApplicationProfile and produces deterministic capability records.
        """
        # 1. Gather all evidence
        knowledge_evidence = self.knowledge_manager.evaluate_all(profile)
        os_evidence = self._extract_os_evidence(profile)
        all_evidence = knowledge_evidence + os_evidence

        # 2. Infer architecture
        inferred_arch = self.infer_architecture(profile, all_evidence)
        profile.architecture = inferred_arch

        # 3. Infer target support
        target_inferences = self.infer_targets(profile, all_evidence)

        # 4. Generate records for supported targets
        records = []
        for target_type, (status, conf) in target_inferences.items():
            if status == SupportStatus.SUPPORTED:
                # 5. Infer capability mapping
                capability = self._determine_capability_for_target(target_type)

                # 6. Infer strategies for this target + capability
                strategy_inferences = self.infer_strategies(all_evidence, target_type, capability)

                # Pick the best supported strategy
                best_strategy = LaunchStrategy.UNKNOWN
                best_strategy_conf = -1.0

                for strat, (strat_status, strat_conf) in strategy_inferences.items():
                    if strat_status == SupportStatus.SUPPORTED and strat_conf > best_strategy_conf:
                        best_strategy = strat
                        best_strategy_conf = strat_conf

                # Filter supporting evidence for this relationship
                rel_evidence = [
                    e for e in all_evidence
                    if (e.type == "TARGET_SUPPORT" and e.value == target_type.value)
                    or (e.type == "STRATEGY_SUPPORT" and f"{target_type.value}:{capability.value}:" in e.value)
                ]

                records.append(
                    RelationshipRecord(
                        application_id=profile.identity.id,
                        target_type=target_type,
                        capability=capability,
                        strategy=best_strategy,
                        support_status=SupportStatus.SUPPORTED,
                        confidence=conf,
                        evidence=rel_evidence
                    )
                )

        return records
