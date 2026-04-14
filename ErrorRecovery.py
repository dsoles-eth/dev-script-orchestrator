import sys
from typing import List, Callable, Any, Optional, Dict, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum, auto
import yaml
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.traceback import install as install_rich_traceback

# Suppress click default traceback formatting to use Rich
click.echo = click.echo

try:
    # Install rich traceback for better context on failure
    install_rich_traceback(show_locals=True)
except Exception:
    # Fallback if rich traceback setup fails
    pass


class TaskStatus(Enum):
    """Enumeration representing the lifecycle status of an orchestration task."""
    PENDING = auto()
    RUNNING = auto()
    SUCCESS = auto()
    FAILED = auto()
    ROLLBACK = auto()


@dataclass
class TaskRecord:
    """Immutable record of a task's execution details and results."""
    id: str
    name: str
    command: str
    status: TaskStatus
    started_at: float
    ended_at: Optional[float] = None
    output: Optional[str] = None
    error: Optional[str] = None
    rollback_callback: Optional[Callable[[], None]] = field(default=None)

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the task record for state persistence."""
        return {
            "id": self.id,
            "name": self.name,
            "command": self.command,
            "status": self.status.name,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "output": self.output,
            "error": self.error
        }


class ErrorRecoveryContext:
    """Manages execution state, logs, and rollback strategies for workflow tasks."""

    def __init__(self, output_path: Union[str, Path] = Path("orchest