from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import pandas as pd

@dataclass
class ReconSession:
    """
    Holds the state of the current reconciliation project.
    """
    source_df: Optional[pd.DataFrame] = None
    target_df: Optional[pd.DataFrame] = None
    
    source_path: str = ""
    target_path: str = ""
    
    # Configuration
    primary_keys: List[str] = field(default_factory=list)
    mappings: Dict[str, str] = field(default_factory=dict) # Source Col -> Target Col
    
    # Rules
    global_rules: Dict[str, bool] = field(default_factory=lambda: {
        "case_sensitive": False,
        "trim_whitespace": True,
        "ignore_special_chars": False,
        "empty_is_null": True,
        "numeric_tolerance": 0.0 # Tolerance for numeric float comparison
    })
    
    field_rules: Dict[str, Any] = field(default_factory=dict)
    
    # Results
    results_df: Optional[pd.DataFrame] = None
    
    def is_ready_for_mapping(self) -> bool:
        return self.source_df is not None and self.target_df is not None
        
    def is_ready_for_comparison(self) -> bool:
        return self.is_ready_for_mapping() and len(self.primary_keys) > 0

    def reset(self):
        """Clears all session data to initial state."""
        self.source_df = None
        self.target_df = None
        self.source_path = ""
        self.target_path = ""
        self.primary_keys = []
        self.mappings = {}
        # Keep global rules preference? Or reset? 
        # Usually "Remove all progress" implies clearing data but keeping settings is nice.
        # But user said "Remove all progress". Let's keep preferences for convenience, just clear data.
        self.field_rules = {}
        self.results_df = None

# Global singleton or context (can be passed cleanly via dependency injection)
current_session = ReconSession()
