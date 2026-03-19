from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .config import PARSE_PROGRESS_LINES, REG_CELL_HINTS
from .logger import logger


def canonical_id(name: str) -> str:
    return name[1:] if name.startswith("\\") else name


def looks_like_state_cell(cell_type: str, conns: dict[str, "SigSpec"]) -> bool:
    if "Q" not in conns or "D" not in conns:
        return False
    if cell_type in REG_CELL_HINTS:
        return True
    return "ff" in cell_type or "latch" in cell_type


@dataclass(frozen=True)
class WireChunk:
    name: str
    offset: int
    width: int


@dataclass(frozen=True)
class ConstChunk:
    bits: str  # LSB-first, width == len(bits)

    @property
    def width(self) -> int:
        return len(self.bits)


SigChunk = WireChunk | ConstChunk


@dataclass(frozen=True)
class SigSpec:
    chunks: tuple[SigChunk, ...] = ()

    @property
    def width(self) -> int:
        return sum(chunk.width for chunk in self.chunks)

    def is_const(self) -> bool:
        return bool(self.chunks) and all(isinstance(chunk, ConstChunk) for chunk in self.chunks)

    def const_bits(self) -> str:
        assert self.is_const()
        return "".join(chunk.bits for chunk in self.chunks)


@dataclass
class WireInfo:
    name: str
    width: int = 1
    is_input: bool = False
    is_output: bool = False
    terminal: bool = False


@dataclass
class CellInfo:
    name: str
    cell_type: str
    params: dict[str, str] = field(default_factory=dict)
    conns: dict[str, SigSpec] = field(default_factory=dict)


@dataclass
class RawCellInfo:
    name: str
    cell_type: str
    params: dict[str, str] = field(default_factory=dict)
    conns: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class SourceRef:
    kind: str
    width: int
    wire: str | None = None
    offset: int = 0
    bits: str | None = None
    cell: str | None = None
    port: str | None = None


@dataclass(frozen=True)
class DriverSegment:
    dest_offset: int
    width: int
    source: SourceRef


@dataclass(frozen=True)
class BoundaryBinding:
    start: int
    width: int
    var_name: str
    kind: str


@dataclass
class RegInfo:
    name: str
    cell_name: str
    cell_type: str
    q_sig: SigSpec
    d_sig: SigSpec
    width: int


ONE_BIT_CELL_PORTS = {
    "ARST",
    "CLK",
    "CLR",
    "CE",
    "C",
    "E",
    "EN",
    "G",
    "L",
    "LOAD",
    "R",
    "RST",
    "SET",
    "SRST",
}

def skip_ws(text: str, pos: int) -> int:
    while pos < len(text) and text[pos].isspace():
        pos += 1
    return pos


def parse_token_at(text: str, pos: int) -> tuple[str, int]:
    if text[pos] == "\\":
        end = pos + 1
        while end < len(text) and not text[end].isspace():
            end += 1
        return text[pos:end], end
    end = pos
    while end < len(text) and not text[end].isspace() and text[end] not in "{}":
        end += 1
    return text[pos:end], end


def parse_range_at(text: str, pos: int) -> tuple[int, int, int]:
    assert text[pos] == "["
    end = text.index("]", pos)
    body = text[pos + 1 : end]
    next_pos = end + 1
    if ":" in body:
        hi_text, lo_text = body.split(":", 1)
        hi = int(hi_text)
        lo = int(lo_text)
        if hi < lo:
            hi, lo = lo, hi
        return lo, hi - lo + 1, next_pos
    bit = int(body)
    return bit, 1, next_pos


def parse_atom_at(text: str, pos: int, wire_widths: dict[str, int]) -> tuple[SigSpec, int]:
    token, pos = parse_token_at(text, pos)
    pos = skip_ws(text, pos)
    if token[0].isdigit() and "'" in token:
        width_text, bit_text = token.split("'", 1)
        width = int(width_text)
        bits = bit_text.replace("_", "")
        if len(bits) == 1 and bits in {"0", "1", "x", "z"}:
            bits = bits * width
        if len(bits) != width:
            raise ValueError(f"constant width mismatch: {token}")
        return SigSpec((ConstChunk(bits=bits[::-1]),)), pos

    offset = 0
    width = wire_widths.get(token, 1)
    if pos < len(text) and text[pos] == "[":
        offset, width, pos = parse_range_at(text, pos)
    return SigSpec((WireChunk(name=token, offset=offset, width=width),)), pos


def parse_concat_at(text: str, pos: int, wire_widths: dict[str, int]) -> tuple[SigSpec, int]:
    assert text[pos] == "{"
    pos += 1
    items: list[SigSpec] = []
    while True:
        pos = skip_ws(text, pos)
        if pos >= len(text):
            raise ValueError("unterminated concat")
        if text[pos] == "}":
            pos += 1
            break
        if text[pos] == "{":
            raise ValueError("nested concat is not supported")
        item, pos = parse_atom_at(text, pos, wire_widths)
        items.append(item)
    chunks: list[SigChunk] = []
    for item in reversed(items):
        chunks.extend(item.chunks)
    return SigSpec(tuple(chunks)), pos


def parse_sigspec_at(text: str, pos: int, wire_widths: dict[str, int]) -> tuple[SigSpec, int]:
    pos = skip_ws(text, pos)
    if pos >= len(text):
        raise ValueError("unexpected end of signal spec")
    if text[pos] == "{":
        return parse_concat_at(text, pos, wire_widths)
    return parse_atom_at(text, pos, wire_widths)


def parse_sigspec_text(text: str, wire_widths: dict[str, int]) -> SigSpec:
    sig, pos = parse_sigspec_at(text, 0, wire_widths)
    pos = skip_ws(text, pos)
    if pos != len(text):
        raise ValueError(f"unexpected trailing text in signal spec: {text[pos:]}")
    return sig


def split_sigspec_pair(text: str, wire_widths: dict[str, int]) -> tuple[str, str]:
    _, pos = parse_sigspec_at(text, 0, wire_widths)
    return text[:pos].strip(), text[pos:].strip()


def parse_wire_decl(line: str) -> WireInfo:
    tokens = line.split()
    name = tokens[-1]
    info = WireInfo(name=name)
    idx = 1
    while idx < len(tokens) - 1:
        token = tokens[idx]
        match token:
            case "width":
                info.width = int(tokens[idx + 1])
                idx += 2
            case "input":
                info.is_input = True
                info.terminal = True
                idx += 2
            case "output":
                info.is_output = True
                info.terminal = True
                idx += 2
            case "inout":
                info.is_input = True
                info.is_output = True
                info.terminal = True
                idx += 2
            case _:
                idx += 1
    return info


def infer_unknown_whole_wire(sig: SigSpec, target_width: int, wire_widths: dict[str, int]) -> tuple[str, int] | None:
    if sig.width == target_width:
        return None
    if len(sig.chunks) != 1:
        return None
    chunk = sig.chunks[0]
    if not isinstance(chunk, WireChunk):
        return None
    if chunk.offset != 0 or chunk.width != 1:
        return None
    if chunk.name in wire_widths:
        return None
    return chunk.name, target_width


def widen_unknown_whole_wire(sig: SigSpec, target_width: int, wire_widths: dict[str, int]) -> SigSpec:
    guess = infer_unknown_whole_wire(sig, target_width, wire_widths)
    if guess is None:
        return sig
    name, width = guess
    wire_widths[name] = width
    return SigSpec((WireChunk(name=name, offset=0, width=width),))


def infer_cell_port_width(cell: CellInfo, port_name: str) -> int | None:
    width = int(cell.params["WIDTH"]) if "WIDTH" in cell.params else None
    s_width = int(cell.params["S_WIDTH"]) if "S_WIDTH" in cell.params else None

    if f"{port_name}_WIDTH" in cell.params:
        return int(cell.params[f"{port_name}_WIDTH"])

    if cell.cell_type == "$pmux":
        if port_name == "B" and width is not None and s_width is not None:
            return width * s_width
        if port_name == "S" and s_width is not None:
            return s_width

    if cell.cell_type == "$bmux":
        if port_name == "B" and width is not None and s_width is not None:
            return width * (1 << s_width)
        if port_name == "S" and s_width is not None:
            return s_width

    if cell.cell_type == "$bwmux" and width is not None:
        if port_name in {"A", "B", "Y", "S"}:
            return width

    if port_name in {"A", "B", "Y", "Q", "D"} and width is not None:
        return width
    if port_name == "S":
        if s_width is not None:
            return s_width
        if cell.cell_type == "$mux":
            return 1
    if port_name in ONE_BIT_CELL_PORTS:
        return 1
    return None


def ensure_sig_wires(sig: SigSpec, wires: dict[str, WireInfo]) -> None:
    for chunk in sig.chunks:
        if isinstance(chunk, WireChunk):
            wires.setdefault(chunk.name, WireInfo(name=chunk.name, width=chunk.width))


def normalize_sig_width(
    sig: SigSpec,
    expected_width: int | None,
    wire_widths: dict[str, int],
    context: str,
) -> SigSpec:
    if expected_width is None or sig.width == expected_width:
        return sig
    widened = widen_unknown_whole_wire(sig, expected_width, wire_widths)
    if widened.width != expected_width:
        raise ValueError(f"{context}: width mismatch, expected {expected_width}, got {sig.width}")
    return widened


def resolve_raw_netlist(
    wires: dict[str, WireInfo],
    raw_cells: dict[str, RawCellInfo],
    raw_connects: list[tuple[str, str]],
) -> tuple[dict[str, WireInfo], dict[str, CellInfo], list[tuple[SigSpec, SigSpec]]]:
    wire_widths = {name: info.width for name, info in wires.items()}
    cells: dict[str, CellInfo] = {}
    connects: list[tuple[SigSpec, SigSpec]] = []
    sig_cache: dict[str, SigSpec] = {}

    def parse_cached(text: str) -> SigSpec:
        cached = sig_cache.get(text)
        if cached is not None:
            return cached
        sig = parse_sigspec_text(text, wire_widths)
        if all(
            isinstance(chunk, ConstChunk) or chunk.name in wire_widths
            for chunk in sig.chunks
        ):
            sig_cache[text] = sig
        return sig

    total_cells = len(raw_cells)
    for index, raw_cell in enumerate(raw_cells.values(), 1):
        cell = CellInfo(name=raw_cell.name, cell_type=raw_cell.cell_type, params=dict(raw_cell.params))
        for port_name, rhs_text in raw_cell.conns.items():
            sig = parse_cached(rhs_text)
            sig = normalize_sig_width(
                sig,
                infer_cell_port_width(cell, port_name),
                wire_widths,
                f"{cell.name}.{port_name}",
            )
            ensure_sig_wires(sig, wires)
            cell.conns[port_name] = sig
        cells[cell.name] = cell
        if index % PARSE_PROGRESS_LINES == 0:
            logger.log(
                f"resolve: parsed {index}/{total_cells} cells, {len(connects)}/{len(raw_connects)} connects, "
                f"sig_cache={len(sig_cache)}"
            )

    total_connects = len(raw_connects)
    for index, (lhs_text, rhs_text) in enumerate(raw_connects, 1):
        lhs = parse_cached(lhs_text)
        rhs = parse_cached(rhs_text)
        if lhs.width != rhs.width:
            lhs = widen_unknown_whole_wire(lhs, rhs.width, wire_widths)
            rhs = widen_unknown_whole_wire(rhs, lhs.width, wire_widths)
        ensure_sig_wires(lhs, wires)
        ensure_sig_wires(rhs, wires)
        connects.append((lhs, rhs))
        if index % PARSE_PROGRESS_LINES == 0:
            logger.log(
                f"resolve: parsed {len(cells)}/{total_cells} cells, {index}/{total_connects} connects, "
                f"sig_cache={len(sig_cache)}"
            )

    return wires, cells, connects


def parse_rtlil_dump(
    path: Path,
) -> tuple[dict[str, WireInfo], dict[str, CellInfo], list[tuple[SigSpec, SigSpec]]]:
    wires: dict[str, WireInfo] = {}
    wire_widths: dict[str, int] = {}
    raw_cells: dict[str, RawCellInfo] = {}
    raw_connects: list[tuple[str, str]] = []
    current_cell: RawCellInfo | None = None

    with path.open() as fh:
        for line_count, raw_line in enumerate(fh, 1):
            line = raw_line.strip()
            if not line or line.startswith("attribute "):
                continue

            if current_cell is not None:
                if line == "end":
                    raw_cells[current_cell.name] = current_cell
                    current_cell = None
                    continue
                if line.startswith("parameter "):
                    _, key, value = line.split(None, 2)
                    current_cell.params[canonical_id(key)] = value
                    continue
                if line.startswith("connect "):
                    _, port, rhs_text = line.split(None, 2)
                    port_name = canonical_id(port)
                    current_cell.conns[port_name] = rhs_text.strip()
                    continue
                continue

            if line.startswith("wire "):
                info = parse_wire_decl(line)
                wires[info.name] = info
                wire_widths[info.name] = info.width
                continue

            if line.startswith("cell "):
                _, cell_type, name = line.split(None, 2)
                current_cell = RawCellInfo(name=name, cell_type=cell_type)
                continue

            if line.startswith("connect "):
                rest = line[len("connect ") :]
                lhs_text, rhs_text = split_sigspec_pair(rest, wire_widths)
                raw_connects.append((lhs_text, rhs_text))

    if current_cell is not None:
        raw_cells[current_cell.name] = current_cell

    return resolve_raw_netlist(wires, raw_cells, raw_connects)


def iter_aligned_pairs(lhs: SigSpec, rhs: SigSpec) -> Iterable[tuple[WireChunk, SourceRef]]:
    if lhs.width != rhs.width:
        raise ValueError(f"connect width mismatch: lhs={lhs.width} rhs={rhs.width}")
    lhs_chunks = list(lhs.chunks)
    rhs_chunks = list(rhs.chunks)
    li = ri = 0
    l_used = r_used = 0
    while li < len(lhs_chunks):
        lchunk = lhs_chunks[li]
        rchunk = rhs_chunks[ri]
        if not isinstance(lchunk, WireChunk):
            raise ValueError("unexpected non-wire connect LHS")
        lw = lchunk.width - l_used
        rw = rchunk.width - r_used
        take = min(lw, rw)
        dest = WireChunk(lchunk.name, lchunk.offset + l_used, take)
        if isinstance(rchunk, WireChunk):
            source = SourceRef(kind="wire", wire=rchunk.name, offset=rchunk.offset + r_used, width=take)
        else:
            source = SourceRef(kind="const", bits=rchunk.bits[r_used : r_used + take], width=take)
        yield dest, source
        l_used += take
        r_used += take
        if l_used == lchunk.width:
            li += 1
            l_used = 0
        if r_used == rchunk.width:
            ri += 1
            r_used = 0


def iter_dest_port_pairs(dest: SigSpec, cell_name: str, port_name: str) -> Iterable[tuple[WireChunk, SourceRef]]:
    src_offset = 0
    for chunk in dest.chunks:
        if not isinstance(chunk, WireChunk):
            raise ValueError("unexpected non-wire cell output")
        yield chunk, SourceRef(kind="cell", cell=cell_name, port=port_name, offset=src_offset, width=chunk.width)
        src_offset += chunk.width
