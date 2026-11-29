import logging
import re

from bs4 import BeautifulSoup
from httpx import AsyncClient

logger = logging.getLogger(__name__)


async def get_page(url: str) -> str:
    if "localhost" in url or "127.0.0.1" in url:
        logger.error("Invalid URL: %s", url)
        raise ValueError("Invalid URL")
    logger.info("Fetching page: %s", url)
    async with AsyncClient() as client:
        response = await client.get(url)
        logger.info("Received response for page: %s", url)
        response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    logger.info("Parsing page: %s", url)
    for element in soup(["script", "style", "noscript"]):
        element.decompose()

    text = soup.get_text(" ", strip=True)
    text = re.sub(r"\s+([,.!?;])", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()
