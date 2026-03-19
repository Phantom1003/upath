from __future__ import annotations

from .rtlil import SigSpec


def optimize_same_name_connects(connects: list[tuple[SigSpec, SigSpec]]) -> list[tuple[SigSpec, SigSpec]]:
    optimized: list[tuple[SigSpec, SigSpec]] = []
    for lhs, rhs in connects:
        if lhs == rhs:
            continue
        optimized.append((lhs, rhs))
    return optimized
