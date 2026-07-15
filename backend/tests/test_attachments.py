from io import BytesIO
from uuid import uuid4

import pytest

from app.main import app
from app.modules.platform.infrastructure.object_storage import get_object_storage


class FakeObjectStorage:
    def __init__(self):
        self.objects: dict[str, bytes] = {}

    def put(self, key, source, *, content_type, sha256):
        self.objects[key] = source.read()

    def get(self, key):
        if key not in self.objects:
            raise FileNotFoundError(key)
        return BytesIO(self.objects[key])

    def delete(self, key):
        self.objects.pop(key, None)


@pytest.mark.asyncio
async def test_attachment_upload_list_download_and_archive(client, auth_headers):
    storage = FakeObjectStorage()
    app.dependency_overrides[get_object_storage] = lambda: storage
    entity_id = uuid4()
    try:
        upload = await client.post(
            "/api/v1/platform/attachments",
            data={"entity_type": "sales_order", "entity_public_id": str(entity_id)},
            files={"file": ("drawing.pdf", b"verified drawing", "application/pdf")},
            headers=auth_headers,
        )
        assert upload.status_code == 201, upload.text
        record = upload.json()
        assert record["original_filename"] == "drawing.pdf"
        assert record["size_bytes"] == len(b"verified drawing")
        assert len(record["sha256"]) == 64

        listing = await client.get(
            "/api/v1/platform/attachments",
            params={"entity_type": "sales_order", "entity_public_id": str(entity_id)},
            headers=auth_headers,
        )
        assert listing.status_code == 200
        assert listing.json()["total"] == 1

        download = await client.get(
            f"/api/v1/platform/attachments/{record['public_id']}/content",
            headers=auth_headers,
        )
        assert download.status_code == 200
        assert download.content == b"verified drawing"
        assert "drawing.pdf" in download.headers["content-disposition"]

        archived = await client.delete(
            f"/api/v1/platform/attachments/{record['public_id']}",
            headers={**auth_headers, "If-Match": '"1"'},
        )
        assert archived.status_code == 204
        after = await client.get(
            "/api/v1/platform/attachments",
            params={"entity_type": "sales_order", "entity_public_id": str(entity_id)},
            headers=auth_headers,
        )
        assert after.json()["total"] == 0
    finally:
        app.dependency_overrides.pop(get_object_storage, None)


@pytest.mark.asyncio
async def test_attachment_rejects_executable_content(client, auth_headers):
    storage = FakeObjectStorage()
    app.dependency_overrides[get_object_storage] = lambda: storage
    try:
        response = await client.post(
            "/api/v1/platform/attachments",
            data={"entity_type": "sales_order", "entity_public_id": str(uuid4())},
            files={"file": ("payload.exe", b"MZ", "application/x-msdownload")},
            headers=auth_headers,
        )
        assert response.status_code == 415
        assert not storage.objects
    finally:
        app.dependency_overrides.pop(get_object_storage, None)


@pytest.mark.asyncio
async def test_read_only_domain_user_cannot_upload_attachment(client, db_session):
    from app.middleware.auth import get_password_hash
    from app.models.permissions import Permission, Role
    from app.models.user import User

    permission = Permission(name="Read sales orders", code="sales.orders.read", module="sales")
    role = Role(name="Sales reader", permissions=[permission])
    user = User(
        username="sales-reader",
        password_hash=get_password_hash("test-password-123"),
        is_active=True,
        roles=[role],
    )
    db_session.add_all([permission, role, user])
    await db_session.commit()
    login = await client.post(
        "/api/auth/login",
        json={"username": "sales-reader", "password": "test-password-123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access']}"}
    storage = FakeObjectStorage()
    app.dependency_overrides[get_object_storage] = lambda: storage
    try:
        response = await client.post(
            "/api/v1/platform/attachments",
            data={"entity_type": "sales_order", "entity_public_id": str(uuid4())},
            files={"file": ("drawing.pdf", b"drawing", "application/pdf")},
            headers=headers,
        )
        assert response.status_code == 403
        assert not storage.objects
    finally:
        app.dependency_overrides.pop(get_object_storage, None)
