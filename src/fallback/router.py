import os
import logging
from typing import Any, Dict, Optional, Callable
from google import genai
from google.genai import types
from google.genai.errors import APIError
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    RetryError,
    before_sleep_log
)

logger = logging.getLogger(__name__)

class CircuitBreakerOpen(Exception):
    pass

class LLMRouter:
    """Resilient multi-tier LLM router wrapping the official google-genai SDK."""
    def __init__(self, primary_model: str = "gemini-3.6-flash", fallback_model: str = "gemini-3.6-flash"):
        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            logger.warning("GEMINI_API_KEY is not set. Client may fail.")
        
        self.client = genai.Client(api_key=self.api_key)
        self.primary_model = primary_model
        self.fallback_model = fallback_model
        
        self._circuit_open = False
        self._consecutive_failures = 0
        self._failure_threshold = 3
        
    def _handle_error(self, retry_state):
        self._consecutive_failures += 1
        if self._consecutive_failures >= self._failure_threshold:
            logger.error(f"Circuit breaker opened after {self._consecutive_failures} failures.")
            self._circuit_open = True
            
    def _is_rate_limit(exception: BaseException) -> bool:
        if isinstance(exception, APIError):
            return exception.code == 429
        return False

    @retry(
        retry=retry_if_exception_type(APIError),
        wait=wait_exponential(multiplier=1, min=2, max=30), # Exponential backoff + jitter inherently handled by wait_exponential defaults
        stop=stop_after_attempt(5),
        before_sleep=before_sleep_log(logger, logging.WARNING)
    )
    def _generate_with_retry(self, model: str, prompt: str, schema: Any) -> Any:
        try:
            response = self.client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.1 # Low temperature for structured extraction
                ),
            )
            self._consecutive_failures = 0 # Reset on success
            return response.text
        except APIError as e:
            if e.code in [500, 503, 429]:
                self._handle_error(None)
            raise

    def extract_structured(self, prompt: str, schema: Any) -> Optional[str]:
        """Routes the extraction request through the fallback chain."""
        if self._circuit_open:
            logger.info(f"Circuit open. Routing to fallback tier: {self.fallback_model}")
            try:
                return self._generate_with_retry(self.fallback_model, prompt, schema)
            except Exception as e:
                logger.error(f"Fallback model failed: {e}")
                return None

        try:
            logger.debug(f"Routing to primary tier: {self.primary_model}")
            return self._generate_with_retry(self.primary_model, prompt, schema)
        except RetryError as e:
            logger.error(f"Primary model exhausted retries. Failing over.")
            self._circuit_open = True
            try:
                return self._generate_with_retry(self.fallback_model, prompt, schema)
            except Exception as inner_e:
                logger.error(f"Fallback model also failed: {inner_e}")
                return None
        except Exception as e:
            logger.error(f"Unexpected error during extraction: {e}")
            return None
