import pytest

from app.models.user import User
from app.modules.platform.application.idempotency import IdempotencyConflict, reserve_command


@pytest.mark.asyncio
async def test_idempotency_replays_same_command_and_rejects_key_reuse(db_session):
    user = User(username="operator", email="operator@example.com", password_hash="test", is_active=True)
    db_session.add(user)
    await db_session.flush()

    first, is_new = await reserve_command(db_session, actor_id=user.id, scope="inventory.issue", key="a-valid-command-key", payload={"quantity": "2.500"})
    replay, replay_is_new = await reserve_command(db_session, actor_id=user.id, scope="inventory.issue", key="a-valid-command-key", payload={"quantity": "2.500"})

    assert is_new is True
    assert replay_is_new is False
    assert replay.id == first.id
    with pytest.raises(IdempotencyConflict):
        await reserve_command(db_session, actor_id=user.id, scope="inventory.issue", key="a-valid-command-key", payload={"quantity": "3.000"})
