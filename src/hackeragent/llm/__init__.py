"""LLM abstraction layer for HackerAgent.

Provides a provider-agnostic interface to LLM APIs via LiteLLM,
with model routing configuration for different task types.

MODEL_CONFIGS is eagerly imported (no litellm dependency).
LLMService is lazily imported to avoid the litellm circular import
bug at module-load time (litellm 1.82.1).
"""

from hackeragent.llm.config import MODEL_CONFIGS


def __getattr__(name: str):
    if name == "LLMService":
        from hackeragent.llm.service import LLMService
        return LLMService
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["LLMService", "MODEL_CONFIGS"]
