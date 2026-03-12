"""Tests for the LLM service abstraction layer.

Verifies that LLMService wraps LiteLLM correctly, supports provider
swapping via model string configuration, and propagates exceptions.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestLLMServiceInstantiation:
    """Test LLMService initialization with default and explicit models."""

    def test_instantiates_with_default_model_from_settings(self):
        """LLMService uses settings.llm_default_model when no model is provided."""
        from hackeragent.llm.service import LLMService

        service = LLMService()
        assert service.default_model == "anthropic/claude-sonnet-4-20250514"

    def test_instantiates_with_explicit_model_override(self):
        """LLMService accepts an explicit model that overrides the settings default."""
        from hackeragent.llm.service import LLMService

        service = LLMService(default_model="openai/gpt-4o")
        assert service.default_model == "openai/gpt-4o"


class TestLLMServiceComplete:
    """Test the complete() method delegates to litellm.acompletion."""

    @pytest.fixture
    def mock_response(self):
        """Create a mock LiteLLM response object."""
        response = MagicMock()
        response.choices = [MagicMock()]
        response.choices[0].message.content = "test response"
        return response

    @pytest.fixture
    def service(self):
        from hackeragent.llm.service import LLMService

        return LLMService()

    async def test_complete_calls_acompletion_with_correct_params(
        self, service, mock_response
    ):
        """complete() calls litellm.acompletion with model, messages, temperature, max_tokens."""
        messages = [{"role": "user", "content": "Hello"}]

        with patch("hackeragent.llm.service.acompletion", new_callable=AsyncMock) as mock_acompletion:
            mock_acompletion.return_value = mock_response
            result = await service.complete(messages)

            mock_acompletion.assert_called_once_with(
                model="anthropic/claude-sonnet-4-20250514",
                messages=messages,
                temperature=0.7,
                max_tokens=4096,
            )
            assert result == "test response"

    async def test_complete_with_custom_params(self, service, mock_response):
        """complete() forwards custom temperature and max_tokens."""
        messages = [{"role": "user", "content": "Hello"}]

        with patch("hackeragent.llm.service.acompletion", new_callable=AsyncMock) as mock_acompletion:
            mock_acompletion.return_value = mock_response
            result = await service.complete(
                messages, model="openai/gpt-4o", temperature=0.3, max_tokens=2048
            )

            mock_acompletion.assert_called_once_with(
                model="openai/gpt-4o",
                messages=messages,
                temperature=0.3,
                max_tokens=2048,
            )
            assert result == "test response"

    async def test_complete_returns_response_text(self, service, mock_response):
        """complete() extracts and returns choices[0].message.content."""
        messages = [{"role": "user", "content": "Hello"}]

        with patch("hackeragent.llm.service.acompletion", new_callable=AsyncMock) as mock_acompletion:
            mock_acompletion.return_value = mock_response
            result = await service.complete(messages)
            assert result == "test response"


class TestLLMServiceCompleteJSON:
    """Test the complete_json() method uses response_format."""

    @pytest.fixture
    def mock_response(self):
        response = MagicMock()
        response.choices = [MagicMock()]
        response.choices[0].message.content = '{"key": "value"}'
        return response

    @pytest.fixture
    def service(self):
        from hackeragent.llm.service import LLMService

        return LLMService()

    async def test_complete_json_passes_response_format(self, service, mock_response):
        """complete_json() calls acompletion with response_format=json_object."""
        messages = [{"role": "user", "content": "Return JSON"}]

        with patch("hackeragent.llm.service.acompletion", new_callable=AsyncMock) as mock_acompletion:
            mock_acompletion.return_value = mock_response
            result = await service.complete_json(messages)

            mock_acompletion.assert_called_once_with(
                model="anthropic/claude-sonnet-4-20250514",
                messages=messages,
                temperature=0.7,
                max_tokens=4096,
                response_format={"type": "json_object"},
            )
            assert result == '{"key": "value"}'


class TestProviderSwap:
    """Test that provider is swappable via model string configuration."""

    async def test_provider_swap_via_model_string(self):
        """Changing model to openai/gpt-4o routes to OpenAI (mock verifies model param)."""
        from hackeragent.llm.service import LLMService

        service = LLMService(default_model="openai/gpt-4o")
        messages = [{"role": "user", "content": "Hello"}]

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "openai response"

        with patch("hackeragent.llm.service.acompletion", new_callable=AsyncMock) as mock_acompletion:
            mock_acompletion.return_value = mock_response
            result = await service.complete(messages)

            mock_acompletion.assert_called_once_with(
                model="openai/gpt-4o",
                messages=messages,
                temperature=0.7,
                max_tokens=4096,
            )
            assert result == "openai response"


class TestExceptionPropagation:
    """Test that LiteLLM exceptions propagate without being swallowed."""

    @pytest.fixture
    def service(self):
        from hackeragent.llm.service import LLMService

        return LLMService()

    async def test_complete_propagates_authentication_error(self, service):
        """AuthenticationError from LiteLLM propagates up to caller."""
        from litellm.exceptions import AuthenticationError

        messages = [{"role": "user", "content": "Hello"}]

        with patch("hackeragent.llm.service.acompletion", new_callable=AsyncMock) as mock_acompletion:
            mock_acompletion.side_effect = AuthenticationError(
                message="Invalid API key",
                llm_provider="anthropic",
                model="anthropic/claude-sonnet-4-20250514",
            )
            with pytest.raises(AuthenticationError):
                await service.complete(messages)

    async def test_complete_propagates_rate_limit_error(self, service):
        """RateLimitError from LiteLLM propagates up to caller."""
        from litellm.exceptions import RateLimitError

        messages = [{"role": "user", "content": "Hello"}]

        with patch("hackeragent.llm.service.acompletion", new_callable=AsyncMock) as mock_acompletion:
            mock_acompletion.side_effect = RateLimitError(
                message="Rate limit exceeded",
                llm_provider="anthropic",
                model="anthropic/claude-sonnet-4-20250514",
            )
            with pytest.raises(RateLimitError):
                await service.complete(messages)


class TestModelConfigs:
    """Test MODEL_CONFIGS provides task-to-model mapping structure."""

    def test_model_configs_is_dict(self):
        """MODEL_CONFIGS is a dictionary mapping task types to model strings."""
        from hackeragent.llm.config import MODEL_CONFIGS

        assert isinstance(MODEL_CONFIGS, dict)

    def test_model_configs_has_default(self):
        """MODEL_CONFIGS has a 'default' key."""
        from hackeragent.llm.config import MODEL_CONFIGS

        assert "default" in MODEL_CONFIGS

    def test_model_configs_has_expected_tasks(self):
        """MODEL_CONFIGS has task type keys for ideation, code_generation, analysis, etc."""
        from hackeragent.llm.config import MODEL_CONFIGS

        expected_keys = {"default", "ideation", "code_generation", "analysis", "boilerplate", "writeup"}
        assert expected_keys.issubset(set(MODEL_CONFIGS.keys()))

    def test_model_configs_values_are_strings(self):
        """All MODEL_CONFIGS values are model strings."""
        from hackeragent.llm.config import MODEL_CONFIGS

        for key, value in MODEL_CONFIGS.items():
            assert isinstance(value, str), f"MODEL_CONFIGS[{key!r}] should be a string"

    def test_model_configs_importable_from_package(self):
        """MODEL_CONFIGS is importable from hackeragent.llm."""
        from hackeragent.llm import MODEL_CONFIGS

        assert MODEL_CONFIGS is not None
