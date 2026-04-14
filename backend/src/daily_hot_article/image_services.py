"""Image search service protocol and strategy selector"""
from abc import ABC, abstractmethod
from typing import Any


class ImageSearchService(ABC):
    """Abstract base class for image search services.

    Implementations should provide image search capability.
    """

    @abstractmethod
    async def search(
        self,
        query: str,
        per_page: int = 1,
    ) -> list[dict[str, Any]]:
        """Search for images.

        Args:
            query: Search query string
            per_page: Number of results to return

        Returns:
            List of image result dicts with at least 'url' key
        """
        pass

    @abstractmethod
    async def download(self, url: str) -> bytes:
        """Download image bytes.

        Args:
            url: Image URL to download

        Returns:
            Image bytes
        """
        pass


class ImageServiceStrategy:
    """Strategy selector for image search services.

    Selects implementation based on slot strategy and VIP permissions.
    """

    def __init__(self, is_vip: bool = False):
        """Initialize strategy selector.

        Args:
            is_vip: Whether user has VIP status (enables premium strategies)
        """
        self.is_vip = is_vip
        self._strategies: dict[str, ImageSearchService] = {}

    def register(self, name: str, service: ImageSearchService) -> None:
        """Register an image search service.

        Args:
            name: Strategy name (e.g., 'pexels', 'iconify', 'mermaid')
            service: Service implementation
        """
        self._strategies[name] = service

    async def search(
        self,
        strategy: str,
        query: str,
        per_page: int = 1,
    ) -> list[dict[str, Any]]:
        """Search using specified strategy.

        Args:
            strategy: Strategy name
            query: Search query
            per_page: Number of results

        Returns:
            List of image results
        """
        # Check if strategy is available
        if strategy not in self._strategies:
            # Fallback to default
            if "pexels" in self._strategies:
                strategy = "pexels"
            else:
                raise ValueError(f"No image search strategy registered: {strategy}")

        service = self._strategies[strategy]
        return await service.search(query, per_page)

    async def download(self, strategy: str, url: str) -> bytes:
        """Download image using specified strategy.

        Args:
            strategy: Strategy name
            url: Image URL

        Returns:
            Image bytes
        """
        if strategy not in self._strategies:
            raise ValueError(f"No image search strategy registered: {strategy}")

        service = self._strategies[strategy]
        return await service.download(url)


# Global default strategy instance
_default_strategy: ImageServiceStrategy | None = None


def get_image_service_strategy(is_vip: bool = False) -> ImageServiceStrategy:
    """Get global image service strategy instance.

    Args:
        is_vip: Whether user has VIP status

    Returns:
        Configured ImageServiceStrategy
    """
    global _default_strategy
    if _default_strategy is None:
        _default_strategy = ImageServiceStrategy(is_vip=is_vip)
    return _default_strategy