"""
Symbolic Logic Engine - Python-based Knowledge Base and Reasoning

This module provides:
1. A knowledge base with facts and rules
2. Logic-based claim verification
3. Consistency checking
4. Query answering

Note: This is a pure Python implementation to avoid external Prolog dependencies.
"""

import json
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Any, Set, Callable
from enum import Enum
from pathlib import Path
from loguru import logger


class VerificationResult(Enum):
    """Result of verifying a claim against the knowledge base."""
    TRUE = "true"           # Claim is verified true
    FALSE = "false"         # Claim contradicts known facts
    UNKNOWN = "unknown"     # Cannot verify (not in KB)
    PARTIAL = "partial"     # Partially verifiable


@dataclass
class ClaimVerification:
    """Result of verifying a single claim."""
    claim: str
    predicate: str
    arguments: List[str]
    result: VerificationResult
    explanation: str
    correct_value: Optional[str] = None
    confidence: float = 1.0


@dataclass
class Fact:
    """A ground fact in the knowledge base."""
    predicate: str
    arguments: Tuple[Any, ...]
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __hash__(self):
        return hash((self.predicate, self.arguments))
    
    def __eq__(self, other):
        if not isinstance(other, Fact):
            return False
        return self.predicate == other.predicate and self.arguments == other.arguments


class KnowledgeBase:
    """
    A simple but powerful knowledge base for storing facts and rules.
    
    Supports:
    - Ground facts (e.g., population(london, 8800000))
    - Derived facts via rules (e.g., larger(X, Y) :- population(X, Px), population(Y, Py), Px > Py)
    """
    
    def __init__(self):
        self.facts: Set[Fact] = set()
        self.rules: Dict[str, List[Callable]] = {}
        self._fact_index: Dict[str, List[Fact]] = {}  # Index by predicate
    
    def add_fact(self, predicate: str, *args, **metadata):
        """Add a ground fact to the knowledge base."""
        # Normalize arguments
        normalized_args = tuple(str(a).lower().strip() for a in args)
        
        fact = Fact(predicate=predicate.lower(), arguments=normalized_args, metadata=metadata)
        self.facts.add(fact)
        
        # Update index
        if predicate not in self._fact_index:
            self._fact_index[predicate] = []
        self._fact_index[predicate].append(fact)
        
        return fact
    
    def add_rule(self, predicate: str, rule_fn: Callable):
        """
        Add a derived rule.
        
        The rule function takes the KB and returns matching facts.
        """
        if predicate not in self.rules:
            self.rules[predicate] = []
        self.rules[predicate].append(rule_fn)
    
    def query(self, predicate: str, *args) -> List[Tuple[Any, ...]]:
        """
        Query the knowledge base for matching facts.
        
        Args can be specific values or None (wildcard).
        Returns list of matching argument tuples.
        """
        predicate = predicate.lower()
        results = []
        
        # Check ground facts
        for fact in self._fact_index.get(predicate, []):
            if self._matches(fact.arguments, args):
                results.append(fact.arguments)
        
        # Check derived rules
        for rule_fn in self.rules.get(predicate, []):
            try:
                derived = rule_fn(self, args)
                results.extend(derived)
            except Exception as e:
                logger.debug(f"Rule evaluation error: {e}")
        
        return results
    
    def _matches(self, fact_args: Tuple, query_args: Tuple) -> bool:
        """Check if fact arguments match query arguments."""
        if len(query_args) == 0:
            return True  # No constraints
        
        for i, (fact_arg, query_arg) in enumerate(zip(fact_args, query_args)):
            if query_arg is not None:
                # Normalize for comparison
                query_normalized = str(query_arg).lower().strip()
                fact_normalized = str(fact_arg).lower().strip()
                
                if query_normalized != fact_normalized:
                    return False
        
        return True
    
    def exists(self, predicate: str, *args) -> bool:
        """Check if a fact exists in the knowledge base."""
        return len(self.query(predicate, *args)) > 0
    
    def get_all_facts(self, predicate: Optional[str] = None) -> List[Fact]:
        """Get all facts, optionally filtered by predicate."""
        if predicate:
            return self._fact_index.get(predicate.lower(), [])
        return list(self.facts)


class SymbolicModule:
    """
    Symbolic reasoning module for fact verification and consistency checking.
    
    Uses a Python-based knowledge base instead of external Prolog.
    """
    
    def __init__(self, knowledge_base_path: Optional[str] = None):
        """
        Initialize the symbolic module.
        
        Args:
            knowledge_base_path: Path to JSON knowledge base file
        """
        self.kb = KnowledgeBase()
        self._setup_default_rules()
        
        if knowledge_base_path:
            self.load_knowledge_base(knowledge_base_path)
        else:
            self._load_default_knowledge()
    
    def _setup_default_rules(self):
        """Setup derived rules for common predicates."""
        
        # Rule: larger(X, Y) if population(X) > population(Y)
        def larger_rule(kb: KnowledgeBase, args: Tuple) -> List[Tuple]:
            results = []
            x_arg = args[0] if len(args) > 0 else None
            y_arg = args[1] if len(args) > 1 else None
            
            # Get all population facts
            populations = {}
            for fact in kb.get_all_facts("population"):
                entity = fact.arguments[0]
                try:
                    pop = float(fact.arguments[1])
                    populations[entity] = pop
                except (ValueError, IndexError):
                    continue
            
            # Find pairs where X > Y
            for x, pop_x in populations.items():
                for y, pop_y in populations.items():
                    if x != y and pop_x > pop_y:
                        # Check if matches query
                        if x_arg and x_arg.lower() != x:
                            continue
                        if y_arg and y_arg.lower() != y:
                            continue
                        results.append((x, y))
            
            return results
        
        self.kb.add_rule("larger", larger_rule)
        
        # Rule: smaller(X, Y) if population(X) < population(Y)
        def smaller_rule(kb: KnowledgeBase, args: Tuple) -> List[Tuple]:
            results = []
            x_arg = args[0] if len(args) > 0 else None
            y_arg = args[1] if len(args) > 1 else None
            
            populations = {}
            for fact in kb.get_all_facts("population"):
                entity = fact.arguments[0]
                try:
                    pop = float(fact.arguments[1])
                    populations[entity] = pop
                except (ValueError, IndexError):
                    continue
            
            for x, pop_x in populations.items():
                for y, pop_y in populations.items():
                    if x != y and pop_x < pop_y:
                        if x_arg and x_arg.lower() != x:
                            continue
                        if y_arg and y_arg.lower() != y:
                            continue
                        results.append((x, y))
            
            return results
        
        self.kb.add_rule("smaller", smaller_rule)
        
        # Rule: major_city(X) if population(X) > 5,000,000
        def major_city_rule(kb: KnowledgeBase, args: Tuple) -> List[Tuple]:
            results = []
            x_arg = args[0] if len(args) > 0 else None
            
            for fact in kb.get_all_facts("population"):
                entity = fact.arguments[0]
                try:
                    pop = float(fact.arguments[1])
                    if pop > 5_000_000:
                        if x_arg is None or x_arg.lower() == entity:
                            results.append((entity,))
                except (ValueError, IndexError):
                    continue
            
            return results
        
        self.kb.add_rule("major_city", major_city_rule)
    
    def _load_default_knowledge(self):
        """Load default knowledge base with geography facts."""
        
        # Population data (in actual numbers, 2023 estimates)
        cities = {
            "london": 8_800_000,
            "paris": 2_100_000,
            "berlin": 3_600_000,
            "madrid": 3_300_000,
            "rome": 2_800_000,
            "new york": 8_300_000,
            "los angeles": 3_900_000,
            "tokyo": 13_900_000,
            "beijing": 21_500_000,
            "mumbai": 12_500_000,
            "delhi": 16_800_000,
            "sydney": 5_300_000,
            "cairo": 10_200_000,
        }
        
        for city, population in cities.items():
            self.kb.add_fact("population", city, str(population))
        
        # Capital cities
        capitals = {
            "france": "paris",
            "uk": "london",
            "united kingdom": "london",
            "germany": "berlin",
            "spain": "madrid",
            "italy": "rome",
            "usa": "washington dc",
            "united states": "washington dc",
            "japan": "tokyo",
            "china": "beijing",
            "india": "new delhi",
            "australia": "canberra",
            "egypt": "cairo",
        }
        
        for country, capital in capitals.items():
            self.kb.add_fact("capital_of", country, capital)
        
        # Countries and continents
        countries_continents = {
            "france": "europe",
            "uk": "europe",
            "germany": "europe",
            "spain": "europe",
            "italy": "europe",
            "usa": "north america",
            "japan": "asia",
            "china": "asia",
            "india": "asia",
            "australia": "oceania",
            "egypt": "africa",
        }
        
        for country, continent in countries_continents.items():
            self.kb.add_fact("in_continent", country, continent)
            self.kb.add_fact("country", country)
        
        # Continents
        for continent in ["europe", "asia", "north america", "south america", "africa", "oceania", "antarctica"]:
            self.kb.add_fact("continent", continent)
        
        logger.info(f"Loaded default knowledge base with {len(self.kb.facts)} facts")
    
    def load_knowledge_base(self, path: str):
        """Load knowledge base from a JSON file."""
        try:
            with open(path, 'r') as f:
                data = json.load(f)
            
            for fact_data in data.get("facts", []):
                predicate = fact_data["predicate"]
                args = fact_data["arguments"]
                self.kb.add_fact(predicate, *args)
            
            logger.info(f"Loaded knowledge base from {path}")
            
        except Exception as e:
            logger.error(f"Error loading knowledge base: {e}")
            self._load_default_knowledge()
    
    def verify_claim(self, predicate: str, arguments: List[str]) -> ClaimVerification:
        """
        Verify a single claim against the knowledge base.
        
        Returns verification result with explanation.
        """
        predicate = predicate.lower()
        normalized_args = [str(a).lower().strip() for a in arguments]
        claim_str = f"{predicate}({', '.join(normalized_args)})"
        
        logger.debug(f"Verifying claim: {claim_str}")
        
        # Check if we have relevant knowledge
        if not self._is_verifiable(predicate, normalized_args):
            return ClaimVerification(
                claim=claim_str,
                predicate=predicate,
                arguments=normalized_args,
                result=VerificationResult.UNKNOWN,
                explanation=f"No knowledge available to verify '{predicate}' for these entities",
                confidence=0.5
            )
        
        # Query the knowledge base
        results = self.kb.query(predicate, *normalized_args)
        
        if results:
            return ClaimVerification(
                claim=claim_str,
                predicate=predicate,
                arguments=normalized_args,
                result=VerificationResult.TRUE,
                explanation=f"Verified: {claim_str} is true according to knowledge base",
                confidence=0.95
            )
        
        # Check if the opposite is true (for comparative predicates)
        correct_value = self._get_correct_value(predicate, normalized_args)
        
        return ClaimVerification(
            claim=claim_str,
            predicate=predicate,
            arguments=normalized_args,
            result=VerificationResult.FALSE,
            explanation=f"False: {claim_str} contradicts known facts",
            correct_value=correct_value,
            confidence=0.9
        )
    
    def _is_verifiable(self, predicate: str, arguments: List[str]) -> bool:
        """Check if we have knowledge to verify this predicate."""
        # Check if predicate exists in KB or has rules
        if predicate in self.kb._fact_index or predicate in self.kb.rules:
            # For comparison predicates, check if entities are known
            if predicate in ["larger", "smaller"]:
                for arg in arguments:
                    if self.kb.query("population", arg):
                        return True
                return False
            return True
        
        return False
    
    def _get_correct_value(self, predicate: str, arguments: List[str]) -> Optional[str]:
        """If a claim is wrong, try to get the correct value."""
        
        if predicate == "larger" and len(arguments) >= 2:
            # Check if the opposite is true
            x, y = arguments[0], arguments[1]
            if self.kb.query("larger", y, x):
                return f"Actually, {y} is larger than {x}"
            
            # Get populations for context
            x_pop = self.kb.query("population", x)
            y_pop = self.kb.query("population", y)
            
            if x_pop and y_pop:
                x_val = float(x_pop[0][1])
                y_val = float(y_pop[0][1])
                return f"{y} ({y_val/1e6:.1f}M) is larger than {x} ({x_val/1e6:.1f}M)"
        
        elif predicate == "population" and len(arguments) >= 2:
            entity = arguments[0]
            actual = self.kb.query("population", entity)
            if actual:
                return f"{entity} has population of {float(actual[0][1])/1e6:.1f} million"
        
        elif predicate == "capital_of" and len(arguments) >= 2:
            country = arguments[0]
            actual = self.kb.query("capital_of", country)
            if actual:
                return f"The capital of {country} is {actual[0][1]}"
        
        return None
    
    def check_consistency(self, claims: List[Tuple[str, List[str]]]) -> List[str]:
        """
        Check if a set of claims are mutually consistent.
        
        Returns list of inconsistency descriptions.
        """
        inconsistencies = []
        
        # Check for direct contradictions between claims
        for i, (pred1, args1) in enumerate(claims):
            for j, (pred2, args2) in enumerate(claims[i+1:], i+1):
                contradiction = self._check_contradiction(pred1, args1, pred2, args2)
                if contradiction:
                    inconsistencies.append(
                        f"Claims are contradictory: {pred1}({', '.join(args1)}) vs {pred2}({', '.join(args2)})"
                    )
        
        # Check each claim against KB
        for pred, args in claims:
            verification = self.verify_claim(pred, args)
            if verification.result == VerificationResult.FALSE:
                inconsistencies.append(
                    f"{pred}({', '.join(args)}) contradicts known facts. {verification.correct_value or ''}"
                )
        
        return inconsistencies
    
    def _check_contradiction(self, pred1: str, args1: List[str], 
                            pred2: str, args2: List[str]) -> bool:
        """Check if two claims contradict each other."""
        
        # larger(A, B) contradicts larger(B, A) or smaller(A, B)
        if pred1 == "larger" and pred2 == "larger":
            if args1[0] == args2[1] and args1[1] == args2[0]:
                return True
        
        if pred1 == "larger" and pred2 == "smaller":
            if args1[0] == args2[0] and args1[1] == args2[1]:
                return True
        
        # Same entity, different values
        if pred1 == pred2 == "population":
            if args1[0] == args2[0] and args1[1] != args2[1]:
                return True
        
        if pred1 == pred2 == "capital_of":
            if args1[0] == args2[0] and args1[1] != args2[1]:
                return True
        
        return False
    
    def get_related_facts(self, entity: str) -> List[Fact]:
        """Get all facts related to an entity."""
        entity = entity.lower().strip()
        related = []
        
        for fact in self.kb.facts:
            if entity in [str(a).lower() for a in fact.arguments]:
                related.append(fact)
        
        return related
    
    def explain(self, predicate: str, arguments: List[str]) -> str:
        """Generate an explanation for a query result."""
        predicate = predicate.lower()
        normalized_args = [str(a).lower().strip() for a in arguments]
        
        results = self.kb.query(predicate, *normalized_args)
        
        if not results:
            return f"No evidence found for {predicate}({', '.join(normalized_args)})"
        
        # Build explanation based on predicate type
        if predicate in ["larger", "smaller"]:
            x, y = normalized_args[0], normalized_args[1]
            x_pop = self.kb.query("population", x)
            y_pop = self.kb.query("population", y)
            
            if x_pop and y_pop:
                return (f"{x.title()} has population {float(x_pop[0][1])/1e6:.1f}M, "
                       f"{y.title()} has population {float(y_pop[0][1])/1e6:.1f}M. "
                       f"Therefore {x.title()} is {predicate} than {y.title()}.")
        
        return f"Verified: {predicate}({', '.join(normalized_args)}) is true"


# Testing
if __name__ == "__main__":
    module = SymbolicModule()
    
    # Test queries
    print("\n=== Testing Symbolic Module ===\n")
    
    # Test population query
    print("Population of London:")
    result = module.kb.query("population", "london")
    print(f"  Result: {result}")
    
    # Test larger query (derived)
    print("\nIs London larger than Paris?")
    result = module.kb.query("larger", "london", "paris")
    print(f"  Result: {result}")
    
    # Test verification
    print("\nVerifying claim: larger(paris, london)")
    verification = module.verify_claim("larger", ["paris", "london"])
    print(f"  Result: {verification.result.value}")
    print(f"  Explanation: {verification.explanation}")
    if verification.correct_value:
        print(f"  Correct value: {verification.correct_value}")
    
    print("\nVerifying claim: capital_of(france, paris)")
    verification = module.verify_claim("capital_of", ["france", "paris"])
    print(f"  Result: {verification.result.value}")
    print(f"  Explanation: {verification.explanation}")
