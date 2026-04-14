"""Tencent Cloud COS upload client"""
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)


class COSClient:
    """Tencent Cloud COS client for file uploads.

    Provides upload_bytes method that returns accessible URL.
    Reads from environment variables:
        COS_SECRET_ID, COS_SECRET_KEY, COS_REGION, COS_BUCKET
    """

    def __init__(
        self,
        secret_id: str | None = None,
        secret_key: str | None = None,
        region: str | None = None,
        bucket: str | None = None,
    ):
        """Initialize COS client.

        Args:
            secret_id: Override secret ID (env: COS_SECRET_ID)
            secret_key: Override secret key (env: COS_SECRET_KEY)
            region: Override region (env: COS_REGION)
            bucket: Override bucket name (env: COS_BUCKET)
        """
        self.secret_id = secret_id or os.environ.get("COS_SECRET_ID", "")
        self.secret_key = secret_key or os.environ.get("COS_SECRET_KEY", "")
        self.region = region or os.environ.get("COS_REGION", "")
        self.bucket = bucket or os.environ.get("COS_BUCKET", "")

        if not all([self.secret_id, self.secret_key, self.region, self.bucket]):
            raise ValueError(
                "COS_SECRET_ID, COS_SECRET_KEY, COS_REGION, and COS_BUCKET are required"
            )

        # Import qcloud_cos here to avoid import error when not configured
        from qcloud_cos import CosConfig, CosS3Client

        self._config = CosConfig(
            Region=self.region,
            SecretId=self.secret_id,
            SecretKey=self.secret_key,
        )
        self._client = CosS3Client(self._config)

    def upload_bytes(
        self,
        data: bytes,
        key: str,
        content_type: str = "image/jpeg",
    ) -> str:
        """Upload bytes to COS.

        Args:
            data: File content as bytes
            key: Object key (path in bucket)
            content_type: MIME type of the file

        Returns:
            Accessible URL of the uploaded file
        """
        from qcloud_cos import CosServiceError

        try:
            # First attempt
            response = self._client.put_object(
                Bucket=self.bucket,
                Body=data,
                Key=key,
                ContentType=content_type,
            )
            logger.info(f"Uploaded {key} to {self.bucket}")

            # Construct accessible URL
            url = f"https://{self.bucket}.cos.{self.region}.myqcloud.com/{key}"
            return url

        except CosServiceError as e:
            # Retry once for transient errors
            error_code: int | None = e.get_status_code()  # type: ignore[attr-defined]
            if error_code in (500, 502, 503, 504):
                logger.warning(f"Retrying upload for {key} after error: {e}")
                response = self._client.put_object(
                    Bucket=self.bucket,
                    Body=data,
                    Key=key,
                    ContentType=content_type,
                )
                url = f"https://{self.bucket}.cos.{self.region}.myqcloud.com/{key}"
                return url
            else:
                logger.error(f"COS upload failed: {e}")
                raise

    def upload_file(
        self,
        file_path: str,
        key: str,
        content_type: str | None = None,
    ) -> str:
        """Upload a file to COS.

        Args:
            file_path: Local file path
            key: Object key (path in bucket)
            content_type: MIME type (auto-detected if not provided)

        Returns:
            Accessible URL of the uploaded file
        """
        with open(file_path, "rb") as f:
            data = f.read()

        if content_type is None:
            # Simple content type detection
            if key.lower().endswith((".jpg", ".jpeg")):
                content_type = "image/jpeg"
            elif key.lower().endswith(".png"):
                content_type = "image/png"
            elif key.lower().endswith(".gif"):
                content_type = "image/gif"
            elif key.lower().endswith(".svg"):
                content_type = "image/svg+xml"
            elif key.lower().endswith(".webp"):
                content_type = "image/webp"
            else:
                content_type = "application/octet-stream"

        return self.upload_bytes(data, key, content_type)

    def delete_object(self, key: str) -> None:
        """Delete an object from COS.

        Args:
            key: Object key to delete
        """
        self._client.delete_object(Bucket=self.bucket, Key=key)
        logger.info(f"Deleted {key} from {self.bucket}")