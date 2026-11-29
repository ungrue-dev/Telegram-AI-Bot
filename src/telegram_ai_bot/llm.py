import logging
import os

import httpx
from dotenv import load_dotenv
from telegram.constants import ParseMode
from telegram.ext import ConversationHandler

from .pagefetch import get_page

load_dotenv()
WAITING_FOR_CODE = 1
WAITING_FOR_URL = 1

logger = logging.getLogger(__name__)


async def explain(update, context):
    await update.message.reply_text("Please provide the code you want me to explain.")
    logger.info("Explain command received from user %s", update.effective_user.id)
    return WAITING_FOR_CODE


async def receive_code(update, context):
    message = update.message.text
    await update.message.reply_text("On it!")
    logger.info("Recieved code from user %s", update.effective_user.id)
    API_KEY = os.getenv("OPEN_ROUTER_KEY")

    if not API_KEY:
        logger.error("Missing OPEN_ROUTER_KEY")
        await update.message.reply_text(
            "Error: Failed to get AI response. API key is not set."
        )
        return ConversationHandler.END

    payload = {
        "model": "deepseek/deepseek-v4.1-flash-1017",
        "messages": [
            {"role": "user", "content": f"{message}"},
            {
                "role": "system",
                "content": "You are a professional programmer, explain the give code in simple terms, use markdown of Telegram V2.0 to format the response, and provide a code block with the explanation.",
            },
        ],
    }

    logger.info(
        "Sending request to OpenRouter API for user %s", update.effective_user.id
    )

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                url="https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {API_KEY}",
                },
                json=payload,
            )
    except httpx.HTTPError as e:
        logger.error("Failed to send request to OpenRouter API: %s", str(e))
        await update.message.reply_text("Failed to send request to OpenRouter API.")
        return ConversationHandler.END

    if response.status_code == 200:
        data = response.json()
        explanation = data["choices"][0]["message"]["content"]
        logger.info("AI response: delivered")
        await update.message.reply_text(explanation, parse_mode=ParseMode.MARKDOWN_V2)
    else:
        logger.error("Failed to get AI response: %s", response.text)
        await update.message.reply_text("Failed to get AI response.")
    return ConversationHandler.END


async def cancel(update, context):
    await update.message.reply_text("Operation cancelled.")
    logger.info("Cancel command received from user %s", update.effective_user.id)
    return ConversationHandler.END


async def start_scrape(update, context):
    logger.info("Scrape command received from user %s", update.effective_user.id)
    await update.message.reply_text(
        "Please provide the URL of the web page you want me to scrape."
    )
    return WAITING_FOR_URL


async def receive_url(update, context):
    logger.info("Received URL from user %s", update.effective_user.id)
    url = update.message.text
    api_key = os.getenv("OPEN_ROUTER_KEY")

    if not api_key:
        logger.error("Missing OPEN_ROUTER_KEY")
        await update.message.reply_text("The OpenRouter API key is not configured.")
        return ConversationHandler.END

    try:
        page_text = await get_page(url)
    except (ValueError, httpx.HTTPError) as e:
        logger.error("Failed to get page: %s", str(e))
        await update.message.reply_text("Failed to get the web page.")
        return ConversationHandler.END

    payload = {
        "model": "deepseek/deepseek-v4.1-flash-1017",
        "messages": [
            {"role": "user", "content": page_text},
            {
                "role": "system",
                "content": "You are a professional web developer, explain the contents of the given web page scrapings in simple terms, focus only on the contents. If the content is not available, provide an apology if it's not available. Do not focus on the structure or layout. Use markdown of Telegram V2.0 to format the response, double-check all markdown syntax.",
            },
        ],
    }

    logger.info(
        "Sending request to OpenRouter API for user %s", update.effective_user.id
    )
    try:
        data = await api_helper(
            "https://openrouter.ai/api/v1/chat/completions",
            payload,
            api_key,
        )
    except httpx.HTTPError as e:
        logger.error("Failed to send request to OpenRouter API: %s", str(e))
        await update.message.reply_text("Failed to send request to OpenRouter API.")
        return ConversationHandler.END

    logger.info("Received response for user %s", update.effective_user.id)
    try:
        explanation = data["choices"][0]["message"]["content"]
    except KeyError, IndexError, TypeError:
        logger.error("OpenRouter returned an unexpected response")
        await update.message.reply_text("Failed to get AI response.")
        return ConversationHandler.END

    await update.message.reply_text(explanation, parse_mode=ParseMode.MARKDOWN_V2)
    logger.info("AI response: delivered")
    return ConversationHandler.END


async def http_helper(url: str) -> str:
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()
        return response.text
    except httpx.RequestError as e:
        logger.error("HTTP request failed: %s", str(e))
        raise
    except httpx.HTTPStatusError as e:
        logger.error("HTTP error occurred: %s", str(e))
        raise


async def api_helper(url: str, payload: dict, api_key: str) -> dict:
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url=url,
                headers={"Authorization": f"Bearer {api_key}"},
                json=payload,
            )
            response.raise_for_status()
        return response.json()
    except httpx.RequestError as e:
        logger.error("HTTP request failed: %s", str(e))
        raise
    except httpx.HTTPStatusError as e:
        logger.error("HTTP error occurred: %s", str(e))
        raise
