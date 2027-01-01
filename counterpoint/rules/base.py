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


Spec = tuple[str, str]
"""A rule's id and message."""


def line_rule(spec: Spec, check: Callable, prefix_safe: bool = True) -> Rule:
    """A rule about one melodic line."""
    return Rule(*spec, Scope.LINE, check, prefix_safe)


def pair_rule(spec: Spec, check: Callable, prefix_safe: bool = True) -> Rule:
    """A rule about how two voices move."""
    return Rule(*spec, Scope.PAIR, check, prefix_safe)


def sonority_rule(spec: Spec, check: Callable, prefix_safe: bool = True) -> Rule:
    """A rule about what sounds together."""
    return Rule(*spec, Scope.SONORITY, check, prefix_safe)
