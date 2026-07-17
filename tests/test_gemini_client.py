"""
Tests GeminiClient's retry logic WITHOUT ever calling the real API —
we substitute a fake version of the underlying SDK call.
"""

from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from bot.ai.gemini_client import GeminiClient
from google.genai import errors as genai_errors


async def test_generate_reply_returns_text_on_success():
    client = GeminiClient(api_key="fake-key-not-used")

    fake_response = MagicMock()
    fake_response.text = "Hello from Gemini!"

    # Patch the actual SDK call so no real network request happens.
    with patch.object(client._client.models, "generate_content", return_value=fake_response):
        reply = await client.generate_reply(history=[], user_message="Hi")

    assert reply == "Hello from Gemini!"


async def test_generate_reply_raises_after_exhausting_retries():
    client = GeminiClient(api_key="fake-key-not-used")

    # Simulate the SDK always failing with a rate-limit-style error.
    fake_error = genai_errors.APIError("429 simulated rate limit", response=MagicMock())

    with patch.object(client._client.models, "generate_content", side_effect=fake_error):
        with patch("bot.ai.gemini_client.asyncio.sleep", new_callable=AsyncMock):
            # ^ patch sleep so this test runs instantly instead of
            # actually waiting through real exponential backoff delays
            with pytest.raises(RuntimeError, match="currently unavailable"):
                await client.generate_reply(history=[], user_message="Hi")