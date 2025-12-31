"""
Configuration Module

Provides configuration management for the Meta-Cognitive Agent.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from pathlib import Path
import json
import os


@dataclass
class Config:
    """Configuration for the Meta-Cognitive Agent."""
    
    # Neural Module Configuration
    llm_model: str = "llama3.2:3b"
    llm_temperature: float = 0.3
    llm_max_tokens: int = 500
    
    # Symbolic Module Configuration
    knowledge_base_path: Optional[str] = None
    enable_derived_rules: bool = True
    
    # Meta-Cognitive Configuration
    uncertainty_threshold: float = 0.5
    max_correction_iterations: int = 3
    enable_self_correction: bool = True
    
    # Sampling for semantic entropy
    n_entropy_samples: int = 3
    
    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = None
    
    # Web Interface
    web_host: str = "0.0.0.0"
    web_port: int = 8501
    
    def save(self, path: str):
        """Save configuration to a JSON file."""
        config_dict = {
            "llm_model": self.llm_model,
            "llm_temperature": self.llm_temperature,
            "llm_max_tokens": self.llm_max_tokens,
            "knowledge_base_path": self.knowledge_base_path,
            "enable_derived_rules": self.enable_derived_rules,
            "uncertainty_threshold": self.uncertainty_threshold,
            "max_correction_iterations": self.max_correction_iterations,
            "enable_self_correction": self.enable_self_correction,
            "n_entropy_samples": self.n_entropy_samples,
            "log_level": self.log_level,
            "log_file": self.log_file,
            "web_host": self.web_host,
            "web_port": self.web_port,
        }
        
        with open(path, 'w') as f:
            json.dump(config_dict, f, indent=2)
    
    @classmethod
    def load(cls, path: str) -> 'Config':
        """Load configuration from a JSON file."""
        with open(path, 'r') as f:
            config_dict = json.load(f)
        
        return cls(**config_dict)
    
    @classmethod
    def from_env(cls) -> 'Config':
        """Create configuration from environment variables."""
        return cls(
            llm_model=os.getenv("NESY_LLM_MODEL", "llama3.2:3b"),
            llm_temperature=float(os.getenv("NESY_LLM_TEMPERATURE", "0.3")),
            uncertainty_threshold=float(os.getenv("NESY_UNCERTAINTY_THRESHOLD", "0.5")),
            max_correction_iterations=int(os.getenv("NESY_MAX_CORRECTIONS", "3")),
            enable_self_correction=os.getenv("NESY_ENABLE_CORRECTION", "true").lower() == "true",
            log_level=os.getenv("NESY_LOG_LEVEL", "INFO"),
        )


# Testing
if __name__ == "__main__":
    config = Config()
    print("Default Configuration:")
    print(f"  LLM Model: {config.llm_model}")
    print(f"  Temperature: {config.llm_temperature}")
    print(f"  Self-correction: {config.enable_self_correction}")
    
    # Test save/load
    config.save("/tmp/test_config.json")
    loaded = Config.load("/tmp/test_config.json")
    print(f"\nLoaded configuration matches: {config.llm_model == loaded.llm_model}")
