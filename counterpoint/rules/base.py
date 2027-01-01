"""What a rule is."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import Enum


class Scope(Enum):
    """How many voices a rule looks at."""

    LINE = "line"
    PAIR = "pair"
    SONORITY = "sonority"


@dataclass(frozen=True)
class Rule:
    """A named check yielding the 0-based positions where it is broken.

    A prefix-safe rule that fails on the opening of an exercise also fails on
    the whole of it, so a search may abandon that opening.
    """

    id: str
    message: str
    scope: Scope
    check: Callable[..., Iterable[int]]
    prefix_safe: bool = True
