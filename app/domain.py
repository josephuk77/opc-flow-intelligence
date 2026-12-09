from dataclasses import dataclass
from typing import Literal

Status = Literal["SUCCESS", "FAILED", "BLOCKED", "PENDING", "RUNNING"]

@dataclass(frozen=True)
class Stage:
    id: str
    label: str
    x: int
    y: int

@dataclass(frozen=True)
class Event:
    id: str
    stage: str
    time: str
    status: Status
    code: str
    message: str

@dataclass(frozen=True)
class Job:
    id: str
    stages: tuple[Stage, ...]
    edges: tuple[tuple[str, str], ...]
    events: tuple[Event, ...]
