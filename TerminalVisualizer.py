from __future__ import annotations

import subprocess
import time
import sys
import logging
from typing import List, Dict, Optional, Any, Callable
from pathlib import Path
from enum import Enum
from collections import deque

import yaml
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    """Enumeration representing the current state of a task in the workflow."""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class Task:
    """Represents a single executable task within the orchestration workflow."""

    def __init__(self, task_id: str, command: str, dependencies: List[str] = None) -> None:
        self.task_id = task_id
        self.command = command
        self.dependencies = dependencies or []
        self.status = TaskStatus.PENDING
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.output: Optional[str] = None