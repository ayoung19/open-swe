import logging

import httpx2
from markdownify import markdownify

from openswe.tools.mcp_exposure import expose_mcp
from openswe.utils.url_safety import UnsafeUrlError, request_with_safe_redirects

logger = logging.getLogger(__name__)

FETCH_URL_MAX_CHARS = 100_000


@expose_mcp()
async def fetch_url(url: str, timeout: int = 30) -> dict[str, str | int]:
    """Implement the `fetch_url` tool."""
    try:
        async with httpx2.AsyncClient(timeout=timeout) as client:
            response = await request_with_safe_redirects(
                client,
                "GET",
                url,
                headers={"User-Agent": "Mozilla/5.0 (compatible; DeepAgents/1.0)"},
            )
            response.raise_for_status()

            content_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            if content_type in {"text/html", "application/xhtml+xml"}:
                try:
                    markdown_content = markdownify(response.text)
                except RecursionError as exc:
                    logger.warning("HTML conversion exceeded recursion limit", exc_info=exc)
                    return {
                        "error": (
                            f"fetch_url could not convert {content_type}: HTML nesting exceeded "
                            "the recursion limit. Download it with execute using curl, then "
                            "convert it in the sandbox."
                        ),
                        "content_type": content_type,
                        "content_length": len(response.content),
                        "url": str(response.url),
                        "status_code": response.status_code,
                    }
            elif (
                content_type.startswith("text/")
                or content_type == "application/json"
                or content_type.endswith("+json")
            ):
                markdown_content = response.text
            else:
                return {
                    "error": (
                        f"fetch_url cannot read {content_type or 'unknown content type'}. "
                        "Download it with execute using curl, then convert it in the sandbox."
                    ),
                    "content_type": content_type,
                    "content_length": len(response.content),
                    "url": str(response.url),
                    "status_code": response.status_code,
                }

        if len(markdown_content) > FETCH_URL_MAX_CHARS:
            markdown_content = (
                markdown_content[:FETCH_URL_MAX_CHARS] + "\n... [content truncated: "
                f"{FETCH_URL_MAX_CHARS}/{len(markdown_content)} chars]\n"
            )

        return {
            "url": str(response.url),
            "markdown_content": markdown_content,
            "status_code": response.status_code,
            "content_length": len(markdown_content),
        }
    except UnsafeUrlError as exc:
        return {"error": str(exc), "status_code": 0, "url": exc.url}
    except httpx2.HTTPError as e:
        return {"error": f"Fetch URL error: {e!s}", "url": url}
