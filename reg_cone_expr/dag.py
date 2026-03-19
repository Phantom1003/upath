from __future__ import annotations

from dataclasses import dataclass


class Expr:
    width: int


@dataclass(frozen=True)
class Var(Expr):
    name: str
    width: int


@dataclass(frozen=True)
class Const(Expr):
    bits: str  # LSB-first
    width: int


@dataclass(frozen=True)
class Op(Expr):
    op: str
    args: tuple[Expr, ...]
    width: int
    attrs: tuple[tuple[str, int | str], ...] = ()

    def attr(self, key: str, default: int | str | None = None) -> int | str | None:
        for attr_key, attr_value in self.attrs:
            if attr_key == key:
                return attr_value
        return default


@dataclass(frozen=True)
class Mux(Expr):
    cond: Expr
    tval: Expr
    fval: Expr
    width: int


@dataclass
class OverrideCase:
    cond: Expr
    value: Expr


def const_expr(bits: str) -> Const:
    return Const(bits=bits, width=len(bits))


def const_zero(width: int) -> Const:
    return Const(bits="0" * width, width=width)


def const_one(width: int) -> Const:
    return Const(bits=("1" + ("0" * (width - 1))) if width else "", width=width)


def const_is_fully_known(expr: Const) -> bool:
    return all(bit in "01" for bit in expr.bits)


def const_to_int(expr: Const) -> int:
    return int(expr.bits[::-1], 2) if expr.bits else 0


def int_to_const(value: int, width: int) -> Const:
    if width == 0:
        return const_zero(0)
    mask = (1 << width) - 1
    value &= mask
    return Const(bits=f"{value:0{width}b}"[::-1], width=width)


def format_const(bits: str) -> str:
    width = len(bits)
    if width == 0:
        return "0'h0"
    msb_bits = bits[::-1]
    if all(bit in "01" for bit in msb_bits) and width % 4 == 0:
        digits = f"{int(msb_bits, 2):0{width // 4}x}"
        return f"{width}'h{digits}"
    return f"{width}'b{msb_bits}"


def format_slice_name(name: str, offset: int, width: int, base_width: int | None = None) -> str:
    if name.startswith("\\"):
        name = name[1:]
    if width == 1:
        return f"{name}[{offset}]"
    hi = offset + width - 1
    if base_width is not None and offset == 0 and width == base_width:
        return name
    return f"{name}[{hi}:{offset}]"


def complexity(expr: Expr, memo: dict[Expr, int] | None = None) -> int:
    if memo is None:
        memo = {}
    if expr in memo:
        return memo[expr]
    if isinstance(expr, (Var, Const)):
        score = 1
    elif isinstance(expr, Mux):
        score = 1 + complexity(expr.cond, memo) + complexity(expr.tval, memo) + complexity(expr.fval, memo)
    else:
        score = 1 + sum(complexity(arg, memo) for arg in expr.args)
    memo[expr] = score
    return score
