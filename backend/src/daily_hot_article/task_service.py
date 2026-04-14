"""Task state machine service"""
from typing import Any

from daily_hot_article.models import ArticleTask, TaskStatus
from daily_hot_article.api_response import ResponseCode


# Valid state transitions
VALID_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.PENDING: {TaskStatus.TITLES},
    TaskStatus.TITLES: {TaskStatus.TITLE_SELECTED, TaskStatus.PENDING},  # Can go back to pending
    TaskStatus.TITLE_SELECTED: {TaskStatus.OUTLINE},
    TaskStatus.OUTLINE: {TaskStatus.OUTLINE_EDITING, TaskStatus.OUTLINE_CONFIRMED},
    TaskStatus.OUTLINE_EDITING: {TaskStatus.OUTLINE_CONFIRMED, TaskStatus.OUTLINE},
    TaskStatus.OUTLINE_CONFIRMED: {TaskStatus.BODY},
    TaskStatus.BODY: {TaskStatus.IMAGE_PLAN, TaskStatus.COMPLETED},
    TaskStatus.IMAGE_PLAN: {TaskStatus.IMAGES},
    TaskStatus.IMAGES: {TaskStatus.COMPLETED},
    TaskStatus.COMPLETED: set(),  # Terminal state
    TaskStatus.FAILED: set(),  # Terminal state
}


class InvalidStateTransitionError(Exception):
    """Exception raised when an invalid state transition is attempted."""

    def __init__(self, from_state: TaskStatus, to_state: TaskStatus):
        self.from_state = from_state
        self.to_state = to_state
        super().__init__(
            f"Invalid state transition from {from_state.value} to {to_state.value}"
        )


def validate_transition(from_state: TaskStatus, to_state: TaskStatus) -> None:
    """Validate state transition.

    Args:
        from_state: Current state
        to_state: Target state

    Raises:
        InvalidStateTransitionError: If transition is not allowed
    """
    allowed = VALID_TRANSITIONS.get(from_state, set())
    if to_state not in allowed:
        raise InvalidStateTransitionError(from_state, to_state)


async def transition_task(
    task: ArticleTask,
    new_status: TaskStatus,
    **updates: Any,
) -> ArticleTask:
    """Transition task to new state with validation.

    Args:
        task: ArticleTask instance
        new_status: Target status
        **updates: Additional fields to update

    Returns:
        Updated ArticleTask

    Raises:
        InvalidStateTransitionError: If transition is not allowed
    """
    current_status = TaskStatus(task.status)
    validate_transition(current_status, new_status)

    task.status = new_status.value  # type: ignore[assignment]

    # Apply additional updates
    for key, value in updates.items():
        if hasattr(task, key):
            setattr(task, key, value)

    return task


def get_allowed_transitions(status: TaskStatus) -> list[TaskStatus]:
    """Get list of allowed transitions from current status.

    Args:
        status: Current task status

    Returns:
        List of allowed target statuses
    """
    return list(VALID_TRANSITIONS.get(status, set()))


def is_terminal_state(status: TaskStatus) -> bool:
    """Check if status is a terminal state.

    Args:
        status: Task status to check

    Returns:
        True if terminal, False otherwise
    """
    return status in {TaskStatus.COMPLETED, TaskStatus.FAILED}


def get_next_stage(status: TaskStatus) -> str | None:
    """Get human-readable next stage name.

    Args:
        status: Current task status

    Returns:
        Next stage name or None if terminal
    """
    stage_map: dict[TaskStatus, str] = {
        TaskStatus.PENDING: "标题生成",
        TaskStatus.TITLES: "标题选择",
        TaskStatus.TITLE_SELECTED: "大纲生成",
        TaskStatus.OUTLINE: "大纲编辑",
        TaskStatus.OUTLINE_EDITING: "大纲确认",
        TaskStatus.OUTLINE_CONFIRMED: "正文生成",
        TaskStatus.BODY: "配图规划",
        TaskStatus.IMAGE_PLAN: "配图生成",
        TaskStatus.IMAGES: "完成",
    }
    return stage_map.get(status)