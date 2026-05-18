"""LLM provider abstraction for AI-based subjective evaluation.

Supports a mock provider (key-point matching) for development and testing,
with a clean interface for plugging in real LLM providers (OpenAI, Anthropic, etc.).
"""

import json
import os


class BaseProvider:
    """Abstract base class for AI evaluation providers."""

    def evaluate(self, prompt, config=None):
        """Send a prompt to the AI provider and return structured evaluation.

        Args:
            prompt: The fully rendered evaluation prompt string.
            config: Optional config dict with provider-specific settings.

        Returns:
            Dict with: awarded_marks, correctness, matched_key_points,
            missing_key_points, ai_comment, improvement_area, weak_topic,
            evaluation_confidence.

        Raises:
            NotImplementedError: Subclasses must implement this method.
        """
        raise NotImplementedError

    @property
    def name(self):
        """Return the provider name for logging/debugging."""
        return self.__class__.__name__


class MockProvider(BaseProvider):
    """Mock provider that returns a fixed evaluation for testing.

    When used with the subjective evaluator, the evaluator's own key-point
    matching logic runs instead of calling this provider. This provider
    exists as a pass-through placeholder for the provider interface.
    """

    def evaluate(self, prompt, config=None):
        return {
            "awarded_marks": 0,
            "correctness": "incorrect",
            "matched_key_points": [],
            "missing_key_points": [],
            "ai_comment": "Mock provider: evaluation done via key-point matching.",
            "improvement_area": "",
            "weak_topic": None,
            "evaluation_confidence": 0.5,
        }

    @property
    def name(self):
        return "mock"


class LLMProvider(BaseProvider):
    """Generic LLM provider that calls an API endpoint.

    This is a template for real provider implementations. In production,
    subclass this or use it directly with appropriate API configuration.
    """

    def __init__(self, api_url=None, api_key_env="AI_API_KEY", model=None):
        self.api_url = api_url or ""
        self.api_key_env = api_key_env
        self.model = model or "default"

    def evaluate(self, prompt, config=None):
        """Call the LLM API and parse the JSON response.

        In production, this would make an HTTP request to the AI provider.
        For now, raises NotImplementedError to indicate real API is not configured.
        """
        api_key = os.environ.get(self.api_key_env)
        if not api_key:
            raise RuntimeError(
                f"AI provider API key not found in environment variable '{self.api_key_env}'. "
                "Set the environment variable or use the mock provider."
            )

        # Placeholder for actual API call
        # In production, this would use requests/httpx to call the API
        raise NotImplementedError(
            f"Real LLM API call not yet implemented. "
            f"Configure api_url='{self.api_url}', model='{self.model}'."
        )

    @property
    def name(self):
        return f"llm:{self.model}"


def create_provider(config=None):
    """Factory function to create the appropriate AI provider.

    Args:
        config: Config dict. Uses 'ai_provider' key to determine provider type.
            Supported values: 'mock' (default), 'llm'.

    Returns:
        An instance of BaseProvider.
    """
    if config is None:
        return MockProvider()

    provider_type = config.get("ai_provider", "mock")

    if provider_type == "mock":
        return MockProvider()
    elif provider_type == "llm":
        return LLMProvider(
            api_url=config.get("ai_api_url", ""),
            api_key_env=config.get("ai_api_key_env", "AI_API_KEY"),
            model=config.get("ai_model", "default"),
        )
    else:
        # Unknown provider, fall back to mock
        return MockProvider()


def parse_ai_response(response_text):
    """Parse a JSON response string from an LLM into an evaluation dict.

    Args:
        response_text: Raw string response from the LLM (should be JSON).

    Returns:
        Dict with evaluation fields, or a fallback error dict.
    """
    try:
        # Try to extract JSON from the response (LLMs sometimes wrap in markdown)
        text = response_text.strip()
        if text.startswith("```"):
            # Strip markdown code fences
            lines = text.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            text = "\n".join(lines)

        result = json.loads(text)

        # Validate required fields
        required = {
            "awarded_marks", "correctness", "ai_comment", "evaluation_confidence"
        }
        if not required.issubset(result.keys()):
            missing = required - result.keys()
            return _parse_error_result(f"Missing required fields: {missing}")

        return result

    except (json.JSONDecodeError, ValueError) as e:
        return _parse_error_result(f"Failed to parse AI response: {e}")


def _parse_error_result(error_msg):
    """Return a fallback evaluation dict when AI response parsing fails."""
    return {
        "awarded_marks": 0,
        "correctness": "incorrect",
        "matched_key_points": [],
        "missing_key_points": [],
        "ai_comment": f"AI response parse error: {error_msg}",
        "improvement_area": "",
        "weak_topic": None,
        "evaluation_confidence": 0.0,
    }
