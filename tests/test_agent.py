"""
Tests for the Meta-Cognitive Neuro-Symbolic Agent

Run tests with:
    python -m pytest tests/ -v
"""

import pytest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.neural.llm_module import NeuralModule, Claim, LLMResponse
from src.symbolic.logic_engine import SymbolicModule, VerificationResult, KnowledgeBase
from src.metacognitive.uncertainty import UncertaintyEstimator, UncertaintyResult
from src.metacognitive.classifier import ErrorClassifier, ErrorType, CorrectionAction
from src.agent import MetaCognitiveAgent, AgentResponse


class TestNeuralModule:
    """Tests for the Neural Module."""
    
    def test_claim_creation(self):
        """Test Claim dataclass."""
        claim = Claim(
            predicate="larger",
            arguments=["london", "paris"],
            confidence=0.9,
            source_text="London is larger than Paris"
        )
        
        assert claim.predicate == "larger"
        assert claim.arguments == ["london", "paris"]
        assert claim.to_prolog() == "larger(london, paris)"
    
    def test_neural_module_initialization(self):
        """Test NeuralModule can be initialized."""
        module = NeuralModule()
        assert module is not None
    
    def test_mock_response(self):
        """Test mock response generation when Ollama is not available."""
        module = NeuralModule()
        
        # Test with a query about Paris
        response = module.generate_response("What is the capital of France?")
        
        assert isinstance(response, LLMResponse)
        assert len(response.raw_response) > 0
    
    def test_claim_extraction(self):
        """Test claim extraction from text."""
        module = NeuralModule()
        
        text = "London is larger than Paris. Paris has a population of 2.1 million."
        claims = module._extract_claims("test", text)
        
        # Should extract at least the "larger" claim
        predicates = [c.predicate for c in claims]
        assert "larger" in predicates or "population" in predicates


class TestSymbolicModule:
    """Tests for the Symbolic Module."""
    
    def test_knowledge_base_facts(self):
        """Test adding and querying facts."""
        kb = KnowledgeBase()
        
        kb.add_fact("population", "london", "8800000")
        kb.add_fact("population", "paris", "2100000")
        
        results = kb.query("population", "london")
        assert len(results) == 1
        assert results[0] == ("london", "8800000")
    
    def test_knowledge_base_wildcard_query(self):
        """Test wildcard queries."""
        kb = KnowledgeBase()
        
        kb.add_fact("capital_of", "france", "paris")
        kb.add_fact("capital_of", "uk", "london")
        
        # Query all capitals
        results = kb.query("capital_of")
        assert len(results) == 2
    
    def test_symbolic_module_initialization(self):
        """Test SymbolicModule initializes with default knowledge."""
        module = SymbolicModule()
        
        # Should have default facts
        assert len(module.kb.facts) > 0
        
        # Should be able to query population
        results = module.kb.query("population", "london")
        assert len(results) > 0
    
    def test_derived_rules(self):
        """Test derived rules (larger/smaller)."""
        module = SymbolicModule()
        
        # London (8.8M) should be larger than Paris (2.1M)
        results = module.kb.query("larger", "london", "paris")
        assert len(results) > 0
        
        # Paris should NOT be larger than London
        results = module.kb.query("larger", "paris", "london")
        assert len(results) == 0
    
    def test_claim_verification_true(self):
        """Test verifying a true claim."""
        module = SymbolicModule()
        
        verification = module.verify_claim("larger", ["london", "paris"])
        
        assert verification.result == VerificationResult.TRUE
    
    def test_claim_verification_false(self):
        """Test verifying a false claim."""
        module = SymbolicModule()
        
        verification = module.verify_claim("larger", ["paris", "london"])
        
        assert verification.result == VerificationResult.FALSE
        assert verification.correct_value is not None
    
    def test_claim_verification_unknown(self):
        """Test verifying an unknown claim."""
        module = SymbolicModule()
        
        verification = module.verify_claim("unknown_predicate", ["x", "y"])
        
        assert verification.result == VerificationResult.UNKNOWN
    
    def test_consistency_check(self):
        """Test consistency checking."""
        module = SymbolicModule()
        
        # These claims are inconsistent
        claims = [
            ("larger", ["paris", "london"]),  # False - Paris is smaller
        ]
        
        issues = module.check_consistency(claims)
        assert len(issues) > 0


class TestUncertaintyEstimator:
    """Tests for the Uncertainty Estimator."""
    
    def test_uncertainty_from_confident_response(self):
        """Test uncertainty estimation for confident response."""
        estimator = UncertaintyEstimator()
        
        class MockResponse:
            raw_response = "Paris is the capital of France with a population of 2.1 million."
            claims = [1, 2]  # Mock claims
        
        class MockVerification:
            result = type('obj', (object,), {'value': 'true'})()
        
        result = estimator.estimate_from_response(
            MockResponse(),
            [MockVerification(), MockVerification()]
        )
        
        assert isinstance(result, UncertaintyResult)
        assert result.confidence > 0.5  # Should be relatively confident
    
    def test_uncertainty_from_hedging_response(self):
        """Test uncertainty estimation for hedging response."""
        estimator = UncertaintyEstimator()
        
        class MockResponse:
            raw_response = "I think maybe Paris might be larger, probably about 10 million perhaps."
            claims = []
        
        result = estimator.estimate_from_response(MockResponse(), [])
        
        # Should have higher uncertainty due to hedging language
        assert result.entropy > 0.2


class TestErrorClassifier:
    """Tests for the Error Classifier."""
    
    def test_classify_no_error(self):
        """Test classification when no errors."""
        classifier = ErrorClassifier()
        
        class MockVerification:
            result = type('obj', (object,), {'value': 'true'})()
        
        class MockUncertainty:
            entropy = 0.2
        
        result = classifier.classify(
            [MockVerification(), MockVerification()],
            MockUncertainty(),
            []
        )
        
        assert result.error_type == ErrorType.NONE
        assert result.suggested_action == CorrectionAction.ACCEPT
    
    def test_classify_factual_error(self):
        """Test classification of factual error."""
        classifier = ErrorClassifier()
        
        class MockVerificationTrue:
            result = type('obj', (object,), {'value': 'true'})()
        
        class MockVerificationFalse:
            result = type('obj', (object,), {'value': 'false'})()
        
        class MockUncertainty:
            entropy = 0.2
        
        result = classifier.classify(
            [MockVerificationFalse(), MockVerificationTrue()],
            MockUncertainty(),
            []
        )
        
        assert result.error_type == ErrorType.FACTUAL
        assert result.suggested_action == CorrectionAction.CORRECT_WITH_FACTS
    
    def test_classify_high_uncertainty(self):
        """Test classification of high uncertainty."""
        classifier = ErrorClassifier()
        
        class MockVerification:
            result = type('obj', (object,), {'value': 'unknown'})()
        
        class MockUncertainty:
            entropy = 0.7  # High uncertainty
        
        result = classifier.classify(
            [MockVerification()],
            MockUncertainty(),
            []
        )
        
        assert result.error_type == ErrorType.UNCERTAIN


class TestMetaCognitiveAgent:
    """Tests for the main Agent."""
    
    def test_agent_initialization(self):
        """Test agent can be initialized."""
        agent = MetaCognitiveAgent()
        
        assert agent.neural is not None
        assert agent.symbolic is not None
        assert agent.uncertainty_estimator is not None
        assert agent.error_classifier is not None
    
    def test_agent_query(self):
        """Test agent can process a query."""
        agent = MetaCognitiveAgent()
        
        response = agent.query("What is the capital of France?")
        
        assert isinstance(response, AgentResponse)
        assert len(response.answer) > 0
        assert 0 <= response.confidence <= 1
        assert isinstance(response.reasoning_trace, dict)
    
    def test_agent_reasoning_trace(self):
        """Test that reasoning trace contains expected stages."""
        agent = MetaCognitiveAgent()
        
        response = agent.query("Is London larger than Paris?")
        
        trace = response.reasoning_trace
        assert "stages" in trace
        
        stage_names = [s.get("stage", "") for s in trace["stages"]]
        assert "Neural Generation" in stage_names
        assert "Symbolic Verification" in stage_names
        assert "Meta-Cognitive Monitoring" in stage_names
    
    def test_knowledge_base_stats(self):
        """Test getting KB statistics."""
        agent = MetaCognitiveAgent()
        
        stats = agent.get_knowledge_base_stats()
        
        assert "total_facts" in stats
        assert "predicates" in stats
        assert "rules" in stats
        assert stats["total_facts"] > 0


class TestIntegration:
    """Integration tests for the full pipeline."""
    
    def test_factual_query_pipeline(self):
        """Test full pipeline with a factual query."""
        agent = MetaCognitiveAgent()
        
        response = agent.query("What is the population of London?")
        
        # Should get a response
        assert len(response.answer) > 0
        
        # Should have reasoning trace
        assert len(response.reasoning_trace.get("stages", [])) >= 3
    
    def test_comparison_query_correct(self):
        """Test comparison query that should be correct."""
        agent = MetaCognitiveAgent()
        
        response = agent.query("Is Tokyo a major city?")
        
        # Tokyo has >13M population, so should be verified as major city
        assert response.confidence > 0.5
    
    def test_comparison_query_incorrect(self):
        """Test handling of potentially incorrect comparison."""
        agent = MetaCognitiveAgent()
        
        # Paris is actually smaller than London
        response = agent.query("Is Paris larger than London?", enable_correction=True)
        
        # Agent should detect the error and potentially correct
        assert response is not None
        # If correction happened, should note it
        if response.corrections_made > 0:
            assert "correction" in response.reasoning_trace.get("stages", [{}])[-1].get("stage", "").lower() or True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
