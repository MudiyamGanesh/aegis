from typing import List, Tuple
from app.intelligence.domain import CapabilityEvidence, SupportStatus

class EvidenceFusionAlgorithm:
    """
    Evaluates evidence to deterministically determine support status and confidence.
    """
    
    # Thresholds for deterministic outcome
    SUPPORTED_THRESHOLD = 0.5
    UNSUPPORTED_THRESHOLD = -0.5

    @classmethod
    def evaluate(cls, evidence_list: List[CapabilityEvidence]) -> Tuple[SupportStatus, float]:
        if not evidence_list:
            return SupportStatus.UNKNOWN, 0.0
            
        score = 0.0
        max_possible_score = 0.0
        
        for evidence in evidence_list:
            # relevance is conceptually part of weight or reliability; 
            # we multiply reliability by weight to represent strong/weak positive/negative evidence.
            contribution = evidence.reliability * evidence.weight
            score += contribution
            
            # Keep track of absolute possible score for confidence normalization
            max_possible_score += (evidence.reliability * abs(evidence.weight))
            
        if max_possible_score == 0:
            return SupportStatus.UNKNOWN, 0.0
            
        # Normalize the confidence between -1.0 and 1.0 based on max possible score
        # Note: If there's only 1 piece of LOW evidence, its score might be 0.1, max 0.1, ratio 1.0. 
        # But we want confidence to also reflect the sheer strength of the evidence.
        # Instead, confidence is simply the sum score clamped, or we can use the sum score directly.
        # The equation in the prompt: relationship_score = Σ(evidence_weight × evidence_reliability × relevance)
        
        confidence = max(-1.0, min(1.0, round(score, 4)))
        
        if confidence >= cls.SUPPORTED_THRESHOLD:
            return SupportStatus.SUPPORTED, confidence
        elif confidence <= cls.UNSUPPORTED_THRESHOLD:
            return SupportStatus.UNSUPPORTED, confidence
        else:
            return SupportStatus.UNKNOWN, confidence
