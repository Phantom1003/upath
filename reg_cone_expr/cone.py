from __future__ import annotations

import time
from bisect import bisect_right
from collections import defaultdict

from .config import BINARY_OPS, COMMON_OUTPUT_PORTS, PROGRESS_INTERVAL_SEC, UNARY_OPS
from .dag import Const, Expr, Op, Var, const_zero, format_slice_name
from .opt import binary_expr, concat_expr, mux_expr, slice_expr, unary_expr
from .rtlil import (
    BoundaryBinding,
    CellInfo,
    ConstChunk,
    DriverSegment,
    RegInfo,
    SigSpec,
    SourceRef,
    WireChunk,
    WireInfo,
    iter_aligned_pairs,
    iter_dest_port_pairs,
    looks_like_state_cell,
    logger,
)


def infer_reg_name(cell: CellInfo) -> str:
    q_sig = cell.conns["Q"]
    if len(q_sig.chunks) == 1 and isinstance(q_sig.chunks[0], WireChunk):
        q = q_sig.chunks[0]
        return q.name
    if cell.name.startswith("$driver$"):
        return cell.name[len("$driver$") :]
    return cell.name


def output_ports(cell: CellInfo) -> tuple[str, ...]:
    if looks_like_state_cell(cell.cell_type, cell.conns):
        return ("Q",)
    ports: list[str] = []
    for port in COMMON_OUTPUT_PORTS:
        if port in cell.conns:
            ports.append(port)
    if ports:
        return tuple(ports)
    return ()


def build_graph(
    wires: dict[str, WireInfo], cells: dict[str, CellInfo], connects: list[tuple[SigSpec, SigSpec]]
) -> tuple[dict[str, list[DriverSegment]], dict[str, list[BoundaryBinding]], list[RegInfo]]:
    drivers: dict[str, list[DriverSegment]] = defaultdict(list)
    boundaries: dict[str, list[BoundaryBinding]] = defaultdict(list)
    regs: list[RegInfo] = []

    for wire in wires.values():
        if wire.is_input:
            boundaries[wire.name].append(
                BoundaryBinding(start=0, width=wire.width, var_name=wire.name, kind="input")
            )

    for cell in cells.values():
        if looks_like_state_cell(cell.cell_type, cell.conns):
            reg_name = infer_reg_name(cell)
            reg = RegInfo(
                name=reg_name,
                cell_name=cell.name,
                cell_type=cell.cell_type,
                q_sig=cell.conns["Q"],
                d_sig=cell.conns["D"],
                width=cell.conns["Q"].width,
            )
            regs.append(reg)
            for chunk in reg.q_sig.chunks:
                if not isinstance(chunk, WireChunk):
                    continue
                base_width = wires.get(chunk.name, WireInfo(chunk.name)).width
                var_name = format_slice_name(chunk.name, chunk.offset, chunk.width, base_width)
                boundaries[chunk.name].append(
                    BoundaryBinding(start=chunk.offset, width=chunk.width, var_name=var_name, kind="reg")
                )
            continue

        for port_name in output_ports(cell):
            if port_name not in cell.conns:
                continue
            for dest, source in iter_dest_port_pairs(cell.conns[port_name], cell.name, port_name):
                drivers[dest.name].append(DriverSegment(dest.offset, dest.width, source))

    for lhs, rhs in connects:
        try:
            pairs = iter_aligned_pairs(lhs, rhs)
            for dest, source in pairs:
                drivers[dest.name].append(DriverSegment(dest.offset, dest.width, source))
        except ValueError:
            continue

    for name, entries in drivers.items():
        entries.sort(key=lambda entry: (entry.dest_offset, entry.width))
    for name, entries in boundaries.items():
        entries.sort(key=lambda entry: (entry.start, entry.width))

    return drivers, boundaries, regs


class ConeExtractor:
    def __init__(
        self,
        wires: dict[str, WireInfo],
        cells: dict[str, CellInfo],
        drivers: dict[str, list[DriverSegment]],
        boundaries: dict[str, list[BoundaryBinding]],
    ):
        self.wires = wires
        self.cells = cells
        self.drivers = drivers
        self.driver_starts = {name: [entry.dest_offset for entry in entries] for name, entries in drivers.items()}
        self.boundaries = boundaries
        self.slice_cache: dict[tuple[str, int, int], Expr] = {}
        self.cell_cache: dict[tuple[str, str], Expr] = {}
        self.active_slices: set[tuple[str, int, int]] = set()
        self.current_reg_name = "<unknown>"
        self.current_boundary_vars: set[str] = set()
        self.expanded_slice_count = 0
        self.built_cell_expr_count = 0
        self.last_progress_time = time.monotonic()

    def start_reg(self, reg_name: str) -> None:
        self.current_reg_name = reg_name
        self.current_boundary_vars = set()
        self.expanded_slice_count = 0
        self.built_cell_expr_count = 0
        self.last_progress_time = time.monotonic()
        logger.log(f"{reg_name}: expanding next-state cone")

    def finish_reg(self) -> list[str]:
        self._maybe_report(force=True)
        return sorted(self.current_boundary_vars)

    def _maybe_report(self, force: bool = False) -> None:
        now = time.monotonic()
        if not force and now - self.last_progress_time < PROGRESS_INTERVAL_SEC:
            return
        self.last_progress_time = now
        logger.log(
            f"{self.current_reg_name}: expanded {self.expanded_slice_count} slices, "
            f"built {self.built_cell_expr_count} cell exprs, "
            f"slice_cache={len(self.slice_cache)}, cell_cache={len(self.cell_cache)}"
        )

    def expand_sigspec(self, sig: SigSpec) -> Expr:
        if sig.width == 0:
            return const_zero(0)
        if sig.is_const():
            return Const(bits=sig.const_bits(), width=sig.width)
        parts_lsb: list[Expr] = []
        for chunk in sig.chunks:
            if isinstance(chunk, ConstChunk):
                parts_lsb.append(Const(bits=chunk.bits, width=chunk.width))
            else:
                parts_lsb.append(self.expand_wire_slice(chunk.name, chunk.offset, chunk.width))
        return concat_expr(list(reversed(parts_lsb)))

    def expand_wire_slice(self, wire_name: str, offset: int, width: int) -> Expr:
        key = (wire_name, offset, width)
        if key in self.slice_cache:
            return self.slice_cache[key]
        boundary = self.lookup_boundary(wire_name, offset, width)
        if boundary is not None:
            self.slice_cache[key] = boundary
            return boundary
        if key in self.active_slices:
            base_width = self.wires.get(wire_name, WireInfo(wire_name)).width
            fallback = Var(format_slice_name(wire_name, offset, width, base_width), width)
            self.slice_cache[key] = fallback
            return fallback
        self.active_slices.add(key)
        segments = self.lookup_driver_segments(wire_name, offset, width)
        if not segments:
            base_width = self.wires.get(wire_name, WireInfo(wire_name)).width
            expr = Var(format_slice_name(wire_name, offset, width, base_width), width)
        elif len(segments) == 1 and segments[0][0] == offset and segments[0][1] == width:
            expr = self.expand_source(segments[0][2])
        else:
            parts_lsb = [self.expand_source(source) for _, _, source in segments]
            expr = concat_expr(list(reversed(parts_lsb)))
        self.active_slices.remove(key)
        self.expanded_slice_count += 1
        self._maybe_report()
        self.slice_cache[key] = expr
        return expr

    def lookup_boundary(self, wire_name: str, offset: int, width: int) -> Expr | None:
        for binding in self.boundaries.get(wire_name, []):
            if binding.start <= offset and offset + width <= binding.start + binding.width:
                self.current_boundary_vars.add(binding.var_name)
                base = Var(binding.var_name, binding.width)
                rel = offset - binding.start
                return slice_expr(base, rel, width)
        return None

    def lookup_driver_segments(self, wire_name: str, offset: int, width: int) -> list[tuple[int, int, SourceRef]]:
        entries = self.drivers.get(wire_name, [])
        if not entries:
            return []
        starts = self.driver_starts[wire_name]
        pos = offset
        limit = offset + width
        result: list[tuple[int, int, SourceRef]] = []
        while pos < limit:
            idx = bisect_right(starts, pos) - 1
            match = None
            while idx >= 0:
                entry = entries[idx]
                if entry.dest_offset <= pos < entry.dest_offset + entry.width:
                    match = entry
                    break
                idx -= 1
            if match is None:
                break
            take = min(limit, match.dest_offset + match.width) - pos
            source = match.source
            source_offset = source.offset + (pos - match.dest_offset)
            result.append((pos, take, SourceRef(**{**source.__dict__, "offset": source_offset, "width": take})))
            pos += take
        if result and result[-1][0] + result[-1][1] != limit:
            return []
        return result

    def expand_source(self, source: SourceRef) -> Expr:
        if source.kind == "const":
            return Const(bits=source.bits or "", width=source.width)
        if source.kind == "wire":
            assert source.wire is not None
            return self.expand_wire_slice(source.wire, source.offset, source.width)
        assert source.cell is not None and source.port is not None
        return self.expand_cell_output(source.cell, source.port, source.offset, source.width)

    def expand_cell_output(self, cell_name: str, port_name: str, offset: int, width: int) -> Expr:
        cache_key = (cell_name, port_name)
        if cache_key not in self.cell_cache:
            self.cell_cache[cache_key] = self.build_cell_expr(self.cells[cell_name], port_name)
        full_expr = self.cell_cache[cache_key]
        return slice_expr(full_expr, offset, width)

    def build_cell_expr(self, cell: CellInfo, port_name: str) -> Expr:
        if port_name not in cell.conns:
            raise KeyError(f"cell {cell.name} has no port {port_name}")
        self.built_cell_expr_count += 1
        self._maybe_report()
        y_width = cell.conns[port_name].width
        cell_type = cell.cell_type
        if cell_type in UNARY_OPS:
            return unary_expr(cell_type, self.expand_sigspec(cell.conns["A"]), y_width)
        if cell_type in BINARY_OPS:
            return binary_expr(cell_type, self.expand_sigspec(cell.conns["A"]), self.expand_sigspec(cell.conns["B"]), y_width)
        if cell_type == "$mux":
            return mux_expr(
                self.expand_sigspec(cell.conns["S"]),
                self.expand_sigspec(cell.conns["B"]),
                self.expand_sigspec(cell.conns["A"]),
                y_width,
            )
        if cell_type == "$pmux":
            base = self.expand_sigspec(cell.conns["A"])
            data = self.expand_sigspec(cell.conns["B"])
            sel = self.expand_sigspec(cell.conns["S"])
            if sel.width == 1:
                return mux_expr(sel, slice_expr(data, 0, y_width), base, y_width)
            return Op("pmux", (base, data, sel), y_width)
        if cell_type == "$slice":
            offset_value = int(cell.params.get("OFFSET", "0"))
            return slice_expr(self.expand_sigspec(cell.conns["A"]), offset_value, y_width)
        if cell_type == "$concat":
            return concat_expr([self.expand_sigspec(cell.conns["B"]), self.expand_sigspec(cell.conns["A"])])
        args: list[Expr] = []
        for port, sig in sorted(cell.conns.items()):
            if port == port_name:
                continue
            args.append(self.expand_sigspec(sig))
        return Op(cell_type, tuple(args), y_width)
