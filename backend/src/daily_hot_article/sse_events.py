"""SSE event models and queue bridge utilities"""
import asyncio
import json
from enum import Enum
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    import asyncio


class SSEEventType(str, Enum):
    """SSE event types for the article generation pipeline."""

    DELTA = "delta"  # Streaming content chunk
    DONE = "done"  # Final event with structured data
    ERROR = "error"  # Error event
    PROGRESS = "progress"  # Progress update
    TITLE_OPTIONS = "title_options"  # Agent 1: title options (3+)
    TITLE_SELECTED = "title_selected"  # Human confirmed title
    OUTLINE = "outline"  # Agent 2: outline
    OUTLINE_CONFIRMED = "outline_confirmed"  # Human confirmed outline
    BODY = "body"  # Agent 3: body content
    IMAGE_PLAN = "image_plan"  # Agent 4: image plan
    IMAGES_READY = "images_ready"  # Agent 5: images ready


class SSEEvent(BaseModel):
    """Base SSE event model.

    Attributes:
        schema_version: Event schema version for compatibility
        event: Event type identifier
        data: Event payload
    """

    schema_version: str = Field(default="1.0", description="Event schema version")
    event: SSEEventType = Field(description="Event type")
    data: dict[str, Any] = Field(default_factory=dict, description="Event payload")

    def to_sse_line(self) -> str:
        """Convert event to SSE data line format.

        Returns:
            SSE formatted string: "data: <json>\n\n"
        """
        return f"data: {json.dumps(self.to_dict())}\n\n"

    def to_dict(self) -> dict[str, Any]:
        """Convert event to dictionary.

        Returns:
            Dictionary representation of the event
        """
        return {
            "schema_version": self.schema_version,
            "event": self.event.value,
            "data": self.data,
        }


class DeltaEvent(BaseModel):
    """Delta event for streaming content."""

    content: str = Field(description="Streaming content chunk")
    agent: str | None = Field(default=None, description="Agent name generating content")


class DoneEvent(BaseModel):
    """Done event with final structured data."""

    result: dict[str, Any] = Field(description="Final result data")
    agent: str | None = Field(default=None, description="Agent that completed")


class ErrorEvent(BaseModel):
    """Error event."""

    code: int = Field(description="Error code")
    message: str = Field(description="Error message")
    agent: str | None = Field(default=None, description="Agent that errored")


class ProgressEvent(BaseModel):
    """Progress event."""

    stage: str = Field(description="Current pipeline stage")
    message: str = Field(description="Progress message")
    percent: float | None = Field(default=None, description="Progress percentage 0-100")


def sse_queue_consumer(
    queue: "asyncio.Queue[SSEEvent]",
) -> "asyncio.Queue[bytes]":
    """Bridge SSE events from queue to byte stream.

    Takes SSEEvent items from an asyncio.Queue and produces
    ready-to-stream byte strings suitable for SSE responses.

    Args:
        queue: Input queue containing SSEEvent items

    Returns:
        Queue that outputs bytes ready for streaming
    """
    import asyncio

    output_queue: asyncio.Queue[bytes] = asyncio.Queue()

    async def bridge() -> None:
        while True:
            event = await queue.get()
            if event is None:  # Sentinel for close
                break
            line = event.to_sse_line()
            await output_queue.put(line.encode("utf-8"))

    asyncio.create_task(bridge())
    return output_queue


def serialize_to_sse(event: SSEEvent) -> str:
    """Serialize SSE event to string format.

    Helper function to convert an SSEEvent to its string representation.

    Args:
        event: SSEEvent to serialize

    Returns:
        SSE formatted string
    """
    return event.to_sse_line()


def create_delta_event(content: str, agent: str | None = None) -> SSEEvent:
    """Create a delta event.

    Args:
        content: Streaming content chunk
        agent: Optional agent name

    Returns:
        SSEEvent with delta type
    """
    return SSEEvent(
        event=SSEEventType.DELTA,
        data=DeltaEvent(content=content, agent=agent).model_dump(),
    )


def create_done_event(result: dict[str, Any], agent: str | None = None) -> SSEEvent:
    """Create a done event.

    Args:
        result: Final result data
        agent: Optional agent name

    Returns:
        SSEEvent with done type
    """
    return SSEEvent(
        event=SSEEventType.DONE,
        data=DoneEvent(result=result, agent=agent).model_dump(),
    )


def create_error_event(code: int, message: str, agent: str | None = None) -> SSEEvent:
    """Create an error event.

    Args:
        code: Error code
        message: Error message
        agent: Optional agent name

    Returns:
        SSEEvent with error type
    """
    return SSEEvent(
        event=SSEEventType.ERROR,
        data=ErrorEvent(code=code, message=message, agent=agent).model_dump(),
    )


def create_progress_event(stage: str, message: str, percent: float | None = None) -> SSEEvent:
    """Create a progress event.

    Args:
        stage: Current pipeline stage
        message: Progress message
        percent: Optional progress percentage

    Returns:
        SSEEvent with progress type
    """
    return SSEEvent(
        event=SSEEventType.PROGRESS,
        data=ProgressEvent(stage=stage, message=message, percent=percent).model_dump(),
    )