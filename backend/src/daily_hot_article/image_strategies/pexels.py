"""Pexels image search strategy implementation"""
import os
from typing import Any

import httpx

from daily_hot_article.image_services import ImageSearchService
from daily_hot_article.cos_client import COSClient


class PexelsService(ImageSearchService):
    """Pexels image search service.

    Environment variables:
        PEXELS_API_KEY: Pexels API key
    """

    def __init__(self, api_key: str | None = None):
        """Initialize Pexels service.

        Args:
            api_key: Pexels API key (env: PEXELS_API_KEY)
        """
        self.api_key = api_key or os.environ.get("PEXELS_API_KEY", "")
        if not self.api_key:
            raise ValueError("PEXELS_API_KEY is required")
        self.base_url = "https://api.pexels.com/v1"

    async def search(
        self,
        query: str,
        per_page: int = 1,
    ) -> list[dict[str, Any]]:
        """Search Pexels for images.

        Args:
            query: Search query
            per_page: Number of results

        Returns:
            List of image results with 'url', 'photographer', etc.
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/search",
                headers={"Authorization": self.api_key},
                params={"query": query, "per_page": per_page},
            )
            response.raise_for_status()
            data = response.json()

        return [
            {
                "url": photo["src"]["large"],
                "photographer": photo.get("photographer", ""),
                "photographer_url": photo.get("photographer_url", ""),
            }
            for photo in data.get("photos", [])
        ]

    async def download(self, url: str) -> bytes:
        """Download image from URL.

        Args:
            url: Image URL

        Returns:
            Image bytes
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.content


class PexelsWithCOSService(PexelsService):
    """Pexels service with COS upload for persistent storage."""

    def __init__(self, api_key: str | None = None, cos_client: COSClient | None = None):
        """Initialize with optional COS client.

        Args:
            api_key: Pexels API key
            cos_client: COS client for uploading
        """
        super().__init__(api_key)
        self.cos_client = cos_client

    async def download(self, url: str) -> bytes:
        """Download and optionally upload to COS.

        Args:
            url: Image URL

        Returns:
            Image bytes
        """
        data = await super().download(url)
        if self.cos_client:
            # Upload to COS with unique key
            import hashlib
            key = f"images/{hashlib.md5(url.encode()).hexdigest()}.jpg"
            self.cos_client.upload_bytes(data, key)
        return data