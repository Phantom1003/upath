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


def parse_range_token(token: str) -> tuple[int, int]:
    assert token.startswith("[") and token.endswith("]")
    body = token[1:-1]
    if ":" in body:
        hi_text, lo_text = body.split(":", 1)
        hi = int(hi_text)
        lo = int(lo_text)
        if hi < lo:
            hi, lo = lo, hi
        return lo, hi - lo + 1
    bit = int(body)
    return bit, 1


def get_wire_width(wires: dict[str, WireInfo], name: str) -> int:
    info = wires.get(name)
    if info is None:
        raise ValueError(f"reference to undeclared wire: {name}")
    return info.width


def build_atom_sig(token: str, range_token: str | None, wires: dict[str, WireInfo]) -> SigSpec:
    sig: SigSpec
    if token in {"0", "1", "x", "z"}:
        sig = SigSpec((ConstChunk(bits=token),))
    elif token.isdigit():
        value = int(token, 10)
        width = max(1, value.bit_length())
        bits = f"{value:0{width}b}"[::-1]
        sig = SigSpec((ConstChunk(bits=bits),))
    elif token[0].isdigit() and "'" in token:
        width_text, bit_text = token.split("'", 1)
        width = int(width_text)
        bits = bit_text.replace("_", "")
        if len(bits) == 1 and bits in {"0", "1", "x", "z"}:
            bits = bits * width
        if len(bits) != width:
            raise ValueError(f"constant width mismatch: {token}")
        sig = SigSpec((ConstChunk(bits=bits[::-1]),))
    else:
        sig = SigSpec((WireChunk(name=token, offset=0, width=get_wire_width(wires, token)),))

    if range_token is None:
        return sig

    offset, width = parse_range_token(range_token)
    if sig.is_const():
        bits = sig.const_bits()
        if offset + width > len(bits):
            raise ValueError(f"constant slice out of range: {token} {range_token}")
        return SigSpec((ConstChunk(bits=bits[offset : offset + width]),))

    chunk = sig.chunks[0]
    assert isinstance(chunk, WireChunk)
    return SigSpec((WireChunk(name=chunk.name, offset=chunk.offset + offset, width=width),))


def parse_sigspec_from_tokens(
    tokens: list[str],
    pos: int,
    wires: dict[str, WireInfo],
) -> tuple[SigSpec, int]:
    if pos >= len(tokens):
        raise ValueError("empty signal spec")
    token = tokens[pos]
    pos += 1
    if token != "{":
        range_token = None
        if pos < len(tokens) and tokens[pos].startswith("["):
            range_token = tokens[pos]
            pos += 1
        return build_atom_sig(token, range_token, wires), pos

    items: list[SigSpec] = []
    while pos < len(tokens):
        token = tokens[pos]
        pos += 1
        if token == "{":
            raise ValueError("nested concat is not supported")
        if token == "}":
            chunks: list[SigChunk] = []
            for item in reversed(items):
                chunks.extend(item.chunks)
            return SigSpec(tuple(chunks)), pos
        range_token = None
        if pos < len(tokens) and tokens[pos].startswith("["):
            range_token = tokens[pos]
            pos += 1
        items.append(build_atom_sig(token, range_token, wires))

    raise ValueError("unterminated concat")


def parse_connect_line(text: str, wires: dict[str, WireInfo]) -> tuple[SigSpec, SigSpec]:
    tokens = text.split()
    lhs, pos = parse_sigspec_from_tokens(tokens, 0, wires)
    rhs, pos = parse_sigspec_from_tokens(tokens, pos, wires)
    if pos != len(tokens):
        raise ValueError(f"unexpected trailing tokens in connect: {' '.join(tokens[pos:])}")
    return lhs, rhs


def parse_cell_connect_line(
    text: str,
    wires: dict[str, WireInfo],
    expected_width: int | None = None,
    signed: bool = False,
) -> tuple[str, SigSpec]:
    tokens = text.split()
    if not tokens:
        raise ValueError("empty cell connect")
    port_name = canonical_id(tokens[0])
    sig, pos = parse_sigspec_from_tokens(tokens, 1, wires)
    if pos != len(tokens):
        raise ValueError(f"unexpected trailing tokens in cell connect: {' '.join(tokens[pos:])}")
    if sig.is_const() and expected_width is not None and sig.width != expected_width:
        sig = normalize_const_width(sig, expected_width, signed=signed)
    return port_name, sig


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


def infer_cell_port_width(cell: CellInfo, port_name: str) -> int | None:
    if port_name in {"CLK", "EN", "ARST", "ALOAD", "SRST"}:
        return 1

    if port_name in {"D", "Q", "AD"} and "WIDTH" in cell.params:
        return int(cell.params["WIDTH"])

    if f"{port_name}_WIDTH" in cell.params:
        return int(cell.params[f"{port_name}_WIDTH"])

    if cell.cell_type == "$mux":
        if port_name in {"A", "B", "Y"}:
            return int(cell.params["WIDTH"])
        if port_name == "S" :
            return 1

    if cell.cell_type == "$pmux":
        if port_name == "B":
            return int(cell.params["WIDTH"]) * int(cell.params["S_WIDTH"])
        if port_name in {"A", "Y"}:
            return int(cell.params["WIDTH"])
        if port_name == "S":
            return int(cell.params["S_WIDTH"])

    if cell.cell_type == "$bwmux":
        if port_name in {"A", "B", "Y", "S"}:
            return int(cell.params["WIDTH"])

    if cell.cell_type == "$memrd_v2":
        if port_name == "DATA":
            return int(cell.params["WIDTH"])
        if port_name == "ADDR":
            return int(cell.params["ABITS"])

    if port_name == "Y":
        if "WIDTH" in cell.params:
            return int(cell.params["WIDTH"])
        if "Y_WIDTH" in cell.params:
            return int(cell.params["Y_WIDTH"])
        return None

    if port_name in {"A", "B"}:
        if "WIDTH" in cell.params:
            return int(cell.params["WIDTH"])
        return None

    return None


def is_signed_port(cell: CellInfo, port_name: str) -> bool:
    signed = cell.params.get(f"{port_name}_SIGNED")
    return signed == "1"


def normalize_const_width(sig: SigSpec, expected_width: int, signed: bool) -> SigSpec:
    bits = sig.const_bits()
    if len(bits) == expected_width:
        return sig
    if len(bits) > expected_width:
        return SigSpec((ConstChunk(bits=bits[:expected_width]),))
    fill = bits[-1] if signed and bits and bits[-1] in {"0", "1"} else "0"
    return SigSpec((ConstChunk(bits=bits + fill * (expected_width - len(bits))),))


def is_undeclared_wire_error(exc: ValueError) -> bool:
    return "reference to undeclared wire:" in str(exc)


def parse_rtlil_dump(
    path: Path,
) -> tuple[dict[str, WireInfo], dict[str, CellInfo], list[tuple[SigSpec, SigSpec]]]:
    wires: dict[str, WireInfo] = {}
    cells: dict[str, CellInfo] = {}
    connects: list[tuple[SigSpec, SigSpec]] = []
    current_cell: CellInfo | None = None

    with path.open() as fh:
        for _, raw_line in enumerate(fh, 1):
            line = raw_line.strip()
            if not line or line.startswith("attribute "):
                continue

            if current_cell is not None:
                if line == "end":
                    cells[current_cell.name] = current_cell
                    current_cell = None
                    continue
                if line.startswith("parameter "):
                    _, key, value = line.split(None, 2)
                    current_cell.params[canonical_id(key)] = value
                    continue
                if line.startswith("connect "):
                    port_name = canonical_id(line.split()[1])
                    expected_width = infer_cell_port_width(current_cell, port_name)
                    signed = is_signed_port(current_cell, port_name)
                    port_name, sig = parse_cell_connect_line(
                        line[len("connect "):],
                        wires,
                        expected_width=expected_width,
                        signed=signed,
                    )
                    current_cell.conns[port_name] = sig
                    continue
                continue

            if line.startswith("wire "):
                info = parse_wire_decl(line)
                wires[info.name] = info
                continue

            if line.startswith("cell "):
                _, cell_type, name = line.split(None, 2)
                current_cell = CellInfo(name=name, cell_type=cell_type)
                continue

            if line.startswith("connect "):
                rest = line[len("connect ") :]
                try:
                    lhs, rhs = parse_connect_line(rest, wires)
                except ValueError as exc:
                    if is_undeclared_wire_error(exc):
                        continue
                    raise exc
                if lhs.width != rhs.width:
                    if rhs.is_const():
                        rhs = normalize_const_width(rhs, lhs.width, signed=False)
                    else:
                        raise ValueError(f"Unbalenced connect {line}.")
                connects.append((lhs, rhs))

    # if current_cell is not None:
    #     cells[current_cell.name] = current_cell

    return wires, cells, connects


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
