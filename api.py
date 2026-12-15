import asyncio
import logging
import math
import re
from typing import Literal

import litellm
from fastapi import HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from config import get_gemini_api_key
from crew import run_content_crew

litellm.suppress_debug_info = True
logger = logging.getLogger(__name__)


def _retry_delay_seconds(error: Exception) -> float:
    match = re.search(r"try again in ([0-9]+(?:\.[0-9]+)?)s", str(error), re.IGNORECASE)
    if match:
        return math.ceil(float(match.group(1))) + 2
    return 10


class GenerateRequest(BaseModel):
    model: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    audience: str = Field(min_length=1)
    tone: Literal["Informative", "Academic", "Professional", "Accessible"]
    word_count: int = Field(ge=500, le=2500)


class GenerateResponse(BaseModel):
    article: str
    research: str
    outline: str
    review: str
    report: str


async def generate_content(request: GenerateRequest) -> GenerateResponse:
    if not get_gemini_api_key():
        raise HTTPException(
            status_code=400,
            detail="GEMINI_API_KEY is missing. Add it to .env and restart the app.",
        )

    for attempt in range(2):
        try:
            result = await run_in_threadpool(
                run_content_crew,
                request.topic,
                request.audience,
                request.tone,
                request.word_count,
                request.model,
            )
            break
        except Exception as exc:
            status_code = getattr(exc, "status_code", None)
            is_rate_limit = (
                status_code == 429
                or "429" in str(exc)
                or "RateLimit" in str(exc)
            )
            if is_rate_limit and attempt == 0:
                await asyncio.sleep(_retry_delay_seconds(exc))
                continue
            is_unavailable = status_code == 503 or "503" in str(exc) or "UNAVAILABLE" in str(exc)
            if is_unavailable and attempt == 0:
                await asyncio.sleep(10)
                continue

            logger.exception("Content generation failed")
            if status_code == 401 or "401" in str(exc) or "Invalid API Key" in str(exc):
                raise HTTPException(
                    status_code=401,
                    detail="Gemini rejected the API key. Update GEMINI_API_KEY in .env and restart the app.",
                ) from exc
            if is_rate_limit:
                raise HTTPException(
                    status_code=429,
                    detail="Gemini rate limit reached. Wait a moment, then try again.",
                ) from exc
            if is_unavailable:
                raise HTTPException(
                    status_code=503,
                    detail="Gemini is temporarily unavailable due to high demand. Try again shortly.",
                ) from exc
            raise HTTPException(
                status_code=500,
                detail="The content team could not complete this run.",
            ) from exc

    return GenerateResponse(**result)
