"""S3-compatible object storage client."""

from typing import cast

import boto3
from botocore.config import Config

from qigong_back.infra.config import StorageSettings


class S3PresignedUrlClient:
    """Generates presigned URLs for S3-compatible object storage."""

    def __init__(self, settings: StorageSettings) -> None:
        """Initialize S3-compatible client from storage settings."""
        addressing_style = "path" if settings.force_path_style else "auto"
        self._bucket_name = settings.bucket_name
        self._client = boto3.client(
            "s3",
            endpoint_url=settings.endpoint_url,
            region_name=settings.region,
            aws_access_key_id=settings.access_key_id,
            aws_secret_access_key=settings.secret_access_key,
            config=Config(signature_version="s3v4", s3={"addressing_style": addressing_style}),
        )

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        """Create a presigned URL for downloading an object."""
        url = self._client.generate_presigned_url(
            ClientMethod="get_object",
            Params={"Bucket": self._bucket_name, "Key": object_key},
            ExpiresIn=expires_in,
        )
        return cast(str, url)
