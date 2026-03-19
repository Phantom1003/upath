from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path
from typing import Iterable

from .cone import ConeExtractor, build_graph
from .config import BINARY_OPS, SHARED_EXPR_COMPLEXITY_LIMIT, SHARED_EXPR_OVERRIDE_LIMIT, UNARY_OPS
from .dag import Const, Expr, Mux, Op, OverrideCase, Var, complexity, const_zero, format_const, format_slice_name
from .net_opt import optimize_same_name_connects
from .opt import concat_expr, simplify_expr, slice_expr
from .rtlil import ConstChunk, RegInfo, SigSpec, WireChunk, WireInfo, canonical_id, parse_rtlil_dump
from .logger import logger


def collect_vars(expr: Expr, found: set[str] | None = None) -> set[str]:
    if found is None:
        found = set()
    if isinstance(expr, Var):
        found.add(expr.name)
        return found
    if isinstance(expr, Mux):
        collect_vars(expr.cond, found)
        collect_vars(expr.tval, found)
        collect_vars(expr.fval, found)
        return found
    if isinstance(expr, Op):
        for arg in expr.args:
            collect_vars(arg, found)
    return found


def collect_invalid_internal_vars(expr: Expr, found: set[str] | None = None) -> set[str]:
    if found is None:
        found = set()
    if isinstance(expr, Var):
        if expr.name.startswith("$"):
            found.add(expr.name)
        return found
    if isinstance(expr, Mux):
        collect_invalid_internal_vars(expr.cond, found)
        collect_invalid_internal_vars(expr.tval, found)
        collect_invalid_internal_vars(expr.fval, found)
        return found
    if isinstance(expr, Op):
        for arg in expr.args:
            collect_invalid_internal_vars(arg, found)
    return found


def flatten_priority(expr: Expr) -> tuple[Expr, list[OverrideCase]]:
    if isinstance(expr, Mux):
        default, overrides = flatten_priority(expr.fval)
        return default, [OverrideCase(expr.cond, expr.tval)] + overrides
    if isinstance(expr, Op) and expr.op == "pmux":
        base, data, sel = expr.args
        cases = [OverrideCase(slice_expr(sel, idx, 1), slice_expr(data, idx * expr.width, expr.width)) for idx in range(sel.width)]
        return base, cases
    return expr, []


def walk_expr(expr: Expr) -> Iterable[Expr]:
    yield expr
    if isinstance(expr, Mux):
        yield from walk_expr(expr.cond)
        yield from walk_expr(expr.tval)
        yield from walk_expr(expr.fval)
    elif isinstance(expr, Op):
        for arg in expr.args:
            yield from walk_expr(arg)


def render_expr(
    expr: Expr,
    shared_names: dict[Expr, str],
    skip_expr: Expr | None = None,
    simplify_cache: dict[Expr, Expr] | None = None,
) -> str:
    expr = simplify_expr(expr, simplify_cache)
    if expr in shared_names and expr is not skip_expr:
        return shared_names[expr]
    if isinstance(expr, Var):
        return canonical_id(expr.name)
    if isinstance(expr, Const):
        return format_const(expr.bits)
    if isinstance(expr, Mux):
        return (
            f"mux({render_expr(expr.cond, shared_names, simplify_cache=simplify_cache)}, "
            f"{render_expr(expr.tval, shared_names, simplify_cache=simplify_cache)}, "
            f"{render_expr(expr.fval, shared_names, simplify_cache=simplify_cache)})"
        )
    assert isinstance(expr, Op)
    if expr.op == "concat":
        return "{ " + " ".join(render_expr(arg, shared_names, simplify_cache=simplify_cache) for arg in expr.args) + " }"
    if expr.op == "slice":
        base = expr.args[0]
        offset = int(expr.attr("offset", 0))
        if isinstance(base, Const):
            return format_const(base.bits[offset : offset + expr.width])
        if isinstance(base, Var):
            return format_slice_name(base.name, offset, expr.width, base.width)
        hi = offset + expr.width - 1
        if expr.width == 1:
            return f"{render_expr(base, shared_names, simplify_cache=simplify_cache)}[{offset}]"
        return f"{render_expr(base, shared_names, simplify_cache=simplify_cache)}[{hi}:{offset}]"
    if expr.op == "pmux":
        base, data, sel = expr.args
        cases = [
            f"{render_expr(slice_expr(sel, idx, 1), shared_names, simplify_cache=simplify_cache)} => "
            f"{render_expr(slice_expr(data, idx * expr.width, expr.width), shared_names, simplify_cache=simplify_cache)}"
            for idx in range(sel.width)
        ]
        return f"pmux(default={render_expr(base, shared_names, simplify_cache=simplify_cache)}; " + "; ".join(cases) + ")"
    if expr.op in UNARY_OPS:
        token = UNARY_OPS[expr.op]
        inner = render_expr(expr.args[0], shared_names, simplify_cache=simplify_cache)
        if token == "bool":
            return f"bool({inner})"
        return f"({token}{inner})"
    if expr.op in BINARY_OPS:
        lhs = render_expr(expr.args[0], shared_names, simplify_cache=simplify_cache)
        rhs = render_expr(expr.args[1], shared_names, simplify_cache=simplify_cache)
        return f"({lhs} {BINARY_OPS[expr.op]} {rhs})"
    op_name = expr.op[1:] if expr.op.startswith("$") else expr.op
    args = ", ".join(render_expr(arg, shared_names, simplify_cache=simplify_cache) for arg in expr.args)
    return f"{op_name}({args})"


def render_value(expr: Expr, self_expr: Expr, shared_names: dict[Expr, str]) -> str:
    if expr == self_expr:
        return "hold"
    return render_expr(expr, shared_names, simplify_cache={})


def find_shared_exprs(default: Expr, overrides: list[OverrideCase]) -> list[Expr]:
    counts: Counter[Expr] = Counter()
    for expr in [default, *(ov.cond for ov in overrides), *(ov.value for ov in overrides)]:
        counts.update(walk_expr(expr))
    candidates = [
        expr
        for expr, count in counts.items()
        if count > 1 and not isinstance(expr, (Var, Const)) and complexity(expr) >= 5
    ]
    candidates.sort(key=lambda expr: (complexity(expr), render_expr(expr, {})))
    return candidates[:8]


def boundary_expr_from_sigspec(sig: SigSpec, wires: dict[str, WireInfo]) -> Expr:
    if sig.width == 0:
        return const_zero(0)
    parts_lsb: list[Expr] = []
    for chunk in sig.chunks:
        if isinstance(chunk, ConstChunk):
            parts_lsb.append(Const(bits=chunk.bits, width=chunk.width))
            continue
        base_width = wires.get(chunk.name, WireInfo(chunk.name)).width
        parts_lsb.append(Var(format_slice_name(chunk.name, chunk.offset, chunk.width, base_width), chunk.width))
    return concat_expr(list(reversed(parts_lsb)))


def format_reg_report(reg: RegInfo, expr: Expr, self_expr: Expr, boundary_vars: list[str]) -> str:
    default, overrides = flatten_priority(expr)
    default = simplify_expr(default)
    overrides = [OverrideCase(simplify_expr(override.cond), simplify_expr(override.value)) for override in overrides]
    expr_score = complexity(expr)
    shared_exprs: list[Expr] = []
    if expr_score <= SHARED_EXPR_COMPLEXITY_LIMIT and len(overrides) <= SHARED_EXPR_OVERRIDE_LIMIT:
        shared_exprs = find_shared_exprs(default, overrides)
    shared_names = {shared_expr: f"t{idx + 1}" for idx, shared_expr in enumerate(shared_exprs)}

    lines = [f"{canonical_id(reg.name)} @width: {reg.width}", "boundary:"]
    if boundary_vars:
        lines.extend(f"  {canonical_id(name)}" for name in boundary_vars)
    else:
        lines.append("  <none>")

    if shared_exprs:
        lines.append("shared:")
        for shared_expr in shared_exprs:
            lines.append(
                f"  {shared_names[shared_expr]} = {render_expr(shared_expr, shared_names, skip_expr=shared_expr, simplify_cache={})}"
            )

    lines.append("default:")
    lines.append(f"  {render_value(default, self_expr, shared_names)}")
    lines.append("priority overrides:")
    if overrides:
        for override in overrides:
            cond_text = render_expr(override.cond, shared_names, simplify_cache={})
            value_text = render_value(override.value, self_expr, shared_names)
            lines.append(f"  {cond_text} => {value_text}")
    else:
        lines.append("  <none>")
    return "\n".join(lines) + "\n"


def read_manifest(path: Path) -> dict[str, str]:
    targets: dict[str, str] = {}
    if not path.exists():
        return targets
    with path.open() as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for row in reader:
            file_name = row.get("file")
            reg_name = row.get("register")
            if file_name and reg_name:
                targets[file_name] = reg_name
    return targets


def analyze_input_cone(path: Path, target_reg: str | None = None) -> str:
    logger.log(f"{path.name}: parsing RTLIL")
    wires, cells, connects = parse_rtlil_dump(path)
    connects = optimize_same_name_connects(connects)
    logger.log(f"{path.name}: parsed wires={len(wires)}, cells={len(cells)}, connects={len(connects)}")
    drivers, boundaries, regs = build_graph(wires, cells, connects)
    logger.log(f"{path.name}: built graph drivers={len(drivers)}, regs={len(regs)}")
    extractor = ConeExtractor(wires, cells, drivers, boundaries)

    matching = (
        [reg for reg in regs if reg.name == target_reg or canonical_id(reg.name) == target_reg]
        if target_reg is not None
        else regs
    )
    if not matching:
        available = ", ".join(reg.name for reg in regs[:10])
        raise ValueError(f"no matching register found in {path.name}; available: {available}")

    reports: list[str] = []
    for reg in matching:
        extractor.start_reg(reg.name)
        expr = simplify_expr(extractor.expand_sigspec(reg.d_sig))
        invalid_vars = sorted(collect_invalid_internal_vars(expr))
        if invalid_vars:
            preview = ", ".join(invalid_vars[:8])
            raise ValueError(f"{reg.name}: unresolved internal temporaries escaped the cone boundary: {preview}")
        boundary_vars = extractor.finish_reg()
        self_expr = boundary_expr_from_sigspec(reg.q_sig, wires)
        reports.append(format_reg_report(reg, expr, self_expr, boundary_vars))
        logger.log(f"{reg.name}: formatted report with {len(boundary_vars)} boundary vars")
    return "\n".join(report.rstrip() for report in reports) + "\n"


def process_path(
    input_path: Path,
    output_path: Path | None,
    manifest_path: Path | None,
) -> None:
    if input_path.is_dir():
        manifest = read_manifest(manifest_path or input_path / "manifest.tsv")
        output_dir = output_path or input_path.parent / "reg_cones_expr"
        output_dir.mkdir(parents=True, exist_ok=True)
        il_files = sorted(path for path in input_path.glob("*.il") if path.name != "manifest.tsv")
        total = len(il_files)
        for index, il_file in enumerate(il_files, 1):
            target_reg = manifest.get(il_file.name)
            logger.log(f"[{index}/{total}] analyzing {il_file.name}")
            report = analyze_input_cone(il_file, target_reg=target_reg)
            out_file = output_dir / f"{il_file.stem}.txt"
            out_file.write_text(report)
            logger.log(f"[{index}/{total}] wrote {out_file}")
        return

    if manifest_path is not None:
        target_reg = read_manifest(manifest_path).get(input_path.name)
    else:
        sibling_manifest = input_path.parent / "manifest.tsv"
        target_reg = read_manifest(sibling_manifest).get(input_path.name)
    report = analyze_input_cone(input_path, target_reg=target_reg)
    if output_path is None:
        print(report, end="")
        return
    if output_path.is_dir():
        output_path.mkdir(parents=True, exist_ok=True)
        output_file = output_path / f"{input_path.stem}.txt"
    else:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_file = output_path
    output_file.write_text(report)
    logger.log(f"wrote {output_file}")
