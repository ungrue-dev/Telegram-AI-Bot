from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from telegram.ext import ConversationHandler

from telegram_ai_bot import llm


class FakeReply:
    def __init__(self):
        self.replies = []

    async def reply_text(self, text, **kwargs):
        self.replies.append((text, kwargs))


class FakeAsyncClient:
    def __init__(self, response):
        self.response = response

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def post(self, url, headers, json):
        return self.response


@pytest.mark.asyncio
async def test_api_helper_returns_json(monkeypatch):
    response = SimpleNamespace(
        raise_for_status=lambda: None,
        json=lambda: {"choices": [{"message": {"content": "Explanation"}}]},
    )

    monkeypatch.setattr(
        "telegram_ai_bot.llm.httpx.AsyncClient",
        lambda *args, **kwargs: FakeAsyncClient(response),
    )

    result = await llm.api_helper(
        "https://openrouter.example/api",
        {"model": "test", "messages": []},
        "test-key",
    )

    assert result["choices"][0]["message"]["content"] == "Explanation"


@pytest.mark.asyncio
async def test_api_helper_raises_for_http_error(monkeypatch):
    request = httpx.Request("POST", "https://openrouter.example/api")

    def raise_for_status():
        raise httpx.HTTPStatusError(
            "unauthorized",
            request=request,
            response=httpx.Response(401, request=request),
        )

    response = SimpleNamespace(raise_for_status=raise_for_status)

    monkeypatch.setattr(
        "telegram_ai_bot.llm.httpx.AsyncClient",
        lambda *args, **kwargs: FakeAsyncClient(response),
    )

    with pytest.raises(httpx.HTTPStatusError):
        await llm.api_helper(
            "https://openrouter.example/api",
            {"model": "test", "messages": []},
            "invalid-key",
        )


@pytest.mark.asyncio
async def test_receive_code_ends_when_api_key_is_missing(monkeypatch):
    monkeypatch.delenv("OPEN_ROUTER_KEY", raising=False)
    reply = FakeReply()
    update = SimpleNamespace(
        message=SimpleNamespace(text="print('hello')", reply_text=reply.reply_text),
        effective_user=SimpleNamespace(id=123),
    )

    result = await llm.receive_code(update, SimpleNamespace())

    assert result == ConversationHandler.END
    assert reply.replies[0][0] == "On it!"
    assert "API key is not set" in reply.replies[-1][0]


@pytest.mark.asyncio
async def test_receive_url_ends_when_api_key_is_missing(monkeypatch):
    monkeypatch.delenv("OPEN_ROUTER_KEY", raising=False)
    reply = FakeReply()
    update = SimpleNamespace(
        message=SimpleNamespace(
            text="https://example.com", reply_text=reply.reply_text
        ),
        effective_user=SimpleNamespace(id=123),
    )

    result = await llm.receive_url(update, SimpleNamespace())

    assert result == ConversationHandler.END
    assert "API key" in reply.replies[-1][0]


@pytest.mark.asyncio
async def test_receive_url_sends_scraped_text_to_api_helper(monkeypatch):
    monkeypatch.setenv("OPEN_ROUTER_KEY", "test-key")
    reply = FakeReply()
    update = SimpleNamespace(
        message=SimpleNamespace(
            text="https://example.com", reply_text=reply.reply_text
        ),
        effective_user=SimpleNamespace(id=123),
    )

    api_calls = []

    async def fake_api_helper(url, payload, api_key):
        api_calls.append((url, payload, api_key))
        return {"choices": [{"message": {"content": "Page summary"}}]}

    with (
        patch.object(llm, "get_page", AsyncMock(return_value="Clean page text")),
        patch.object(llm, "api_helper", fake_api_helper),
    ):
        result = await llm.receive_url(update, SimpleNamespace())

    assert result == ConversationHandler.END
    assert api_calls[0][1]["messages"][0]["content"] == "Clean page text"
    assert api_calls[0][2] == "test-key"
    assert reply.replies[-1][0] == "Page summary"


@pytest.mark.asyncio
async def test_receive_url_ends_when_page_fetch_fails(monkeypatch):
    monkeypatch.setenv("OPEN_ROUTER_KEY", "test-key")
    reply = FakeReply()
    update = SimpleNamespace(
        message=SimpleNamespace(text="http://localhost", reply_text=reply.reply_text),
        effective_user=SimpleNamespace(id=123),
    )

    with patch.object(
        llm, "get_page", AsyncMock(side_effect=ValueError("Invalid URL"))
    ):
        result = await llm.receive_url(update, SimpleNamespace())

    assert result == ConversationHandler.END
    assert "Failed to get the web page" in reply.replies[-1][0]
