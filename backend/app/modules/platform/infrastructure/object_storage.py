"""S3-compatible binary storage adapter; MinIO is one deployment choice."""

from __future__ import annotations

from typing import BinaryIO

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.config.settings import settings


class ObjectStorageUnavailable(RuntimeError):
    pass


class S3ObjectStorage:
    def __init__(self) -> None:
        self.bucket = settings.OBJECT_STORAGE_BUCKET
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.OBJECT_STORAGE_ENDPOINT,
            region_name=settings.OBJECT_STORAGE_REGION,
            aws_access_key_id=settings.OBJECT_STORAGE_ACCESS_KEY,
            aws_secret_access_key=settings.OBJECT_STORAGE_SECRET_KEY,
            use_ssl=settings.OBJECT_STORAGE_SECURE,
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        )

    def ensure_bucket(self) -> None:
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except ClientError as exc:
            code = str(exc.response.get("Error", {}).get("Code", ""))
            if code not in {"404", "NoSuchBucket", "NotFound"}:
                raise ObjectStorageUnavailable("Object storage is unreachable") from exc
            try:
                self.client.create_bucket(Bucket=self.bucket)
            except ClientError as create_exc:
                raise ObjectStorageUnavailable("Object-storage bucket could not be created") from create_exc

    def put(self, key: str, source: BinaryIO, *, content_type: str, sha256: str) -> None:
        try:
            self.client.upload_fileobj(
                source,
                self.bucket,
                key,
                ExtraArgs={"ContentType": content_type, "Metadata": {"sha256": sha256}},
            )
        except ClientError as exc:
            raise ObjectStorageUnavailable("Attachment upload failed") from exc

    def get(self, key: str):
        try:
            return self.client.get_object(Bucket=self.bucket, Key=key)["Body"]
        except ClientError as exc:
            code = str(exc.response.get("Error", {}).get("Code", ""))
            if code in {"404", "NoSuchKey", "NotFound"}:
                raise FileNotFoundError(key) from exc
            raise ObjectStorageUnavailable("Attachment download failed") from exc

    def delete(self, key: str) -> None:
        try:
            self.client.delete_object(Bucket=self.bucket, Key=key)
        except ClientError as exc:
            raise ObjectStorageUnavailable("Attachment cleanup failed") from exc


_storage: S3ObjectStorage | None = None


def get_object_storage() -> S3ObjectStorage:
    global _storage
    if not settings.OBJECT_STORAGE_ENABLED:
        raise ObjectStorageUnavailable("Object storage is not enabled")
    if _storage is None:
        _storage = S3ObjectStorage()
    return _storage
