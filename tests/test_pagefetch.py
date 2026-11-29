from unittest.mock import patch

import httpx
import pytest

from telegram_ai_bot.pagefetch import get_page


class FakeResponse:
    def __init__(self, text: str, status_code: int = 200):
        self.text = text
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            request = httpx.Request("GET", "https://example.com")
            raise httpx.HTTPStatusError(
                "request failed",
                request=request,
                response=httpx.Response(self.status_code, request=request),
            )


class FakeAsyncClient:
    def __init__(self, response: FakeResponse):
        self.response = response

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def get(self, url: str):
        return self.response


@pytest.mark.asyncio
async def test_get_page_rejects_localhost():
    with pytest.raises(ValueError, match="Invalid URL"):
        await get_page("http://localhost/page")


@pytest.mark.asyncio
async def test_get_page_rejects_loopback_address():
    with pytest.raises(ValueError, match="Invalid URL"):
        await get_page("http://127.0.0.1/page")


@pytest.mark.asyncio
async def test_get_page_removes_script_style_and_noscript():
    html = """
    <html>
      <head><style>.hidden { display: none; }</style></head>
      <body>
        <p>Hello <strong>world</strong>.</p>
        <script>alert('test')</script>
        <noscript>Enable JavaScript</noscript>
      </body>
    </html>
    """

    with patch(
        "telegram_ai_bot.pagefetch.AsyncClient",
        return_value=FakeAsyncClient(FakeResponse(html)),
    ):
        result = await get_page("https://example.com")

    assert "Hello world." in result
    assert "alert" not in result
    assert "Enable JavaScript" not in result


@pytest.mark.asyncio
async def test_get_page_propagates_http_status_error():
    with (
        patch(
            "telegram_ai_bot.pagefetch.AsyncClient",
            return_value=FakeAsyncClient(FakeResponse("", status_code=404)),
        ),
        pytest.raises(httpx.HTTPStatusError),
    ):
        await get_page("https://example.com/missing")
