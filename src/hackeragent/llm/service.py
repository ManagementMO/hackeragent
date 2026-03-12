"""Provider-agnostic LLM service wrapping LiteLLM.

LLMService provides a thin abstraction over LiteLLM's acompletion() function,
enabling provider-swappable LLM calls throughout HackerAgent. The provider is
determined entirely by the model string (e.g., "anthropic/claude-sonnet-4-20250514"
routes to Anthropic, "openai/gpt-4o" routes to OpenAI).

API keys are read directly from environment variables by LiteLLM:
  - ANTHROPIC_API_KEY for Anthropic models
  - OPENAI_API_KEY for OpenAI models
  - See LiteLLM docs for other providers

Exception handling: LiteLLM exceptions (AuthenticationError, RateLimitError, etc.)
propagate to the caller without being caught. Retry and fallback logic will be
added in Phase 9 (ORCH-02, LLM-03).
"""

from __future__ import annotations

from hackeragent.config import settings

# Deferred import to avoid litellm circular import bug (litellm 1.82.1).
# The top-level `from litellm import acompletion` triggers a circular import
# through litellm's utils submodule at module-load time.  We keep a module-level
# name so that existing test patches (`patch("hackeragent.llm.service.acompletion")`)
# continue to work: when a test patches the name before calling the method,
# _ensure_litellm() sees a non-None value and skips the real import.
acompletion = None


def _ensure_litellm():
    """Lazily import acompletion from litellm on first use."""
    global acompletion
    if acompletion is None:
        from litellm import acompletion as _acompletion
        acompletion = _acompletion


class LLMService:
    """Provider-agnostic LLM service wrapping LiteLLM.

    Args:
        default_model: LiteLLM model string (e.g., "anthropic/claude-sonnet-4-20250514").
            Falls back to settings.llm_default_model if not provided.

    Usage:
        service = LLMService()
        response = await service.complete([{"role": "user", "content": "Hello"}])

        # Override model per-call
        response = await service.complete(messages, model="openai/gpt-4o")

        # Get structured JSON output
        json_str = await service.complete_json([{"role": "user", "content": "Return JSON"}])
    """

    def __init__(self, default_model: str | None = None) -> None:
        self.default_model: str = default_model or settings.llm_default_model

    async def complete(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Send a completion request to the configured LLM provider.

        Args:
            messages: List of message dicts with "role" and "content" keys.
            model: LiteLLM model string override. Uses default_model if None.
            temperature: Sampling temperature (0.0-2.0). Default 0.7.
            max_tokens: Maximum tokens in response. Default 4096.

        Returns:
            The text content of the LLM response.

        Raises:
            litellm.exceptions.AuthenticationError: Invalid API key.
            litellm.exceptions.RateLimitError: Rate limit exceeded.
            litellm.exceptions.APIError: Other API errors.
        """
        _ensure_litellm()
        response = await acompletion(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content

    async def complete_json(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Send a completion request expecting JSON-formatted output.

        Same as complete() but adds response_format={"type": "json_object"}
        to instruct the LLM to return valid JSON.

        Args:
            messages: List of message dicts with "role" and "content" keys.
            model: LiteLLM model string override. Uses default_model if None.
            temperature: Sampling temperature (0.0-2.0). Default 0.7.
            max_tokens: Maximum tokens in response. Default 4096.

        Returns:
            JSON string from the LLM response.

        Raises:
            litellm.exceptions.AuthenticationError: Invalid API key.
            litellm.exceptions.RateLimitError: Rate limit exceeded.
            litellm.exceptions.APIError: Other API errors.
        """
        _ensure_litellm()
        response = await acompletion(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
        )
        return response.choices[0].message.content
