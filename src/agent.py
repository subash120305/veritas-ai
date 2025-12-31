"""
Meta-Cognitive Neuro-Symbolic Agent

Main orchestrator that combines:
- Neural Module (LLM reasoning)
- Symbolic Module (Logic-based verification)
- Meta-Cognitive Module (Self-monitoring and correction)

This is the main entry point for the agent.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from loguru import logger
import sys

# Configure logging
logger.remove()
logger.add(sys.stderr, level="INFO", format="<level>{level: <8}</level> | <cyan>{message}</cyan>")

# Import modules
from .neural import NeuralModule, LLMResponse
from .symbolic import SymbolicModule, VerificationResult
from .metacognitive import (
    UncertaintyEstimator,
    ErrorClassifier,
    ErrorType,
    SelfCorrectionEngine,
)
from .utils import Config


@dataclass
class AgentResponse:
    """Complete response from the Meta-Cognitive Agent."""
    answer: str
    confidence: float
    corrections_made: int
    reasoning_trace: Dict[str, Any]
    verified_claims: List[str]
    error_detected: Optional[str]
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __str__(self) -> str:
        return (f"AgentResponse(\n"
                f"  answer='{self.answer[:100]}...'\n"
                f"  confidence={self.confidence:.2f}\n"
                f"  corrections={self.corrections_made}\n"
                f"  error={self.error_detected}\n"
                f")")


class MetaCognitiveAgent:
    """
    Main orchestrator for the Meta-Cognitive Neuro-Symbolic Agent.
    
    Combines neural reasoning, symbolic verification, and meta-cognitive
    monitoring to provide self-correcting AI responses.
    
    Example usage:
        agent = MetaCognitiveAgent()
        response = agent.query("Is Paris larger than London?")
        print(response.answer)
        print(f"Confidence: {response.confidence}")
    """
    
    def __init__(self, 
                 config: Optional[Config] = None,
                 model_name: Optional[str] = None,
                 knowledge_base_path: Optional[str] = None):
        """
        Initialize the Meta-Cognitive Agent.
        
        Args:
            config: Configuration object (optional)
            model_name: Override LLM model name
            knowledge_base_path: Path to custom knowledge base
        """
        self.config = config or Config()
        
        if model_name:
            self.config.llm_model = model_name
        
        logger.info("Initializing Meta-Cognitive Agent...")
        
        # Initialize components
        self.neural = NeuralModule(model_name=self.config.llm_model)
        self.symbolic = SymbolicModule(knowledge_base_path=knowledge_base_path)
        self.uncertainty_estimator = UncertaintyEstimator(
            neural_module=self.neural,
            n_samples=self.config.n_entropy_samples
        )
        self.error_classifier = ErrorClassifier(
            threshold_uncertainty=self.config.uncertainty_threshold
        )
        self.correction_engine = SelfCorrectionEngine(
            neural_module=self.neural,
            symbolic_module=self.symbolic,
            max_iterations=self.config.max_correction_iterations
        )
        
        logger.info("Agent initialized successfully")
    
    def query(self, 
              question: str, 
              enable_correction: bool = None,
              verbose: bool = False) -> AgentResponse:
        """
        Process a query through the full meta-cognitive pipeline.
        
        Args:
            question: The user's question
            enable_correction: Override self-correction setting
            verbose: Print detailed progress
            
        Returns:
            AgentResponse with answer, confidence, and metadata
        """
        if enable_correction is None:
            enable_correction = self.config.enable_self_correction
        
        reasoning_trace = {"stages": []}
        
        if verbose:
            logger.info(f"Processing query: {question}")
        
        # ═══════════════════════════════════════════════════════════════
        # STAGE 1: Neural Response Generation
        # ═══════════════════════════════════════════════════════════════
        logger.debug("Stage 1: Neural Generation")
        
        llm_response = self.neural.generate_response(question)
        
        reasoning_trace["stages"].append({
            "stage": "Neural Generation",
            "output": llm_response.raw_response[:200],
            "claims_extracted": len(llm_response.claims),
            "claims": [str(c) for c in llm_response.claims],
        })
        
        if verbose:
            logger.info(f"Generated response with {len(llm_response.claims)} claims")
        
        # ═══════════════════════════════════════════════════════════════
        # STAGE 2: Symbolic Verification
        # ═══════════════════════════════════════════════════════════════
        logger.debug("Stage 2: Symbolic Verification")
        
        claim_verifications = []
        for claim in llm_response.claims:
            verification = self.symbolic.verify_claim(
                claim.predicate,
                claim.arguments
            )
            claim_verifications.append(verification)
        
        reasoning_trace["stages"].append({
            "stage": "Symbolic Verification",
            "verifications": [
                {
                    "claim": v.claim,
                    "result": v.result.value,
                    "explanation": v.explanation[:100] if v.explanation else "",
                }
                for v in claim_verifications
            ],
        })
        
        if verbose:
            for v in claim_verifications:
                logger.info(f"  {v.claim}: {v.result.value}")
        
        # ═══════════════════════════════════════════════════════════════
        # STAGE 3: Meta-Cognitive Monitoring
        # ═══════════════════════════════════════════════════════════════
        logger.debug("Stage 3: Meta-Cognitive Monitoring")
        
        # 3a. Uncertainty estimation
        uncertainty_result = self.uncertainty_estimator.estimate_from_response(
            llm_response, claim_verifications
        )
        
        # 3b. Consistency checking
        claims_tuples = [(c.predicate, c.arguments) for c in llm_response.claims]
        consistency_issues = self.symbolic.check_consistency(claims_tuples)
        
        # 3c. Error classification
        error_classification = self.error_classifier.classify(
            claim_verifications,
            uncertainty_result,
            consistency_issues
        )
        
        reasoning_trace["stages"].append({
            "stage": "Meta-Cognitive Monitoring",
            "uncertainty": {
                "entropy": uncertainty_result.entropy,
                "confidence": uncertainty_result.confidence,
            },
            "consistency_issues": consistency_issues,
            "error_classification": {
                "type": error_classification.error_type.value,
                "severity": error_classification.severity,
                "action": error_classification.suggested_action.value,
            },
        })
        
        if verbose:
            logger.info(f"Uncertainty: {uncertainty_result.entropy:.2f}")
            logger.info(f"Error type: {error_classification.error_type.value}")
        
        # ═══════════════════════════════════════════════════════════════
        # STAGE 4: Self-Correction (if needed)
        # ═══════════════════════════════════════════════════════════════
        final_response = llm_response.raw_response
        corrections_made = 0
        
        if enable_correction and error_classification.error_type != ErrorType.NONE:
            logger.debug("Stage 4: Self-Correction")
            
            if self.error_classifier.should_correct(error_classification):
                if verbose:
                    logger.info(f"Attempting correction for: {error_classification.error_type.value}")
                
                correction_result = self.correction_engine.correct(
                    question,
                    llm_response.raw_response,
                    error_classification,
                    claim_verifications
                )
                
                final_response = correction_result.corrected_response
                corrections_made = correction_result.iterations
                
                reasoning_trace["stages"].append({
                    "stage": "Self-Correction",
                    "corrections": correction_result.corrections_made,
                    "iterations": corrections_made,
                    "success": correction_result.success,
                })
                
                if verbose:
                    logger.info(f"Corrections made: {corrections_made}")
        
        # ═══════════════════════════════════════════════════════════════
        # Calculate Final Confidence
        # ═══════════════════════════════════════════════════════════════
        final_confidence = self._calculate_confidence(
            uncertainty_result,
            claim_verifications,
            error_classification,
            corrections_made
        )
        
        # Prepare response
        verified_claims = [
            v.claim for v in claim_verifications 
            if v.result == VerificationResult.TRUE
        ]
        
        error_detected = (
            error_classification.error_type.value 
            if error_classification.error_type != ErrorType.NONE 
            else None
        )
        
        return AgentResponse(
            answer=final_response,
            confidence=final_confidence,
            corrections_made=corrections_made,
            reasoning_trace=reasoning_trace,
            verified_claims=verified_claims,
            error_detected=error_detected,
            metadata={
                "model": self.config.llm_model,
                "uncertainty": uncertainty_result.entropy,
                "consistency_issues": len(consistency_issues),
            }
        )
    
    def _calculate_confidence(self, 
                              uncertainty_result,
                              claim_verifications: List,
                              error_classification,
                              corrections_made: int) -> float:
        """Calculate final confidence score."""
        # Base confidence from uncertainty
        base_confidence = uncertainty_result.confidence
        
        # Boost from verified claims
        if claim_verifications:
            verified_ratio = sum(
                1 for v in claim_verifications 
                if v.result == VerificationResult.TRUE
            ) / len(claim_verifications)
            verification_boost = verified_ratio * 0.2
        else:
            verification_boost = 0
        
        # Penalty for errors (reduced if corrected)
        error_penalty = error_classification.severity
        if corrections_made > 0:
            error_penalty *= 0.5  # Reduce penalty if corrected
        
        # Calculate final
        final = base_confidence + verification_boost - (error_penalty * 0.3)
        
        # Clamp to [0, 1]
        return max(0.0, min(1.0, final))
    
    def get_knowledge_base_stats(self) -> Dict[str, int]:
        """Get statistics about the knowledge base."""
        return {
            "total_facts": len(self.symbolic.kb.facts),
            "predicates": len(self.symbolic.kb._fact_index),
            "rules": len(self.symbolic.kb.rules),
        }
    
    def add_fact(self, predicate: str, *arguments):
        """Add a fact to the knowledge base."""
        self.symbolic.kb.add_fact(predicate, *arguments)
        logger.info(f"Added fact: {predicate}({', '.join(str(a) for a in arguments)})")


def create_agent(model: str = None, verbose: bool = True) -> MetaCognitiveAgent:
    """
    Factory function to create a configured agent.
    
    Args:
        model: LLM model name (default: llama3.2:3b)
        verbose: Print initialization info
        
    Returns:
        Configured MetaCognitiveAgent instance
    """
    config = Config()
    if model:
        config.llm_model = model
    
    if verbose:
        print("=" * 60)
        print("🧠 META-COGNITIVE NEURO-SYMBOLIC AGENT")
        print("=" * 60)
        print(f"Model: {config.llm_model}")
        print(f"Self-correction: {'Enabled' if config.enable_self_correction else 'Disabled'}")
        print(f"Uncertainty threshold: {config.uncertainty_threshold}")
        print("=" * 60)
    
    return MetaCognitiveAgent(config=config)


# For direct import
__all__ = ["MetaCognitiveAgent", "AgentResponse", "create_agent", "Config"]
