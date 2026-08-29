import logging
import re
from typing import Dict, List, Optional, Tuple
from rapidfuzz import process, fuzz

# Configure mapping logger specifically for audit trails
mapping_logger = logging.getLogger("entity_mapping")
mapping_logger.setLevel(logging.INFO)
file_handler = logging.FileHandler("entity_mapping.log")
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
mapping_logger.addHandler(file_handler)

logger = logging.getLogger(__name__)

class EntityResolver:
    def __init__(self, match_threshold: float = 85.0):
        self.match_threshold = match_threshold
        # Mock database of canonical AI startups
        self.canonical_entities = [
            "OpenAI",
            "Anthropic",
            "Cohere",
            "Mistral AI",
            "Hugging Face",
            "DeepMind",
            "Scale AI",
            "Midjourney",
            "Perplexity"
        ]
        
    def _normalize_string(self, text: str) -> str:
        """
        Cleans and normalizes strings by removing corporate suffixes, 
        lowercasing, and stripping whitespace.
        """
        if not text:
            return ""
            
        text = text.lower().strip()
        # Regex to strip common corporate suffixes
        suffixes = r'\b(inc\.?|llc\.?|corp\.?|corporation|ltd\.?|limited|co\.?|company)\b'
        text = re.sub(suffixes, '', text)
        
        # Remove special characters and extra spaces
        text = re.sub(r'[^\w\s]', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text

    def resolve_entity(self, raw_entity: str) -> str:
        """
        Maps a raw extracted entity string to a canonical known entity using fuzzy matching.
        Returns the canonical string if a match is found above the threshold, 
        otherwise returns the cleaned raw string as a new entity.
        """
        cleaned_entity = self._normalize_string(raw_entity)
        if not cleaned_entity:
            return raw_entity
            
        # Normalize the seed list for comparison
        normalized_canonical_map = {self._normalize_string(c): c for c in self.canonical_entities}
        
        # Perform fuzzy matching
        match = process.extractOne(
            cleaned_entity, 
            normalized_canonical_map.keys(), 
            scorer=fuzz.token_sort_ratio
        )
        
        canonical_result = raw_entity # Default if no match
        
        if match:
            best_match_str, score, _ = match
            if score >= self.match_threshold:
                # Map back to the exact casing of the canonical entity
                canonical_result = normalized_canonical_map[best_match_str]
                
        # Log the mapping for audit purposes
        mapping_logger.info(f"RAW: '{raw_entity}' | CLEANED: '{cleaned_entity}' | RESOLVED: '{canonical_result}'")
        
        return canonical_result

    def resolve_batch(self, raw_entities: List[str]) -> Dict[str, str]:
        """Resolves a list of entities and returns a map of raw -> canonical."""
        return {raw: self.resolve_entity(raw) for raw in raw_entities}
