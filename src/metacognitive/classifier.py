"""
Error Classifier Module

Classifies errors detected in LLM responses into categories:
1. FACTUAL - Wrong facts that contradict knowledge base
2. LOGICAL - Logical inconsistencies within the response
3. UNCERTAIN - High uncertainty suggesting unreliable response
4. INCOMPLETE - Missing information or unable to verify
5. CONTRADICTION - Self-contradictory statements
"""

from dataclasses import dataclass
from typing import List, Optional
from enum import Enum
from loguru import logger


class ErrorType(Enum):
    """Types of errors that can be detected in LLM responses."""
    NONE = "none"
    FACTUAL = "factual"           # Wrong facts (contradicts KB)
    LOGICAL = "logical"           # Logical inconsistency
    UNCERTAIN = "uncertain"       # High uncertainty
    INCOMPLETE = "incomplete"     # Missing information
    CONTRADICTION = "contradiction"  # Self-contradiction


class CorrectionAction(Enum):
    """Actions to take for correction."""
    ACCEPT = "accept"                    # Response is good, no correction needed
    CORRECT_WITH_FACTS = "correct_with_facts"  # Re-generate with KB facts
    REGENERATE = "regenerate"            # Generate new response
    FLAG_FOR_REVIEW = "flag_for_review"  # Mark for human review
    REQUEST_CLARIFICATION = "request_clarification"  # Ask user for more info


@dataclass
class ErrorClassification:
    """Classification result for detected errors."""
    error_type: ErrorType
    severity: float  # 0-1, higher = more severe
    description: str
    affected_claims: List[int]  # Indices of claims with errors
    suggested_action: CorrectionAction
    details: dict = None
    
    def __post_init__(self):
        if self.details is None:
            self.details = {}


class ErrorClassifier:
    """
    Classifies errors in LLM responses based on verification results
    and uncertainty scores.
    """
    
    def __init__(self, 
                 threshold_factual: float = 0.7,
                 threshold_uncertainty: float = 0.5,
                 threshold_inconsistency: float = 0.8):
        """
        Initialize error classifier with thresholds.
        
        Args:
            threshold_factual: Confidence threshold for factual errors
            threshold_uncertainty: Entropy threshold for uncertainty
            threshold_inconsistency: Threshold for inconsistency detection
        """
        self.threshold_factual = threshold_factual
        self.threshold_uncertainty = threshold_uncertainty
        self.threshold_inconsistency = threshold_inconsistency
    
    def classify(self,
                 claim_verifications: List,
                 uncertainty_result,
                 consistency_issues: List[str]) -> ErrorClassification:
        """
        Classify the type and severity of errors in a response.
        
        Args:
            claim_verifications: List of ClaimVerification results
            uncertainty_result: UncertaintyResult from estimator
            consistency_issues: List of consistency problems found
            
        Returns:
            ErrorClassification with type, severity, and suggested action
        """
        
        # Count different verification results
        true_count = sum(1 for v in claim_verifications 
                        if v.result.value == "true")
        false_count = sum(1 for v in claim_verifications 
                         if v.result.value == "false")
        unknown_count = sum(1 for v in claim_verifications 
                          if v.result.value == "unknown")
        total = len(claim_verifications)
        
        # Get indices of false claims
        false_indices = [i for i, v in enumerate(claim_verifications) 
                        if v.result.value == "false"]
        unknown_indices = [i for i, v in enumerate(claim_verifications)
                         if v.result.value == "unknown"]
        
        # Get uncertainty score
        uncertainty = uncertainty_result.entropy if uncertainty_result else 0.3
        
        logger.debug(f"Classification inputs: true={true_count}, false={false_count}, "
                    f"unknown={unknown_count}, uncertainty={uncertainty:.2f}, "
                    f"consistency_issues={len(consistency_issues)}")
        
        # Priority 1: Check for factual errors (most critical)
        if false_count > 0:
            severity = min(1.0, false_count / max(total, 1) + 0.3)
            
            return ErrorClassification(
                error_type=ErrorType.FACTUAL,
                severity=severity,
                description=f"Response contains {false_count} factually incorrect claim(s)",
                affected_claims=false_indices,
                suggested_action=CorrectionAction.CORRECT_WITH_FACTS,
                details={
                    "false_count": false_count,
                    "total_claims": total,
                    "false_claim_indices": false_indices,
                }
            )
        
        # Priority 2: Check for logical inconsistencies
        if consistency_issues:
            return ErrorClassification(
                error_type=ErrorType.LOGICAL,
                severity=0.8,
                description=f"Logical inconsistencies detected: {len(consistency_issues)}",
                affected_claims=[],
                suggested_action=CorrectionAction.REGENERATE,
                details={
                    "issues": consistency_issues,
                }
            )
        
        # Priority 3: Check for high uncertainty
        if uncertainty > self.threshold_uncertainty:
            return ErrorClassification(
                error_type=ErrorType.UNCERTAIN,
                severity=uncertainty,
                description="Model shows high uncertainty about response",
                affected_claims=[],
                suggested_action=CorrectionAction.FLAG_FOR_REVIEW,
                details={
                    "uncertainty_score": uncertainty,
                    "threshold": self.threshold_uncertainty,
                }
            )
        
        # Priority 4: Check for incomplete verification
        if total > 0 and unknown_count == total:
            return ErrorClassification(
                error_type=ErrorType.INCOMPLETE,
                severity=0.5,
                description="Cannot verify any claims - outside knowledge base",
                affected_claims=unknown_indices,
                suggested_action=CorrectionAction.FLAG_FOR_REVIEW,
                details={
                    "unknown_count": unknown_count,
                    "total_claims": total,
                }
            )
        
        # No errors detected
        verified_ratio = true_count / max(total, 1) if total > 0 else 0.5
        confidence = (1 - uncertainty) * (0.5 + 0.5 * verified_ratio)
        
        return ErrorClassification(
            error_type=ErrorType.NONE,
            severity=0.0,
            description="No errors detected",
            affected_claims=[],
            suggested_action=CorrectionAction.ACCEPT,
            details={
                "verified_claims": true_count,
                "total_claims": total,
                "confidence": confidence,
            }
        )
    
    def should_correct(self, classification: ErrorClassification) -> bool:
        """Determine if correction should be attempted."""
        correctable_types = {ErrorType.FACTUAL, ErrorType.LOGICAL}
        return (
            classification.error_type in correctable_types and
            classification.severity > 0.3
        )
    
    def get_severity_description(self, severity: float) -> str:
        """Get human-readable severity description."""
        if severity < 0.3:
            return "low"
        elif severity < 0.6:
            return "medium"
        elif severity < 0.8:
            return "high"
        else:
            return "critical"


# Testing
if __name__ == "__main__":
    from dataclasses import dataclass
    
    @dataclass
    class MockVerification:
        result: type
        
    @dataclass 
    class MockResult:
        value: str
    
    @dataclass
    class MockUncertainty:
        entropy: float
    
    classifier = ErrorClassifier()
    
    # Test 1: Good response
    print("Test 1: Good response")
    verifications = [
        MockVerification(result=MockResult(value="true")),
        MockVerification(result=MockResult(value="true")),
    ]
    uncertainty = MockUncertainty(entropy=0.2)
    
    result = classifier.classify(verifications, uncertainty, [])
    print(f"  Type: {result.error_type.value}")
    print(f"  Action: {result.suggested_action.value}")
    
    # Test 2: Factual error
    print("\nTest 2: Factual error")
    verifications = [
        MockVerification(result=MockResult(value="false")),
        MockVerification(result=MockResult(value="true")),
    ]
    
    result = classifier.classify(verifications, uncertainty, [])
    print(f"  Type: {result.error_type.value}")
    print(f"  Severity: {result.severity:.2f}")
    print(f"  Action: {result.suggested_action.value}")
    
    # Test 3: High uncertainty
    print("\nTest 3: High uncertainty")
    verifications = [
        MockVerification(result=MockResult(value="unknown")),
    ]
    uncertainty = MockUncertainty(entropy=0.7)
    
    result = classifier.classify(verifications, uncertainty, [])
    print(f"  Type: {result.error_type.value}")
    print(f"  Action: {result.suggested_action.value}")
