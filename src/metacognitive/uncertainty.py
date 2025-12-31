"""
Uncertainty Estimation Module

Estimates uncertainty in LLM responses using:
1. Semantic entropy (via multiple samples)
2. Claim-level confidence aggregation
3. Verification-based confidence adjustment
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
import numpy as np
from loguru import logger


@dataclass
class UncertaintyResult:
    """Result of uncertainty estimation."""
    entropy: float              # Semantic entropy (0-1, higher = more uncertain)
    confidence: float           # Overall confidence (1 - entropy)
    num_samples: int           # Number of samples used
    num_unique_answers: int    # Number of distinct answer clusters
    dominant_answer: str       # Most common answer pattern
    details: Dict              # Additional details


class UncertaintyEstimator:
    """
    Estimates uncertainty in LLM responses using semantic entropy.
    
    Key insight: If the model gives different answers when asked
    the same question multiple times, it's uncertain.
    
    Since sampling multiple times from Ollama can be slow, we also
    provide faster heuristic-based uncertainty estimation.
    """
    
    def __init__(self, neural_module=None, n_samples: int = 3):
        """
        Initialize uncertainty estimator.
        
        Args:
            neural_module: NeuralModule instance for sampling
            n_samples: Number of samples for semantic entropy
        """
        self.neural_module = neural_module
        self.n_samples = n_samples
    
    def estimate_from_response(self, response, claims_verified: List) -> UncertaintyResult:
        """
        Estimate uncertainty from a single response and its verified claims.
        
        This is a fast heuristic that doesn't require multiple LLM calls.
        """
        # Base uncertainty from response length and specificity
        response_text = response.raw_response if hasattr(response, 'raw_response') else str(response)
        
        # Heuristic 1: Hedging language increases uncertainty
        hedge_words = [
            "might", "maybe", "perhaps", "possibly", "probably",
            "could be", "i think", "i believe", "not sure",
            "approximately", "around", "about", "roughly",
            "it seems", "appears to"
        ]
        
        response_lower = response_text.lower()
        hedge_count = sum(1 for word in hedge_words if word in response_lower)
        hedge_uncertainty = min(0.3, hedge_count * 0.05)
        
        # Heuristic 2: Very short or very long responses can indicate uncertainty
        word_count = len(response_text.split())
        if word_count < 10:
            length_uncertainty = 0.2  # Too short, might be avoiding
        elif word_count > 200:
            length_uncertainty = 0.1  # Too long, might be padding
        else:
            length_uncertainty = 0.0
        
        # Heuristic 3: Verification results
        if claims_verified:
            true_count = sum(1 for v in claims_verified if v.result.value == "true")
            false_count = sum(1 for v in claims_verified if v.result.value == "false")
            unknown_count = sum(1 for v in claims_verified if v.result.value == "unknown")
            total = len(claims_verified)
            
            # False claims strongly increase uncertainty
            verification_uncertainty = (false_count * 0.3 + unknown_count * 0.1) / max(total, 1)
        else:
            verification_uncertainty = 0.2  # No claims = uncertain
        
        # Heuristic 4: Number of claims
        num_claims = len(response.claims) if hasattr(response, 'claims') else 0
        if num_claims == 0:
            claim_uncertainty = 0.15
        else:
            claim_uncertainty = 0.0
        
        # Combine uncertainties
        total_uncertainty = min(1.0, 
            hedge_uncertainty + 
            length_uncertainty + 
            verification_uncertainty + 
            claim_uncertainty
        )
        
        return UncertaintyResult(
            entropy=total_uncertainty,
            confidence=1.0 - total_uncertainty,
            num_samples=1,
            num_unique_answers=1,
            dominant_answer=response_text[:100] + "..." if len(response_text) > 100 else response_text,
            details={
                "hedge_uncertainty": hedge_uncertainty,
                "length_uncertainty": length_uncertainty,
                "verification_uncertainty": verification_uncertainty,
                "claim_uncertainty": claim_uncertainty,
                "word_count": word_count,
                "hedge_count": hedge_count,
            }
        )
    
    def compute_semantic_entropy(self, query: str) -> UncertaintyResult:
        """
        Compute semantic entropy by sampling multiple responses.
        
        This is more accurate but slower (requires multiple LLM calls).
        """
        if not self.neural_module:
            logger.warning("No neural module provided, using mock entropy")
            return UncertaintyResult(
                entropy=0.3,
                confidence=0.7,
                num_samples=0,
                num_unique_answers=1,
                dominant_answer="",
                details={"note": "Mock entropy - no neural module"}
            )
        
        # Generate multiple responses with higher temperature
        responses = []
        for i in range(self.n_samples):
            try:
                response = self.neural_module.generate_response(
                    query, 
                    temperature=0.7 + i * 0.1  # Vary temperature
                )
                responses.append(response.raw_response)
            except Exception as e:
                logger.error(f"Error generating sample {i}: {e}")
        
        if len(responses) < 2:
            return UncertaintyResult(
                entropy=0.5,
                confidence=0.5,
                num_samples=len(responses),
                num_unique_answers=1,
                dominant_answer=responses[0] if responses else "",
                details={"error": "Not enough samples"}
            )
        
        # Cluster responses by semantic similarity
        clusters = self._cluster_by_meaning(responses)
        
        # Compute entropy over clusters
        cluster_sizes = [len(c) for c in clusters.values()]
        probs = np.array(cluster_sizes) / sum(cluster_sizes)
        entropy = -np.sum(probs * np.log(probs + 1e-10))
        
        # Normalize to [0, 1]
        max_entropy = np.log(len(responses))
        normalized_entropy = entropy / max_entropy if max_entropy > 0 else 0
        
        # Find dominant answer
        dominant_key = max(clusters.keys(), key=lambda k: len(clusters[k]))
        
        return UncertaintyResult(
            entropy=normalized_entropy,
            confidence=1.0 - normalized_entropy,
            num_samples=len(responses),
            num_unique_answers=len(clusters),
            dominant_answer=clusters[dominant_key][0][:100],
            details={
                "cluster_sizes": cluster_sizes,
                "cluster_count": len(clusters),
            }
        )
    
    def _cluster_by_meaning(self, responses: List[str]) -> Dict[str, List[str]]:
        """
        Group responses that mean approximately the same thing.
        
        Uses simple heuristics: first sentence + key numbers.
        """
        clusters = {}
        
        for resp in responses:
            # Extract key features for clustering
            key = self._extract_semantic_key(resp)
            
            if key not in clusters:
                clusters[key] = []
            clusters[key].append(resp)
        
        return clusters
    
    def _extract_semantic_key(self, response: str) -> str:
        """Extract a semantic key for clustering responses."""
        # Normalize
        text = response.lower().strip()
        
        # Get first sentence
        first_sent = text.split('.')[0] if '.' in text else text[:100]
        
        # Extract numbers
        import re
        numbers = re.findall(r'\d+\.?\d*', text)
        numbers_str = "_".join(sorted(numbers)[:3])  # First 3 numbers
        
        # Extract yes/no if present
        if text.startswith("yes"):
            answer = "yes"
        elif text.startswith("no"):
            answer = "no"
        else:
            answer = "neutral"
        
        # Combine into key
        key = f"{answer}_{first_sent[:50]}_{numbers_str}"
        return key


# Testing
if __name__ == "__main__":
    from dataclasses import dataclass
    
    @dataclass
    class MockResponse:
        raw_response: str
        claims: list
    
    @dataclass
    class MockVerification:
        result: type('obj', (object,), {'value': 'true'})()
    
    estimator = UncertaintyEstimator()
    
    # Test with confident response
    response = MockResponse(
        raw_response="Paris is the capital of France with a population of 2.1 million.",
        claims=[1, 2]
    )
    verifications = [MockVerification(), MockVerification()]
    
    result = estimator.estimate_from_response(response, verifications)
    print(f"Confident response uncertainty: {result.entropy:.2f}")
    print(f"Confidence: {result.confidence:.2f}")
    
    # Test with uncertain response
    response = MockResponse(
        raw_response="I think maybe Paris might be larger than London, probably around 10 million perhaps.",
        claims=[]
    )
    result = estimator.estimate_from_response(response, [])
    print(f"\nUncertain response uncertainty: {result.entropy:.2f}")
    print(f"Confidence: {result.confidence:.2f}")
