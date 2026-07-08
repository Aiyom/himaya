import httpx
import structlog

logger = structlog.get_logger()


async def send_slack_message(
    *,
    webhook_url: str,
    channel: str | None = None,
    text: str,
    blocks: list[dict] | None = None,
) -> bool:
    payload: dict = {"text": text}
    if channel:
        payload["channel"] = channel
    if blocks:
        payload["blocks"] = blocks

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(webhook_url, json=payload)
            if resp.status_code == 200:
                logger.info("slack_message_sent", channel=channel)
                return True
            logger.warning(
                "slack_send_failed",
                status=resp.status_code,
                body=resp.text[:200],
            )
            return False
    except Exception:
        logger.exception("slack_send_error")
        return False
