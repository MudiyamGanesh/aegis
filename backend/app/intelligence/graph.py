import os
from typing import List, Dict, Optional, Tuple, Set
from app.domain.application import ApplicationProfile, ApplicationArchitecture
from app.intelligence.domain import (
    TargetType, Capability, LaunchStrategy, SupportStatus, RelationshipRecord
)

class IndexMap:
    def __init__(self):
        self.applications_by_id: Dict[str, ApplicationProfile] = {}
        self.relationships_by_app_id: Dict[str, List[RelationshipRecord]] = {}
        self.applications_by_target: Dict[TargetType, List[str]] = {}
        self.applications_by_capability: Dict[Capability, List[str]] = {}
        self.applications_by_architecture: Dict[ApplicationArchitecture, List[str]] = {}
        self.applications_by_strategy: Dict[LaunchStrategy, List[str]] = {}

    def clear(self):
        self.applications_by_id.clear()
        self.relationships_by_app_id.clear()
        self.applications_by_target.clear()
        self.applications_by_capability.clear()
        self.applications_by_architecture.clear()
        self.applications_by_strategy.clear()

    def rebuild(self, profiles: List[ApplicationProfile], all_relationships: List[RelationshipRecord]):
        self.clear()

        # Build application indexes
        for profile in profiles:
            app_id = profile.identity.id
            self.applications_by_id[app_id] = profile

            arch = profile.architecture or ApplicationArchitecture.UNKNOWN
            if arch not in self.applications_by_architecture:
                self.applications_by_architecture[arch] = []
            if app_id not in self.applications_by_architecture[arch]:
                self.applications_by_architecture[arch].append(app_id)

            self.relationships_by_app_id[app_id] = []

        # Build relationship indexes (only for registered applications)
        seen_relations: Set[Tuple[str, str, str]] = set()

        for record in all_relationships:
            app_id = record.application_id
            if app_id not in self.applications_by_id:
                continue

            rel_key = (app_id, record.target_type.value, record.capability.value)
            if rel_key in seen_relations:
                continue
            seen_relations.add(rel_key)

            self.relationships_by_app_id[app_id].append(record)

            # Only index targets and capabilities for SUPPORTED status
            if record.support_status == SupportStatus.SUPPORTED:
                if record.target_type not in self.applications_by_target:
                    self.applications_by_target[record.target_type] = []
                if app_id not in self.applications_by_target[record.target_type]:
                    self.applications_by_target[record.target_type].append(app_id)

                if record.capability not in self.applications_by_capability:
                    self.applications_by_capability[record.capability] = []
                if app_id not in self.applications_by_capability[record.capability]:
                    self.applications_by_capability[record.capability].append(app_id)

                if record.strategy not in self.applications_by_strategy:
                    self.applications_by_strategy[record.strategy] = []
                if app_id not in self.applications_by_strategy[record.strategy]:
                    self.applications_by_strategy[record.strategy].append(app_id)


class ApplicationResourceGraph:
    def __init__(self):
        self._profiles: List[ApplicationProfile] = []
        self._relationships: List[RelationshipRecord] = []
        self.indexes = IndexMap()

    def build(self, profiles: List[ApplicationProfile], relationships: List[RelationshipRecord]):
        self._profiles = profiles
        self._relationships = relationships
        self.indexes.rebuild(self._profiles, self._relationships)

    def get_application(self, app_id: str) -> Optional[ApplicationProfile]:
        return self.indexes.applications_by_id.get(app_id)

    def get_relationships_for_app(self, app_id: str) -> List[RelationshipRecord]:
        return self.indexes.relationships_by_app_id.get(app_id, [])

    def get_applications_for_target(self, target: TargetType) -> List[ApplicationProfile]:
        app_ids = self.indexes.applications_by_target.get(target, [])
        return [self.get_application(aid) for aid in app_ids if self.get_application(aid)]


class CandidateRanker:
    @staticmethod
    def rank(candidates: List[Tuple[ApplicationProfile, RelationshipRecord]]) -> List[Tuple[ApplicationProfile, RelationshipRecord]]:
        """
        Ranks compatible candidates deterministically.
        Pre-condition: Candidates must have exact requested target type, capability, and SUPPORTED status.
        Ranking formula:
            score = confidence (from evidence fusion) + architectural affinity bonus
        """
        def score_candidate(item: Tuple[ApplicationProfile, RelationshipRecord]) -> float:
            profile, record = item
            score = record.confidence

            # Architectural affinity bonuses
            if record.target_type == TargetType.FOLDER and profile.architecture == ApplicationArchitecture.FOLDER_WORKSPACE:
                score += 0.5
            elif record.target_type == TargetType.PROJECT and profile.architecture == ApplicationArchitecture.FOLDER_WORKSPACE:
                score += 0.5
            elif record.target_type == TargetType.VAULT and profile.architecture == ApplicationArchitecture.VAULT_KNOWLEDGE:
                score += 0.5
            elif record.target_type == TargetType.FILE and profile.architecture == ApplicationArchitecture.DOCUMENT_FILE:
                score += 0.5
            elif record.target_type == TargetType.VIRTUAL_MACHINE and profile.architecture == ApplicationArchitecture.MANAGED_RESOURCE:
                score += 0.5

            return round(score, 4)

        # Sort descending by score, then alphabetically by display_name for deterministic tie-breaking
        return sorted(candidates, key=lambda x: (score_candidate(x), x[0].identity.display_name.lower()), reverse=True)


class CompatibilityEvaluator:
    def __init__(self, graph: ApplicationResourceGraph):
        self.graph = graph

    def can_handle(self, app_id: str, target: TargetType, requested_capability: Capability) -> Tuple[SupportStatus, float, Optional[LaunchStrategy]]:
        """
        Evaluates whether an application can handle a specific target and capability.
        """
        app = self.graph.get_application(app_id)
        if not app or not app.is_valid:
            return SupportStatus.UNSUPPORTED, -1.0, None

        relationships = self.graph.get_relationships_for_app(app_id)

        # Find matching relationship with exact target and capability
        for record in relationships:
            if record.target_type == target and record.capability == requested_capability:
                return record.support_status, record.confidence, record.strategy

        # If no explicit record, evaluate defaults
        if app.architecture == ApplicationArchitecture.APPLICATION_ONLY:
            return SupportStatus.UNSUPPORTED, -1.0, None

        return SupportStatus.UNKNOWN, 0.0, None

    def find_best_candidates(
        self, target: TargetType, capability: Capability, target_path: Optional[str] = None
    ) -> List[Tuple[ApplicationProfile, RelationshipRecord]]:
        """
        Finds and ranks all applications capable of handling the target and capability.
        CRITICAL: Target type is semantic and exact.
        Generic FILE or FOLDER relationships NEVER satisfy a PROJECT request.
        """
        # 1. Look up apps indexed for this exact target
        app_ids = set(self.graph.indexes.applications_by_target.get(target, []))

        ext: Optional[str] = None
        if target_path:
            ext = os.path.splitext(target_path)[1].lower()

        valid_candidates: List[Tuple[ApplicationProfile, RelationshipRecord]] = []

        for app_id in app_ids:
            app = self.graph.get_application(app_id)
            if not app:
                continue

            rels = self.graph.get_relationships_for_app(app_id)
            for r in rels:
                # Require SUPPORTED status
                if r.support_status != SupportStatus.SUPPORTED:
                    continue

                # Exact target and capability match
                if r.target_type != target or r.capability != capability:
                    continue

                # If target_path extension is provided for FILE queries, check extension support
                if target == TargetType.FILE and ext:
                    has_ext_match = False
                    for ev in r.evidence:
                        ev_ext = (ev.metadata.get("extension") or "").lower()
                        if ev_ext == ext or ev_ext == "*":
                            has_ext_match = True
                            break
                    if not has_ext_match and getattr(app, "file_associations", None):
                        for fa in app.file_associations:
                            if fa.extension.lower() == ext:
                                has_ext_match = True
                                break
                    # If target_path is specified and the app has specific file associations but none match, skip
                    if getattr(app, "file_associations", None) and not has_ext_match:
                        continue

                valid_candidates.append((app, r))
                break

        # Rank valid candidates deterministically
        return CandidateRanker.rank(valid_candidates)
