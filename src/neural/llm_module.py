"""
Neural Module - LLM Interface for the Meta-Cognitive Agent

This module handles:
1. LLM communication via Ollama
2. Response generation
3. Claim extraction from responses
4. Token probability estimation for uncertainty
"""

import json
import re
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Tuple
from loguru import logger

# Try to import ollama, provide fallback for testing
try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False
    logger.warning("Ollama not installed. Using mock LLM for testing.")


@dataclass
class Claim:
    """Represents a factual claim extracted from LLM response."""
    predicate: str          # e.g., "larger", "population", "capital_of"
    arguments: List[str]    # e.g., ["paris", "london"]
    confidence: float       # Model's confidence in this claim (0-1)
    source_text: str        # Original text this was extracted from
    
    def to_prolog(self) -> str:
        """Convert claim to Prolog query format."""
        args_str = ", ".join(self.arguments)
        return f"{self.predicate}({args_str})"
    
    def __str__(self) -> str:
        return f"{self.predicate}({', '.join(self.arguments)})"


@dataclass
class LLMResponse:
    """Complete response from the LLM including extracted claims."""
    raw_response: str
    claims: List[Claim] = field(default_factory=list)
    response_metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def num_claims(self) -> int:
        return len(self.claims)


class NeuralModule:
    """
    Neural reasoning module using Large Language Models.
    
    Handles:
    - Generating responses to queries using Ollama
    - Extracting structured claims from responses
    - Providing confidence estimates
    """
    
    # Default model to use
    DEFAULT_MODEL = "llama3.2:3b"  # Smaller, faster model
    FALLBACK_MODELS = ["llama3.2:1b", "phi3:mini", "gemma2:2b", "mistral:7b"]
    
    # Predicate patterns for claim extraction
    PREDICATE_PATTERNS = {
        "larger": r"(\w+)\s+(?:is\s+)?(?:larger|bigger|greater)\s+(?:than\s+)?(\w+)",
        "smaller": r"(\w+)\s+(?:is\s+)?(?:smaller|less)\s+(?:than\s+)?(\w+)",
        "capital_of": r"(\w+)\s+(?:is\s+)?(?:the\s+)?capital\s+(?:of|city\s+of)\s+(\w+)",
        "population": r"(\w+)\s+(?:has\s+)?(?:a\s+)?population\s+(?:of\s+)?(?:approximately\s+|about\s+|around\s+)?(\d+(?:\.\d+)?)\s*(million|billion|thousand)?",
        "located_in": r"(\w+)\s+(?:is\s+)?(?:located\s+)?in\s+(\w+)",
        "equals": r"(\w+)\s+(?:is\s+|=\s*|equals?\s+)(\d+(?:\.\d+)?)",
    }
    
    def __init__(self, model_name: Optional[str] = None):
        """
        Initialize the Neural Module.
        
        Args:
            model_name: Name of the Ollama model to use
        """
        self.model = model_name or self.DEFAULT_MODEL
        self._available_model = None
        self._check_ollama_connection()
    
    def _check_ollama_connection(self) -> bool:
        """Check if Ollama is running and find available model."""
        if not OLLAMA_AVAILABLE:
            logger.warning("Ollama package not available")
            return False
        
        try:
            # List available models
            models = ollama.list()
            available_models = [m['name'] for m in models.get('models', [])]
            
            if not available_models:
                logger.warning("No models found in Ollama. Please pull a model first.")
                logger.info(f"Run: ollama pull {self.DEFAULT_MODEL}")
                return False
            
            # Check if requested model is available
            if self.model in available_models or any(self.model in m for m in available_models):
                self._available_model = self.model
                logger.info(f"Using model: {self.model}")
                return True
            
            # Try fallback models
            for fallback in self.FALLBACK_MODELS:
                if fallback in available_models or any(fallback in m for m in available_models):
                    self._available_model = fallback
                    logger.info(f"Using fallback model: {fallback}")
                    return True
            
            # Use first available model
            self._available_model = available_models[0]
            logger.info(f"Using available model: {self._available_model}")
            return True
            
        except Exception as e:
            logger.error(f"Error connecting to Ollama: {e}")
            logger.info("Make sure Ollama is running: https://ollama.ai")
            return False
    
    def generate_response(self, query: str, temperature: float = 0.3) -> LLMResponse:
        """
        Generate a response to the query using the LLM.
        
        Args:
            query: The user's question
            temperature: Sampling temperature (lower = more deterministic)
            
        Returns:
            LLMResponse containing the raw response and extracted claims
        """
        if not self._available_model:
            # Return mock response for testing without Ollama
            return self._mock_response(query)
        
        try:
            # Build the prompt
            prompt = self._build_prompt(query)
            
            # Generate response using Ollama
            response = ollama.generate(
                model=self._available_model,
                prompt=prompt,
                options={
                    "temperature": temperature,
                    "top_p": 0.9,
                    "num_predict": 500,
                }
            )
            
            raw_response = response.get('response', '')
            
            # Extract claims from the response
            claims = self._extract_claims(query, raw_response)
            
            return LLMResponse(
                raw_response=raw_response.strip(),
                claims=claims,
                response_metadata={
                    "model": self._available_model,
                    "temperature": temperature,
                    "eval_count": response.get('eval_count', 0),
                }
            )
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return LLMResponse(
                raw_response=f"Error generating response: {str(e)}",
                claims=[],
                response_metadata={"error": str(e)}
            )
    
    def _build_prompt(self, query: str) -> str:
        """Build the prompt for the LLM."""
        return f"""You are a helpful assistant that provides accurate, factual information.
Answer the following question clearly and concisely.
When mentioning facts (like populations, sizes, or relationships), be specific.

Question: {query}

Answer:"""
    
    def _mock_response(self, query: str) -> LLMResponse:
        """Generate a mock response for testing without Ollama."""
        query_lower = query.lower()
        
        # Mock responses for common test queries
        mock_responses = {
            "paris": "Paris is the capital of France with a population of approximately 2.1 million in the city proper. It is located in northern France along the Seine River.",
            "london": "London is the capital of the United Kingdom with a population of approximately 8.8 million. It is larger than Paris in terms of population.",
            "larger": "When comparing cities by population, London (8.8 million) is larger than Paris (2.1 million).",
            "capital": "Paris is the capital of France, while London is the capital of the United Kingdom.",
            "prime": "A prime number is a natural number greater than 1 that has no positive divisors other than 1 and itself. For example, 2, 3, 5, 7, 11 are prime numbers.",
        }
        
        # Find matching response
        response = "I can help answer questions about geography, mathematics, and general knowledge."
        for key, value in mock_responses.items():
            if key in query_lower:
                response = value
                break
        
        claims = self._extract_claims(query, response)
        
        return LLMResponse(
            raw_response=response,
            claims=claims,
            response_metadata={"model": "mock", "note": "Ollama not available"}
        )
    
    def _extract_claims(self, query: str, response: str) -> List[Claim]:
        """
        Extract structured claims from the LLM response.
        
        Uses pattern matching and NLP to identify factual claims.
        """
        claims = []
        text = response.lower()
        
        # Extract claims using predefined patterns
        for predicate, pattern in self.PREDICATE_PATTERNS.items():
            matches = re.finditer(pattern, text, re.IGNORECASE)
            
            for match in matches:
                groups = match.groups()
                
                if predicate == "population" and len(groups) >= 2:
                    # Handle population with magnitude
                    entity = self._clean_entity(groups[0])
                    value = groups[1]
                    magnitude = groups[2] if len(groups) > 2 else ""
                    
                    # Convert to number
                    try:
                        num_value = float(value)
                        if magnitude == "million":
                            num_value *= 1_000_000
                        elif magnitude == "billion":
                            num_value *= 1_000_000_000
                        elif magnitude == "thousand":
                            num_value *= 1_000
                        
                        claims.append(Claim(
                            predicate="population",
                            arguments=[entity, str(num_value)],
                            confidence=0.8,
                            source_text=match.group(0)
                        ))
                    except ValueError:
                        pass
                
                elif predicate in ["larger", "smaller"] and len(groups) >= 2:
                    entity1 = self._clean_entity(groups[0])
                    entity2 = self._clean_entity(groups[1])
                    
                    claims.append(Claim(
                        predicate=predicate,
                        arguments=[entity1, entity2],
                        confidence=0.85,
                        source_text=match.group(0)
                    ))
                
                elif predicate == "capital_of" and len(groups) >= 2:
                    city = self._clean_entity(groups[0])
                    country = self._clean_entity(groups[1])
                    
                    claims.append(Claim(
                        predicate="capital_of",
                        arguments=[country, city],
                        confidence=0.9,
                        source_text=match.group(0)
                    ))
                
                elif predicate == "located_in" and len(groups) >= 2:
                    entity = self._clean_entity(groups[0])
                    location = self._clean_entity(groups[1])
                    
                    claims.append(Claim(
                        predicate="located_in",
                        arguments=[entity, location],
                        confidence=0.75,
                        source_text=match.group(0)
                    ))
        
        # Remove duplicate claims
        seen = set()
        unique_claims = []
        for claim in claims:
            claim_key = (claim.predicate, tuple(claim.arguments))
            if claim_key not in seen:
                seen.add(claim_key)
                unique_claims.append(claim)
        
        return unique_claims
    
    def _clean_entity(self, entity: str) -> str:
        """Clean and normalize an entity name."""
        # Remove common prefixes/suffixes
        entity = entity.strip().lower()
        
        # Remove articles
        for article in ["the", "a", "an"]:
            if entity.startswith(article + " "):
                entity = entity[len(article) + 1:]
        
        # Remove trailing punctuation
        entity = entity.rstrip(".,;:!?")
        
        return entity
    
    def generate_with_constraints(self, 
                                   query: str, 
                                   constraints: List[str],
                                   temperature: float = 0.3) -> LLMResponse:
        """
        Generate a response with explicit constraints (for correction).
        
        Args:
            query: The original question
            constraints: List of verified facts to respect
            temperature: Sampling temperature
            
        Returns:
            LLMResponse with constrained generation
        """
        if not self._available_model:
            return self._mock_response(query)
        
        try:
            # Build constrained prompt
            constraint_text = "\n".join(f"- {c}" for c in constraints)
            prompt = f"""You are a helpful assistant that provides accurate, factual information.
Answer the following question, but you MUST respect these verified facts:

VERIFIED FACTS (these are absolutely true):
{constraint_text}

Question: {query}

Provide an answer that is consistent with the verified facts above.

Answer:"""
            
            response = ollama.generate(
                model=self._available_model,
                prompt=prompt,
                options={
                    "temperature": temperature,
                    "top_p": 0.9,
                    "num_predict": 500,
                }
            )
            
            raw_response = response.get('response', '')
            claims = self._extract_claims(query, raw_response)
            
            return LLMResponse(
                raw_response=raw_response.strip(),
                claims=claims,
                response_metadata={
                    "model": self._available_model,
                    "constrained": True,
                    "num_constraints": len(constraints),
                }
            )
            
        except Exception as e:
            logger.error(f"Error generating constrained response: {e}")
            return LLMResponse(
                raw_response=f"Error: {str(e)}",
                claims=[],
                response_metadata={"error": str(e)}
            )


# Testing
if __name__ == "__main__":
    # Test the module
    module = NeuralModule()
    
    test_queries = [
        "Is Paris larger than London?",
        "What is the capital of France?",
        "What is the population of London?",
    ]
    
    for query in test_queries:
        print(f"\n{'='*60}")
        print(f"Query: {query}")
        print('='*60)
        
        response = module.generate_response(query)
        
        print(f"\nResponse: {response.raw_response[:200]}...")
        print(f"\nExtracted Claims ({len(response.claims)}):")
        for claim in response.claims:
            print(f"  - {claim}")
