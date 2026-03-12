"""LLM abstraction layer for HackerAgent.

Provides a provider-agnostic interface to LLM APIs via LiteLLM,
with model routing configuration for different task types.
"""

from hackeragent.llm.config import MODEL_CONFIGS
from hackeragent.llm.service import LLMService

__all__ = ["LLMService", "MODEL_CONFIGS"]
