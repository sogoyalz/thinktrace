"""Storage in an S3-compatible bucket (AWS S3, Cloudflare R2, Backblaze B2, Tigris, ...).

The bucket must be private. Objects are written without an ACL, because modern buckets
disable ACLs and rely on the bucket's own (private) policy. The sha256 of each file is stored
as object metadata.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, BinaryIO

import boto3
from boto3.exceptions import S3UploadFailedError
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from thinktrace_api.storage.base import MAX_LINK_SECONDS, StorageError, validate_key, validate_prefix

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client
    from mypy_boto3_s3.type_defs import ObjectIdentifierTypeDef

COPY_BYTES = 256 * 1024
_NOT_FOUND = {"404", "NoSuchKey", "NotFound"}


class S3Storage:
    name = "s3"

    def __init__(self, client: S3Client, bucket: str) -> None:
        self.client = client
        self.bucket = bucket

    @classmethod
    def connect(
        cls, *, endpoint: str, bucket: str, access_key: str, secret_key: str, region: str = "auto"
    ) -> S3Storage:
        client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
            config=Config(retries={"max_attempts": 5, "mode": "standard"}, signature_version="s3v4"),
        )
        return cls(client, bucket)

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=validate_key(key))
        except ClientError as error:
            if str(error.response.get("Error", {}).get("Code")) in _NOT_FOUND:
                return False
            raise StorageError(f"could not check {key!r}: {_code(error)}") from None
        except BotoCoreError as error:
            raise StorageError(f"could not check {key!r}: {type(error).__name__}") from None
        return True

    def put_file(self, key: str, source: Path, *, content_type: str, sha256: str) -> None:
        try:
            self.client.upload_file(
                str(source),
                self.bucket,
                validate_key(key),
                ExtraArgs={"ContentType": content_type, "Metadata": {"sha256": sha256}},
            )
        except (ClientError, BotoCoreError, S3UploadFailedError) as error:
            raise StorageError(f"could not store {key!r}: {_code(error)}") from None

    def read_bytes(self, key: str) -> bytes:
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=validate_key(key))
            return response["Body"].read()
        except (ClientError, BotoCoreError) as error:
            raise StorageError(f"could not read {key!r}: {_code(error)}") from None

    def copy_to(self, key: str, out: BinaryIO) -> None:
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=validate_key(key))
            for piece in response["Body"].iter_chunks(COPY_BYTES):
                out.write(piece)
        except (ClientError, BotoCoreError) as error:
            raise StorageError(f"could not read {key!r}: {_code(error)}") from None

    def delete(self, key: str) -> None:
        try:
            self.client.delete_object(Bucket=self.bucket, Key=validate_key(key))
        except (ClientError, BotoCoreError) as error:
            raise StorageError(f"could not delete {key!r}: {_code(error)}") from None

    def delete_prefix(self, prefix: str) -> None:
        pages = self.client.get_paginator("list_objects_v2")
        try:
            for page in pages.paginate(Bucket=self.bucket, Prefix=validate_prefix(prefix)):
                # At most 1,000 keys a page, which is also the most one request may delete.
                keys: list[ObjectIdentifierTypeDef] = [{"Key": item["Key"]} for item in page.get("Contents", [])]
                if not keys:
                    continue
                answer = self.client.delete_objects(Bucket=self.bucket, Delete={"Objects": keys, "Quiet": True})
                if answer.get("Errors"):
                    raise StorageError(f"could not delete everything under {prefix!r}")
        except (ClientError, BotoCoreError) as error:
            raise StorageError(f"could not delete {prefix!r}: {_code(error)}") from None

    def signed_url(self, key: str, *, expires_in: int) -> str:
        """A presigned GET link. Signing happens locally; nothing is sent to the bucket."""
        if not 0 < expires_in <= MAX_LINK_SECONDS:
            raise StorageError(f"links must expire within {MAX_LINK_SECONDS} seconds")
        try:
            return self.client.generate_presigned_url(
                "get_object", Params={"Bucket": self.bucket, "Key": validate_key(key)}, ExpiresIn=expires_in
            )
        except (ClientError, BotoCoreError) as error:
            raise StorageError(f"could not sign a link for {key!r}: {_code(error)}") from None

    def sha256_of(self, key: str) -> str | None:
        """The digest stored with the object; None when there is no such object or digest."""
        try:
            head = self.client.head_object(Bucket=self.bucket, Key=validate_key(key))
        except (ClientError, BotoCoreError) as error:
            if _code(error) in _NOT_FOUND:
                return None
            raise StorageError(f"could not check {key!r}: {_code(error)}") from None
        return head.get("Metadata", {}).get("sha256")


def _code(error: Exception) -> str:
    """A short reason for the error: the S3 error code, never the request or credentials."""
    if isinstance(error, ClientError):
        return str(error.response.get("Error", {}).get("Code", "error"))
    cause = error.__context__  # boto3's upload wraps the S3 error in S3UploadFailedError
    if isinstance(error, S3UploadFailedError) and isinstance(cause, ClientError):
        return _code(cause)
    return type(error).__name__
