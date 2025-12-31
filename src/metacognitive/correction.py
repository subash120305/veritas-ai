"""
Self-Correction Engine

Orchestrates the correction of detected errors by:
1. Generating correction strategies based on error type
2. Re-prompting the LLM with constraints from the knowledge base
3. Verifying corrected responses
4. Tracking correction attempts and success
"""

from dataclasses import dataclass, field
from typing import List, Optional
from loguru import logger

from .classifier import ErrorClassification, ErrorType, CorrectionAction


@dataclass
class CorrectionResult:
    """Result of a correction attempt."""
    original_response: str
    corrected_response: str
    corrections_made: List[str]
    iterations: int
    success: bool
    final_confidence: float
    error_type_fixed: Optional[ErrorType]
    details: dict = field(default_factory=dict)


class SelfCorrectionEngine:
    """
    Engine for self-correcting LLM responses based on detected errors.
    
    Uses the symbolic knowledge base to provide constraints for correction.
    """
    
    def __init__(self, 
                 neural_module,
                 symbolic_module,
                 max_iterations: int = 3):
        """
        Initialize the correction engine.
        
        Args:
            neural_module: NeuralModule for regenerating responses
            symbolic_module: SymbolicModule for fact verification
            max_iterations: Maximum correction attempts
        """
        self.neural = neural_module
        self.symbolic = symbolic_module
        self.max_iterations = max_iterations
    
    def correct(self,
                query: str,
                original_response: str,
                error_classification: ErrorClassification,
                claim_verifications: List) -> CorrectionResult:
        """
        Attempt to correct the response based on detected errors.
        
        Args:
            query: Original user query
            original_response: The response to correct
            error_classification: Classification of the error
            claim_verifications: List of claim verifications
            
        Returns:
            CorrectionResult with corrected response and metadata
        """
        if error_classification.suggested_action == CorrectionAction.ACCEPT:
            logger.info("No correction needed - response accepted")
            return CorrectionResult(
                original_response=original_response,
                corrected_response=original_response,
                corrections_made=[],
                iterations=0,
                success=True,
                final_confidence=1.0,
                error_type_fixed=None
            )
        
        corrections_made = []
        current_response = original_response
        current_error = error_classification
        
        logger.info(f"Starting correction for error type: {current_error.error_type.value}")
        
        for iteration in range(self.max_iterations):
            logger.debug(f"Correction iteration {iteration + 1}/{self.max_iterations}")
            
            # Choose correction strategy based on error type
            if current_error.suggested_action == CorrectionAction.CORRECT_WITH_FACTS:
                current_response = self._correct_with_facts(
                    query, current_response, claim_verifications
                )
                corrections_made.append(
                    f"Iteration {iteration + 1}: Corrected factual errors using KB"
                )
            
            elif current_error.suggested_action == CorrectionAction.REGENERATE:
                current_response = self._regenerate_constrained(
                    query, claim_verifications
                )
                corrections_made.append(
                    f"Iteration {iteration + 1}: Regenerated with logical constraints"
                )
            
            else:
                # Cannot automatically correct (FLAG_FOR_REVIEW, REQUEST_CLARIFICATION)
                logger.info(f"Cannot auto-correct: {current_error.suggested_action.value}")
                break
            
            # Verify the corrected response
            is_fixed, new_error = self._verify_correction(query, current_response)
            
            if is_fixed:
                logger.info("Correction successful!")
                return CorrectionResult(
                    original_response=original_response,
                    corrected_response=current_response,
                    corrections_made=corrections_made,
                    iterations=iteration + 1,
                    success=True,
                    final_confidence=0.9,
                    error_type_fixed=error_classification.error_type
                )
            
            current_error = new_error
        
        # Max iterations reached
        logger.warning(f"Correction incomplete after {self.max_iterations} iterations")
        
        return CorrectionResult(
            original_response=original_response,
            corrected_response=current_response,
            corrections_made=corrections_made,
            iterations=self.max_iterations,
            success=False,
            final_confidence=0.5,
            error_type_fixed=None,
            details={"reason": "Max iterations reached"}
        )
    
    def _correct_with_facts(self,
                            query: str,
                            response: str,
                            claim_verifications: List) -> str:
        """
        Correct response by providing KB facts as constraints.
        """
        # Gather correct facts from KB
        constraints = []
        
        for verification in claim_verifications:
            if verification.result.value == "false" and verification.correct_value:
                constraints.append(verification.correct_value)
            elif verification.result.value == "true":
                # Include verified true claims as constraints
                constraints.append(f"{verification.claim} is verified as true")
        
        # Get related facts from KB
        # Extract entities from query
        query_words = query.lower().split()
        for word in query_words:
            related_facts = self.symbolic.get_related_facts(word)
            for fact in related_facts[:3]:  # Limit to avoid overloading
                fact_str = f"{fact.predicate}({', '.join(fact.arguments)})"
                if fact_str not in constraints:
                    constraints.append(f"Known fact: {fact_str}")
        
        if not constraints:
            logger.warning("No constraints available for correction")
            return response
        
        # Generate corrected response with constraints
        logger.debug(f"Correcting with {len(constraints)} constraints")
        
        corrected = self.neural.generate_with_constraints(query, constraints)
        return corrected.raw_response
    
    def _regenerate_constrained(self,
                                 query: str,
                                 claim_verifications: List) -> str:
        """
        Regenerate response with logical constraints.
        """
        # Gather verified facts
        verified_facts = []
        for verification in claim_verifications:
            if verification.result.value == "true":
                verified_facts.append(verification.claim)
        
        constraints = [
            "Ensure logical consistency in your response.",
            "Do not contradict yourself.",
        ]
        
        if verified_facts:
            constraints.append(f"The following facts are verified: {', '.join(verified_facts)}")
        
        # Regenerate
        corrected = self.neural.generate_with_constraints(query, constraints)
        return corrected.raw_response
    
    def _verify_correction(self, query: str, response: str) -> tuple:
        """
        Verify if the correction fixed the issues.
        
        Returns (is_fixed: bool, new_error_classification)
        """
        from .classifier import ErrorClassifier
        from .uncertainty import UncertaintyEstimator
        
        # Re-extract claims from corrected response
        new_response = self.neural.generate_response(query)
        
        # Create a simple mock response object
        mock_response = type('Response', (), {
            'raw_response': response,
            'claims': new_response.claims
        })()
        
        # Verify new claims
        new_verifications = []
        for claim in new_response.claims:
            verification = self.symbolic.verify_claim(
                claim.predicate,
                claim.arguments
            )
            new_verifications.append(verification)
        
        # Check for errors
        false_count = sum(1 for v in new_verifications if v.result.value == "false")
        
        if false_count == 0:
            # No factual errors - consider it fixed
            return True, None
        
        # Still has errors - classify them
        classifier = ErrorClassifier()
        uncertainty = UncertaintyEstimator().estimate_from_response(
            mock_response, new_verifications
        )
        
        consistency_issues = self.symbolic.check_consistency([
            (c.predicate, c.arguments) for c in new_response.claims
        ])
        
        new_error = classifier.classify(new_verifications, uncertainty, consistency_issues)
        
        return False, new_error


# Testing
if __name__ == "__main__":
    print("Self-correction engine module loaded successfully")
    print("Use with NeuralModule and SymbolicModule for full functionality")
