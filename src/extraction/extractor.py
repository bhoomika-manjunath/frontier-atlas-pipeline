import json
import logging
from typing import List, Optional, Type
from pydantic import BaseModel, Field

from src.fallback.router import LLMRouter

logger = logging.getLogger(__name__)

# Canonical Schemas
class BaseSchema(BaseModel):
    source_url: str = Field(description="The exact URL from which this information was extracted. Must not be hallucinated.")

class StartupSchema(BaseSchema):
    name: str = Field(description="Name of the startup")
    description: str = Field(description="Brief description of the startup")
    founders: List[str] = Field(default_factory=list, description="List of founders")
    funding_stage: Optional[str] = Field(None, description="Known funding stage (e.g. Seed, Series A)")

class ProductSchema(BaseSchema):
    product_name: str = Field(description="Name of the product")
    company: str = Field(description="Company producing the product")
    key_features: List[str] = Field(default_factory=list, description="Key features of the product")

class ResearchPaperSchema(BaseSchema):
    title: str = Field(description="Title of the paper")
    authors: List[str] = Field(default_factory=list, description="List of authors")
    abstract: str = Field(description="Abstract or summary of the paper")
    github_url: Optional[str] = Field(None, description="Linked GitHub repository if mentioned")

class JobSchema(BaseSchema):
    role: str = Field(description="Job title")
    company: str = Field(description="Company offering the job")
    location: Optional[str] = Field(None, description="Job location")
    requirements: List[str] = Field(default_factory=list, description="Key skills or requirements")

class NewsSchema(BaseSchema):
    headline: str = Field(description="News headline")
    summary: str = Field(description="Summary of the news article")
    entities_mentioned: List[str] = Field(default_factory=list, description="Companies or key people mentioned")


class Extractor:
    def __init__(self, router: Optional[LLMRouter] = None):
        self.router = router or LLMRouter()
        # Max characters per chunk (rough approximation for avoiding 413 Payload Too Large)
        # Gemini Flash supports huge context, but we might want to split extremely large documents
        # to ensure extraction precision or if dealing with legacy token limits.
        self.max_chunk_chars = 100000 
        self.chunk_overlap = 1000

    def _chunk_text(self, text: str) -> List[str]:
        """Intelligent text chunking to prevent Payload Too Large and maintain semantics."""
        if len(text) <= self.max_chunk_chars:
            return [text]
            
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + self.max_chunk_chars, len(text))
            chunks.append(text[start:end])
            start += self.max_chunk_chars - self.chunk_overlap
        return chunks

    def extract_entity(self, text: str, source_url: str, schema_class: Type[BaseModel]) -> List[BaseModel]:
        """
        Extracts structured data matching the schema_class from the provided text.
        Guarantees zero hallucination of source_url by injecting it explicitly into the prompt context.
        """
        chunks = self._chunk_text(text)
        results = []
        
        for chunk in chunks:
            prompt = f"""
            You are an expert data extraction engine.
            Your task is to extract information from the following text and return it as a JSON object adhering to the provided schema.
            
            CRITICAL INSTRUCTIONS:
            1. ONLY extract information present in the text. Do not hallucinate or guess.
            2. If a required field cannot be found, output null or an empty list as appropriate.
            3. The source_url MUST be exactly this string: {source_url}
            
            TEXT TO PROCESS:
            {chunk}
            """
            
            json_response = self.router.extract_structured(prompt, schema=schema_class)
            if json_response:
                try:
                    data = json.loads(json_response)
                    # Enforce provenance in case the LLM ignored instructions
                    if 'source_url' not in data or data['source_url'] != source_url:
                         data['source_url'] = source_url
                    
                    validated_entity = schema_class(**data)
                    results.append(validated_entity)
                except Exception as e:
                    logger.error(f"Failed to parse or validate extracted JSON: {e}")
                    
        return results
