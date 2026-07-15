from datetime import timedelta
from uuid import uuid4

import pytest

from app.worker import HANDLERS, handles, retry_delay


def test_outbox_handler_topics_are_unique():
    topic = f"test.{uuid4()}"

    @handles(topic)
    async def first(_payload):
        return None

    try:
        with pytest.raises(RuntimeError, match="Duplicate outbox handler"):
            handles(topic)(first)
    finally:
        HANDLERS.pop(topic, None)


def test_outbox_retry_backoff_is_bounded():
    assert retry_delay(1) == timedelta(seconds=10)
    assert retry_delay(3) == timedelta(seconds=40)
    assert retry_delay(100) == timedelta(hours=1)
