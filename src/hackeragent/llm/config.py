"""Model routing configuration for LLM task types.

Maps task types to recommended LiteLLM model strings. This configuration
is consumed by the LLMService and will be used by Phase 4 (LLM-02) for
automatic task-based model routing.

Model strings follow LiteLLM's provider/model format:
  - "anthropic/claude-sonnet-4-20250514" -> Anthropic API
  - "openai/gpt-4o" -> OpenAI API
  - "openai/gpt-4o-mini" -> OpenAI API (smaller model)
"""

MODEL_CONFIGS: dict[str, str] = {
    "default": "anthropic/claude-sonnet-4-20250514",
    "ideation": "anthropic/claude-sonnet-4-20250514",
    "code_generation": "anthropic/claude-sonnet-4-20250514",
    "analysis": "openai/gpt-4o",
    "boilerplate": "openai/gpt-4o-mini",
    "writeup": "openai/gpt-4o-mini",
}
