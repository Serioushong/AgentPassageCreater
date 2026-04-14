"""DashScope OpenAI-compatible client wrapper"""
import os
from typing import Any

import httpx
from pydantic import Field
from pydantic_settings import BaseSettings


class DashScopeSettings(BaseSettings):
    """DashScope API configuration.

    Environment variables:
        DASHSCOPE_BASE_URL: Base URL for the API (default: https://dashscope.aliyuncs.com/compatible-mode/v1)
        DASHSCOPE_API_KEY: API key for authentication
        DASHSCOPE_DEFAULT_MODEL: Default model to use (e.g., qwen-max)
    """

    base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        alias="DASHSCOPE_BASE_URL",
    )
    api_key: str = Field(default="", alias="DASHSCOPE_API_KEY")
    default_model: str = Field(default="qwen-max", alias="DASHSCOPE_DEFAULT_MODEL")

    class Config:
        env_file = ".env"
        case_sensitive = False


class DashScopeClient:
    """OpenAI-compatible client for DashScope LLM API.

    Provides async chat/completions with timeout support.
    """

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        default_model: str | None = None,
        timeout: float = 60.0,
    ):
        """Initialize DashScope client.

        Args:
            base_url: Override base URL (uses env var if not provided)
            api_key: Override API key (uses env var if not provided)
            default_model: Override default model (uses env var if not provided)
            timeout: Request timeout in seconds (default: 60)
        """
        settings = DashScopeSettings()
        self.base_url = base_url or settings.base_url
        self.api_key = api_key or settings.api_key
        self.default_model = default_model or settings.default_model
        self.timeout = timeout

        if not self.api_key:
            raise ValueError("DASHSCOPE_API_KEY is required")

        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=timeout,
        )

    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()

    async def chat_completions(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        stream: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send chat completion request.

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model name (uses default if not provided)
            stream: Whether to stream responses
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            Response dict from the API
        """
        model = model or self.default_model
        payload = {
            "model": model,
            "messages": messages,
            "stream": stream,
            **kwargs,
        }

        response = await self._client.post("/chat/completions", json=payload)
        response.raise_for_status()
        return response.json()  # type: ignore[no-any-return]

    async def chat_completions_stream(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        **kwargs: Any,
    ) -> httpx.Response:
        """Send streaming chat completion request.

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model name (uses default if not provided)
            **kwargs: Additional parameters

        Returns:
            Streaming HTTP response
        """
        model = model or self.default_model
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            **kwargs,
        }

        # For streaming, we need to use the client with stream=True
        stream_client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=self.timeout,
        )
        response = await stream_client.post(
            "/chat/completions",
            json=payload,
        )
        response.raise_for_status()
        # Return a context manager wrapper for streaming
        return response

    async def __aenter__(self) -> "DashScopeClient":
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.close()