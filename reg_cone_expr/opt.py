from __future__ import annotations

from .dag import Const, Expr, Mux, Op, Var, const_is_fully_known, const_to_int, int_to_const


def const_truthy(expr: Const) -> bool:
    return any(bit == "1" for bit in expr.bits)


def concat_expr(parts_msb_first: list[Expr]) -> Expr:
    flat_parts: list[Expr] = []
    for part in parts_msb_first:
        if isinstance(part, Op) and part.op == "concat":
            flat_parts.extend(part.args)
        else:
            flat_parts.append(part)
    if not flat_parts:
        return int_to_const(0, 0)
    if len(flat_parts) == 1:
        return flat_parts[0]
    if all(isinstance(part, Const) for part in flat_parts):
        bits = "".join(part.bits for part in reversed(flat_parts))
        return Const(bits=bits, width=len(bits))
    return Op("concat", tuple(flat_parts), sum(part.width for part in flat_parts))


def slice_expr(expr: Expr, offset: int, width: int) -> Expr:
    if offset == 0 and width == expr.width:
        return expr
    if isinstance(expr, Const):
        return Const(bits=expr.bits[offset : offset + width], width=width)
    if isinstance(expr, Mux):
        return mux_expr(
            expr.cond,
            slice_expr(expr.tval, offset, width),
            slice_expr(expr.fval, offset, width),
            width,
        )
    if isinstance(expr, Op) and expr.op == "slice":
        inner = expr.args[0]
        inner_offset = int(expr.attr("offset", 0))
        return slice_expr(inner, inner_offset + offset, width)
    if isinstance(expr, Op) and expr.op == "concat":
        return slice_concat(expr, offset, width)
    if isinstance(expr, Op) and expr.op == "pmux":
        base, data, sel = expr.args
        sliced_parts_lsb = [slice_expr(data, idx * expr.width + offset, width) for idx in range(sel.width)]
        return Op("pmux", (slice_expr(base, offset, width), concat_expr(list(reversed(sliced_parts_lsb))), sel), width)
    return Op("slice", (expr,), width, attrs=(("offset", offset),))


def slice_concat(expr: Op, offset: int, width: int) -> Expr:
    remaining = width
    pos = offset
    parts_lsb: list[Expr] = []
    arg_ranges: list[tuple[Expr, int, int]] = []
    cursor = 0
    for part in reversed(expr.args):
        arg_ranges.append((part, cursor, cursor + part.width))
        cursor += part.width
    while remaining > 0:
        matched = False
        for part, lo, hi in arg_ranges:
            if lo <= pos < hi:
                take = min(remaining, hi - pos)
                parts_lsb.append(slice_expr(part, pos - lo, take))
                pos += take
                remaining -= take
                matched = True
                break
        if not matched:
            raise ValueError("slice exceeds concat width")
    return concat_expr(list(reversed(parts_lsb)))


def unary_expr(op: str, arg: Expr, width: int) -> Expr:
    if isinstance(arg, Mux):
        return mux_expr(
            arg.cond,
            unary_expr(op, arg.tval, width),
            unary_expr(op, arg.fval, width),
            width,
        )
    if isinstance(arg, Const):
        bits = arg.bits
        if op == "$not":
            return Const(bits="".join({"0": "1", "1": "0"}.get(bit, "x") for bit in bits), width=width)
        if op == "$logic_not":
            if all(bit == "0" for bit in bits):
                return Const(bits="1", width=1)
            if any(bit in "1x" for bit in bits):
                return Const(bits="0" if "1" in bits else "x", width=1)
        if op == "$neg" and const_is_fully_known(arg):
            return int_to_const(-const_to_int(arg), width)
        if op == "$pos":
            return arg
    return Op(op, (arg,), width)


def binary_expr(op: str, lhs: Expr, rhs: Expr, width: int) -> Expr:
    if isinstance(lhs, Mux) and isinstance(rhs, Const):
        return mux_expr(
            lhs.cond,
            binary_expr(op, lhs.tval, rhs, width),
            binary_expr(op, lhs.fval, rhs, width),
            width,
        )
    if isinstance(rhs, Mux) and isinstance(lhs, Const):
        return mux_expr(
            rhs.cond,
            binary_expr(op, lhs, rhs.tval, width),
            binary_expr(op, lhs, rhs.fval, width),
            width,
        )
    if isinstance(lhs, Const) and isinstance(rhs, Const):
        if op == "$logic_and":
            return Const(bits="1" if const_truthy(lhs) and const_truthy(rhs) else "0", width=1)
        if op == "$logic_or":
            return Const(bits="1" if const_truthy(lhs) or const_truthy(rhs) else "0", width=1)
        if op == "$eq":
            return Const(bits="1" if lhs.bits == rhs.bits else "0", width=1)
        if op == "$ne":
            return Const(bits="0" if lhs.bits == rhs.bits else "1", width=1)
        if op == "$and":
            return Const(bits="".join(bit_and(a, b) for a, b in zip(lhs.bits, rhs.bits)), width=width)
        if op == "$or":
            return Const(bits="".join(bit_or(a, b) for a, b in zip(lhs.bits, rhs.bits)), width=width)
        if op == "$xor":
            return Const(bits="".join(bit_xor(a, b) for a, b in zip(lhs.bits, rhs.bits)), width=width)
        if op == "$xnor":
            return Const(bits="".join(bit_not(bit_xor(a, b)) for a, b in zip(lhs.bits, rhs.bits)), width=width)
        if const_is_fully_known(lhs) and const_is_fully_known(rhs):
            lhs_int = const_to_int(lhs)
            rhs_int = const_to_int(rhs)
            if op == "$add":
                return int_to_const(lhs_int + rhs_int, width)
            if op == "$sub":
                return int_to_const(lhs_int - rhs_int, width)
            if op == "$mul":
                return int_to_const(lhs_int * rhs_int, width)
            if op == "$div" and rhs_int != 0:
                return int_to_const(lhs_int // rhs_int, width)
            if op == "$mod" and rhs_int != 0:
                return int_to_const(lhs_int % rhs_int, width)
            if op == "$shl":
                return int_to_const(lhs_int << rhs_int, width)
            if op == "$shr":
                return int_to_const(lhs_int >> rhs_int, width)
            if op == "$lt":
                return Const(bits="1" if lhs_int < rhs_int else "0", width=1)
            if op == "$le":
                return Const(bits="1" if lhs_int <= rhs_int else "0", width=1)
            if op == "$gt":
                return Const(bits="1" if lhs_int > rhs_int else "0", width=1)
            if op == "$ge":
                return Const(bits="1" if lhs_int >= rhs_int else "0", width=1)
    return Op(op, (lhs, rhs), width)


def mux_expr(cond: Expr, tval: Expr, fval: Expr, width: int) -> Expr:
    if isinstance(cond, Const) and cond.width == 1:
        if cond.bits == "1":
            return tval
        if cond.bits == "0":
            return fval
    if tval == fval:
        return tval
    return Mux(cond, tval, fval, width)


def simplify_expr(expr: Expr, memo: dict[Expr, Expr] | None = None) -> Expr:
    if memo is None:
        memo = {}
    if expr in memo:
        return memo[expr]
    if isinstance(expr, (Const, Var)):
        result = expr
    elif isinstance(expr, Mux):
        result = mux_expr(
            simplify_expr(expr.cond, memo),
            simplify_expr(expr.tval, memo),
            simplify_expr(expr.fval, memo),
            expr.width,
        )
    elif isinstance(expr, Op):
        simplified_args = tuple(simplify_expr(arg, memo) for arg in expr.args)
        if expr.op == "concat":
            result = concat_expr(list(simplified_args))
        elif expr.op == "slice":
            result = slice_expr(simplified_args[0], int(expr.attr("offset", 0)), expr.width)
        elif expr.op == "pmux":
            base, data, sel = simplified_args
            if isinstance(sel, Const) and const_is_fully_known(sel):
                sel_int = const_to_int(sel)
                if sel_int == 0:
                    result = base
                elif sel_int & (sel_int - 1) == 0:
                    idx = sel_int.bit_length() - 1
                    result = slice_expr(data, idx * expr.width, expr.width)
                else:
                    result = Op(expr.op, simplified_args, expr.width, expr.attrs)
            else:
                result = Op(expr.op, simplified_args, expr.width, expr.attrs)
        elif expr.op in {"$not", "$logic_not", "$pos", "$neg"}:
            result = unary_expr(expr.op, simplified_args[0], expr.width)
        elif expr.op in {
            "$and",
            "$or",
            "$xor",
            "$xnor",
            "$add",
            "$sub",
            "$mul",
            "$div",
            "$mod",
            "$eq",
            "$eqx",
            "$ne",
            "$nex",
            "$lt",
            "$le",
            "$gt",
            "$ge",
            "$logic_and",
            "$logic_or",
            "$shl",
            "$shr",
        }:
            result = binary_expr(expr.op, simplified_args[0], simplified_args[1], expr.width)
        else:
            result = Op(expr.op, simplified_args, expr.width, expr.attrs)
    else:
        result = expr
    memo[expr] = result
    return result


def bit_and(a: str, b: str) -> str:
    if a == "0" or b == "0":
        return "0"
    if a == "1" and b == "1":
        return "1"
    return "x"


def bit_or(a: str, b: str) -> str:
    if a == "1" or b == "1":
        return "1"
    if a == "0" and b == "0":
        return "0"
    return "x"


def bit_xor(a: str, b: str) -> str:
    if a not in "01" or b not in "01":
        return "x"
    return "1" if a != b else "0"


def bit_not(a: str) -> str:
    if a == "0":
        return "1"
    if a == "1":
        return "0"
    return "x"
