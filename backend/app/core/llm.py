import asyncio
import json
import logging
from typing import Any, Optional
from google import genai
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception

logger = logging.getLogger("intelliroute.llm")

_genai_client = None


def create_client(api_key: str) -> genai.Client:
    """Creates a real Google GenAI client instance."""
    return genai.Client(api_key=api_key)


def get_genai_client(api_key: str) -> genai.Client:
    """Returns a singleton real Google GenAI client instance."""
    global _genai_client
    if _genai_client is None:
        _genai_client = create_client(api_key=api_key)
    return _genai_client


def _should_retry_gemini(e: Exception) -> bool:
    err_msg = str(e).lower()
    if "requestsperday" in err_msg.replace("_", "").replace("-", "") or "requests per day" in err_msg:
        print("Daily request limit exceeded. Skipping retries.")
        return False
    if "429" in err_msg or "resource_exhausted" in err_msg or "503" in err_msg or "unavailable" in err_msg:
        return True
    return False


@retry(
    stop=stop_after_attempt(6),
    wait=wait_exponential(multiplier=1.5, min=4, max=60),
    retry=retry_if_exception(_should_retry_gemini),
    reraise=True,
)
async def _call_gemini_with_retry(
    client,
    model,
    contents,
    config=None,
    max_retries=3,
    initial_delay=5,
    tracker=None,
):
    # max_retries and initial_delay are ignored as we use tenacity now.
    aio_client = getattr(client, "aio", client)
    models = getattr(aio_client, "models", aio_client)
    res = models.generate_content(
        model=model,
        contents=contents,
        config=config,
    )
    if asyncio.iscoroutine(res):
        response = await res
    else:
        response = res

    if tracker and hasattr(response, "usage_metadata") and response.usage_metadata:
        tracker.add_usage(
            model,
            response.usage_metadata.prompt_token_count or 0,
            response.usage_metadata.candidates_token_count or 0,
        )
    return response


def _parse_json_response(text: str) -> Any:
    text = text.strip()
    if text.startswith("```"):
        nl_idx = text.find("\n")
        if nl_idx != -1:
            text = text[nl_idx + 1 :]
        else:
            text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()
    return json.loads(text)

