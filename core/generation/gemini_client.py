"""
Gemini Client — wrapper around google-generativeai for code generation.
Supports both the legacy google.generativeai and new google-genai SDK.
"""
import os
import time
import logging
import warnings
from typing import Optional

logger = logging.getLogger("bugsage.gemini")

# Suppress FutureWarning from the deprecated google.generativeai SDK
warnings.filterwarnings("ignore", category=FutureWarning, module="google")

GENAI_AVAILABLE = False
USE_NEW_SDK = False

try:
    # Try new google-genai SDK first
    from google import genai as new_genai
    from google.genai import types as genai_types
    USE_NEW_SDK = True
    GENAI_AVAILABLE = True
except ImportError:
    pass

if not GENAI_AVAILABLE:
    try:
        import google.generativeai as genai
        GENAI_AVAILABLE = True
    except ImportError:
        pass


class GeminiClient:
    """Manages Gemini API calls with retry logic and fallback models."""

    def __init__(self, api_key: Optional[str] = None,
                 model_name: str = "gemini-1.5-pro",
                 fallback_model: Optional[str] = None,
                 temperature: float = 0.2,
                 max_output_tokens: int = 8192):
        if not GENAI_AVAILABLE:
            raise ImportError("google-generativeai not installed. Run: pip install google-generativeai")

        self.api_key = api_key or os.getenv("GOOGLE_API_KEY", "")
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY not set. Add it to your .env file.")

        self.model_name = model_name
        self.fallback_model = fallback_model or "gemini-1.5-flash"
        self.temperature = temperature
        self.max_output_tokens = max_output_tokens
        self._quota_exhausted = False
        self._current_model = model_name

        if USE_NEW_SDK:
            self._client = new_genai.Client(api_key=self.api_key)
        else:
            import google.generativeai as _genai
            _genai.configure(api_key=self.api_key)
            self._legacy_model = _genai.GenerativeModel(
                model_name=model_name,
                generation_config=_genai.types.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_output_tokens,
                ),
            )

    def generate(self, prompt: str, max_retries: int = 5) -> str:
        """Send a prompt and return the text response, with retry on rate-limit and service errors."""
        last_error = None
        
        for attempt in range(max_retries):
            try:
                if USE_NEW_SDK:
                    response = self._client.models.generate_content(
                        model=self._current_model,
                        contents=prompt,
                        config=genai_types.GenerateContentConfig(
                            temperature=self.temperature,
                            max_output_tokens=self.max_output_tokens,
                        ),
                    )
                    return response.text
                else:
                    # Reinitialize legacy model with current model name if switched
                    if self._current_model != self.model_name:
                        import google.generativeai as _genai
                        _genai.configure(api_key=self.api_key)
                        model = _genai.GenerativeModel(
                            model_name=self._current_model,
                            generation_config=_genai.types.GenerationConfig(
                                temperature=self.temperature,
                                max_output_tokens=self.max_output_tokens,
                            ),
                        )
                    else:
                        model = self._legacy_model
                    response = model.generate_content(prompt)
                    return response.text
            except Exception as e:
                last_error = e
                err_str = str(e).lower()
                
                # Check for quota exhaustion
                is_quota_error = any(keyword in err_str for keyword in ["quota", "429", "resource_exhausted"])
                is_transient = any(keyword in err_str for keyword in ["rate", "503", "unavailable", "high demand"])
                
                if is_quota_error or is_transient:
                    # If primary model hit quota, try fallback
                    if is_quota_error and self._current_model == self.model_name and self.fallback_model != self.model_name:
                        self._quota_exhausted = True
                        logger.warning(f"🔄 Primary model ({self.model_name}) quota exceeded. Switching to fallback: {self.fallback_model}")
                        self._current_model = self.fallback_model
                        continue  # Retry with fallback model
                    
                    # Calculate wait time
                    if is_quota_error:
                        # Longer waits for quota: 10s, 30s, 60s, 120s, 240s
                        wait = min(10 * (2 ** attempt), 240)
                        logger.warning(f"⏳ Quota limit hit. Waiting {wait}s before retry {attempt+1}/{max_retries}...")
                    else:
                        # Shorter waits for transient errors: 5s, 10s, 20s, 40s, 80s
                        wait = min(5 * (2 ** attempt), 80)
                        logger.warning(f"🔄 Transient error. Retrying in {wait}s (attempt {attempt+1}/{max_retries})...")
                    
                    time.sleep(wait)
                else:
                    # Non-retryable error
                    raise
        
        # Final error message
        if self._quota_exhausted:
            error_msg = (
                f"Gemini API quota exhausted after {max_retries} retries. "
                f"Tried models: {self.model_name} → {self.fallback_model}. "
                f"Check your quota at https://aistudio.google.com/apikey or upgrade to paid plan."
            )
        else:
            error_msg = f"Gemini API failed after {max_retries} retries: {last_error}"
        
        raise RuntimeError(error_msg)


# Singleton
_client: Optional[GeminiClient] = None


def get_client(**kwargs) -> GeminiClient:
    global _client
    if _client is None:
        _client = GeminiClient(**kwargs)
    return _client
