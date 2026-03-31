from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CellModel:
    input_ports: tuple[str, ...] = ()
    output_ports: tuple[str, ...] = ()
    inout_ports: tuple[str, ...] = ()
    state_q_port: str | None = None
    state_d_port: str | None = None
    expr_arity: int | None = None
    expr_token: str | None = None


# Modeled from build/install/share/yosys/simlib.v.
YOSYS_SIMLIB_CELL_MODELS: dict[str, CellModel] = {
    "$not": CellModel(input_ports=("A",), output_ports=("Y",), expr_arity=1, expr_token="~"),
    "$pos": CellModel(input_ports=("A",), output_ports=("Y",), expr_arity=1, expr_token="+"),
    "$buf": CellModel(input_ports=("A",), output_ports=("Y",)),
    "$neg": CellModel(input_ports=("A",), output_ports=("Y",), expr_arity=1, expr_token="-"),
    "$and": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="&"),
    "$or": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="|"),
    "$xor": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="^"),
    "$xnor": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="~^"),
    "$reduce_and": CellModel(input_ports=("A",), output_ports=("Y",), expr_arity=1, expr_token="&"),
    "$reduce_or": CellModel(input_ports=("A",), output_ports=("Y",), expr_arity=1, expr_token="|"),
    "$reduce_xor": CellModel(input_ports=("A",), output_ports=("Y",), expr_arity=1, expr_token="^"),
    "$reduce_xnor": CellModel(input_ports=("A",), output_ports=("Y",), expr_arity=1, expr_token="~^"),
    "$reduce_bool": CellModel(input_ports=("A",), output_ports=("Y",), expr_arity=1, expr_token="bool"),
    "$shl": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="<<"),
    "$shr": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token=">>"),
    "$sshl": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="<<<"),
    "$sshr": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token=">>>"),
    "$shift": CellModel(input_ports=("A", "B"), output_ports=("Y",)),
    "$shiftx": CellModel(input_ports=("A", "B"), output_ports=("Y",)),
    "$fa": CellModel(input_ports=("A", "B", "C"), output_ports=("X", "Y")),
    "$lcu": CellModel(input_ports=("P", "G", "CI"), output_ports=("CO",)),
    "$alu": CellModel(input_ports=("A", "B", "CI", "BI"), output_ports=("X", "Y", "CO")),
    "$lt": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="<"),
    "$le": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="<="),
    "$eq": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="=="),
    "$ne": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="!="),
    "$eqx": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="==?"),
    "$nex": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="!=?"),
    "$ge": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token=">="),
    "$gt": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token=">"),
    "$add": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="+"),
    "$sub": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="-"),
    "$mul": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="*"),
    "$macc": CellModel(input_ports=("A", "B"), output_ports=("Y",)),
    "$macc_v2": CellModel(input_ports=("A", "B", "C"), output_ports=("Y",)),
    "$div": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="/"),
    "$mod": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="%"),
    "$divfloor": CellModel(input_ports=("A", "B"), output_ports=("Y",)),
    "$modfloor": CellModel(input_ports=("A", "B"), output_ports=("Y",)),
    "$pow": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="**"),
    "$logic_not": CellModel(input_ports=("A",), output_ports=("Y",), expr_arity=1, expr_token="!"),
    "$logic_and": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="&&"),
    "$logic_or": CellModel(input_ports=("A", "B"), output_ports=("Y",), expr_arity=2, expr_token="||"),
    "$slice": CellModel(input_ports=("A",), output_ports=("Y",)),
    "$concat": CellModel(input_ports=("A", "B"), output_ports=("Y",)),
    "$mux": CellModel(input_ports=("A", "B", "S"), output_ports=("Y",)),
    "$bmux": CellModel(input_ports=("A", "S"), output_ports=("Y",)),
    "$pmux": CellModel(input_ports=("A", "B", "S"), output_ports=("Y",)),
    "$demux": CellModel(input_ports=("A", "S"), output_ports=("Y",)),
    "$lut": CellModel(input_ports=("A",), output_ports=("Y",)),
    "$sop": CellModel(input_ports=("A",), output_ports=("Y",)),
    "$tribuf": CellModel(input_ports=("A", "EN"), output_ports=("Y",)),
    "$specify2": CellModel(input_ports=("EN", "SRC", "DST")),
    "$specify3": CellModel(input_ports=("EN", "SRC", "DST", "DAT")),
    "$specrule": CellModel(input_ports=("EN_SRC", "EN_DST", "SRC", "DST")),
    "$bweqx": CellModel(input_ports=("A", "B"), output_ports=("Y",)),
    "$bwmux": CellModel(input_ports=("A", "B", "S"), output_ports=("Y",)),
    "$assert": CellModel(input_ports=("A", "EN")),
    "$assume": CellModel(input_ports=("A", "EN")),
    "$live": CellModel(input_ports=("A", "EN")),
    "$fair": CellModel(input_ports=("A", "EN")),
    "$cover": CellModel(input_ports=("A", "EN")),
    "$initstate": CellModel(output_ports=("Y",)),
    "$anyconst": CellModel(output_ports=("Y",)),
    "$anyseq": CellModel(output_ports=("Y",)),
    "$anyinit": CellModel(input_ports=("D",), output_ports=("Q",), state_q_port="Q", state_d_port="D"),
    "$allconst": CellModel(output_ports=("Y",)),
    "$allseq": CellModel(output_ports=("Y",)),
    "$equiv": CellModel(input_ports=("A", "B"), output_ports=("Y",)),
    "$print": CellModel(input_ports=("EN", "TRG", "ARGS")),
    "$check": CellModel(input_ports=("A", "EN", "TRG", "ARGS")),
    "$sr": CellModel(input_ports=("SET", "CLR"), output_ports=("Q",)),
    "$ff": CellModel(input_ports=("D",), output_ports=("Q",), state_q_port="Q", state_d_port="D"),
    "$dff": CellModel(input_ports=("CLK", "D"), output_ports=("Q",), state_q_port="Q", state_d_port="D"),
    "$dffe": CellModel(input_ports=("CLK", "EN", "D"), output_ports=("Q",), state_q_port="Q", state_d_port="D"),
    "$dffsr": CellModel(
        input_ports=("CLK", "SET", "CLR", "D"),
        output_ports=("Q",),
        state_q_port="Q",
        state_d_port="D",
    ),
    "$dffsre": CellModel(
        input_ports=("CLK", "SET", "CLR", "EN", "D"),
        output_ports=("Q",),
        state_q_port="Q",
        state_d_port="D",
    ),
    "$adff": CellModel(input_ports=("CLK", "ARST", "D"), output_ports=("Q",), state_q_port="Q", state_d_port="D"),
    "$aldff": CellModel(
        input_ports=("CLK", "ALOAD", "AD", "D"),
        output_ports=("Q",),
        state_q_port="Q",
        state_d_port="D",
    ),
    "$sdff": CellModel(input_ports=("CLK", "SRST", "D"), output_ports=("Q",), state_q_port="Q", state_d_port="D"),
    "$adffe": CellModel(
        input_ports=("CLK", "ARST", "EN", "D"),
        output_ports=("Q",),
        state_q_port="Q",
        state_d_port="D",
    ),
    "$aldffe": CellModel(
        input_ports=("CLK", "ALOAD", "AD", "EN", "D"),
        output_ports=("Q",),
        state_q_port="Q",
        state_d_port="D",
    ),
    "$sdffe": CellModel(
        input_ports=("CLK", "SRST", "EN", "D"),
        output_ports=("Q",),
        state_q_port="Q",
        state_d_port="D",
    ),
    "$sdffce": CellModel(
        input_ports=("CLK", "SRST", "EN", "D"),
        output_ports=("Q",),
        state_q_port="Q",
        state_d_port="D",
    ),
    "$dlatch": CellModel(input_ports=("EN", "D"), output_ports=("Q",), state_q_port="Q", state_d_port="D"),
    "$adlatch": CellModel(
        input_ports=("EN", "ARST", "D"),
        output_ports=("Q",),
        state_q_port="Q",
        state_d_port="D",
    ),
    "$dlatchsr": CellModel(
        input_ports=("EN", "SET", "CLR", "D"),
        output_ports=("Q",),
        state_q_port="Q",
        state_d_port="D",
    ),
    "$fsm": CellModel(input_ports=("CLK", "ARST", "CTRL_IN"), output_ports=("CTRL_OUT",)),
    "$memrd": CellModel(input_ports=("CLK", "EN", "ADDR"), output_ports=("DATA",)),
    "$memrd_v2": CellModel(input_ports=("CLK", "EN", "ARST", "SRST", "ADDR"), output_ports=("DATA",)),
    "$memwr": CellModel(input_ports=("CLK", "EN", "ADDR", "DATA")),
    "$memwr_v2": CellModel(input_ports=("CLK", "EN", "ADDR", "DATA")),
    "$meminit": CellModel(input_ports=("ADDR", "DATA")),
    "$meminit_v2": CellModel(input_ports=("ADDR", "DATA", "EN")),
    "$mem": CellModel(
        input_ports=("RD_CLK", "RD_EN", "RD_ADDR", "WR_CLK", "WR_EN", "WR_ADDR", "WR_DATA"),
        output_ports=("RD_DATA",),
    ),
    "$mem_v2": CellModel(
        input_ports=("RD_CLK", "RD_EN", "RD_ARST", "RD_SRST", "RD_ADDR", "WR_CLK", "WR_EN", "WR_ADDR", "WR_DATA"),
        output_ports=("RD_DATA",),
    ),
    "$set_tag": CellModel(input_ports=("A", "SET", "CLR"), output_ports=("Y",)),
    "$get_tag": CellModel(input_ports=("A",), output_ports=("Y",)),
    "$overwrite_tag": CellModel(input_ports=("A", "SET", "CLR")),
    "$original_tag": CellModel(input_ports=("A",), output_ports=("Y",)),
    "$future_ff": CellModel(input_ports=("A",), output_ports=("Y",)),
    "$scopeinfo": CellModel(),
    "$connect": CellModel(inout_ports=("A", "B")),
    "$input_port": CellModel(inout_ports=("Y",)),
}


def get_cell_model(cell_type: str) -> CellModel | None:
    return YOSYS_SIMLIB_CELL_MODELS.get(cell_type)


def cell_output_ports(cell_type: str) -> tuple[str, ...]:
    model = get_cell_model(cell_type)
    if model is None:
        return ()
    return model.output_ports


def cell_state_ports(cell_type: str) -> tuple[str, str] | None:
    model = get_cell_model(cell_type)
    if model is None or model.state_q_port is None or model.state_d_port is None:
        return None
    return model.state_q_port, model.state_d_port


def cell_expr_operator(cell_type: str) -> tuple[int, str] | None:
    model = get_cell_model(cell_type)
    if model is None or model.expr_arity is None or model.expr_token is None:
        return None
    return model.expr_arity, model.expr_token


WidthSpec = int | str | tuple[str, str, str] | tuple[str, str]


def _same_width(width_param: str, *ports: str) -> dict[str, WidthSpec]:
    return {port: width_param for port in ports}


def _scalar_ports(*ports: str) -> dict[str, WidthSpec]:
    return {port: 1 for port in ports}


def _unary_widths() -> dict[str, WidthSpec]:
    return {"A": "A_WIDTH", "Y": "Y_WIDTH"}


def _binary_widths() -> dict[str, WidthSpec]:
    return {"A": "A_WIDTH", "B": "B_WIDTH", "Y": "Y_WIDTH"}


def _binary_signed_ports() -> dict[str, str]:
    return {"A": "A_SIGNED", "B": "B_SIGNED"}


CELL_PORT_WIDTHS: dict[str, dict[str, WidthSpec]] = {}
CELL_PORT_SIGNED_PARAMS: dict[str, dict[str, str]] = {}

for cell_type in (
    "$not",
    "$pos",
    "$neg",
    "$reduce_and",
    "$reduce_or",
    "$reduce_xor",
    "$reduce_xnor",
    "$reduce_bool",
    "$logic_not",
):
    CELL_PORT_WIDTHS[cell_type] = _unary_widths()
    CELL_PORT_SIGNED_PARAMS[cell_type] = {"A": "A_SIGNED"}

for cell_type in (
    "$and",
    "$or",
    "$xor",
    "$xnor",
    "$shl",
    "$shr",
    "$sshl",
    "$sshr",
    "$shift",
    "$shiftx",
    "$lt",
    "$le",
    "$eq",
    "$ne",
    "$eqx",
    "$nex",
    "$ge",
    "$gt",
    "$add",
    "$sub",
    "$mul",
    "$div",
    "$mod",
    "$divfloor",
    "$modfloor",
    "$pow",
    "$logic_and",
    "$logic_or",
):
    CELL_PORT_WIDTHS[cell_type] = _binary_widths()
    CELL_PORT_SIGNED_PARAMS[cell_type] = _binary_signed_ports()

CELL_PORT_WIDTHS["$buf"] = _same_width("WIDTH", "A", "Y")
CELL_PORT_WIDTHS["$fa"] = _same_width("WIDTH", "A", "B", "C", "X", "Y")
CELL_PORT_WIDTHS["$lcu"] = {
    **_same_width("WIDTH", "P", "G", "CO"),
    **_scalar_ports("CI"),
}
CELL_PORT_WIDTHS["$alu"] = {
    "A": "A_WIDTH",
    "B": "B_WIDTH",
    "X": "Y_WIDTH",
    "Y": "Y_WIDTH",
    "CO": "Y_WIDTH",
    **_scalar_ports("CI", "BI"),
}
CELL_PORT_SIGNED_PARAMS["$alu"] = _binary_signed_ports()
CELL_PORT_WIDTHS["$macc"] = {"A": "A_WIDTH", "B": "B_WIDTH", "Y": "Y_WIDTH"}
CELL_PORT_WIDTHS["$macc_v2"] = {
    "A": ("sum_chunks16", "A_WIDTHS", "NPRODUCTS"),
    "B": ("sum_chunks16", "B_WIDTHS", "NPRODUCTS"),
    "C": ("sum_chunks16", "C_WIDTHS", "NADDENDS"),
    "Y": "Y_WIDTH",
}
CELL_PORT_WIDTHS["$slice"] = {"A": "A_WIDTH", "Y": "Y_WIDTH"}
CELL_PORT_WIDTHS["$concat"] = {"A": "A_WIDTH", "B": "B_WIDTH", "Y": ("add", "A_WIDTH", "B_WIDTH")}
CELL_PORT_WIDTHS["$mux"] = {
    **_same_width("WIDTH", "A", "B", "Y"),
    **_scalar_ports("S"),
}
CELL_PORT_WIDTHS["$bmux"] = {"A": ("shl", "WIDTH", "S_WIDTH"), "S": "S_WIDTH", "Y": "WIDTH"}
CELL_PORT_WIDTHS["$pmux"] = {"A": "WIDTH", "B": ("mul", "WIDTH", "S_WIDTH"), "S": "S_WIDTH", "Y": "WIDTH"}
CELL_PORT_WIDTHS["$demux"] = {"A": "WIDTH", "S": "S_WIDTH", "Y": ("shl", "WIDTH", "S_WIDTH")}
CELL_PORT_WIDTHS["$lut"] = {"A": "WIDTH", "Y": 1}
CELL_PORT_WIDTHS["$sop"] = {"A": "WIDTH", "Y": 1}
CELL_PORT_WIDTHS["$tribuf"] = {
    **_same_width("WIDTH", "A", "Y"),
    **_scalar_ports("EN"),
}
CELL_PORT_WIDTHS["$specify2"] = {"EN": 1, "SRC": "SRC_WIDTH", "DST": "DST_WIDTH"}
CELL_PORT_WIDTHS["$specify3"] = {"EN": 1, "SRC": "SRC_WIDTH", "DST": "DST_WIDTH", "DAT": "DST_WIDTH"}
CELL_PORT_WIDTHS["$specrule"] = {"EN_SRC": 1, "EN_DST": 1, "SRC": "SRC_WIDTH", "DST": "DST_WIDTH"}
CELL_PORT_WIDTHS["$bweqx"] = _same_width("WIDTH", "A", "B", "Y")
CELL_PORT_WIDTHS["$bwmux"] = _same_width("WIDTH", "A", "B", "S", "Y")

for cell_type in ("$assert", "$assume", "$live", "$fair", "$cover", "$equiv"):
    CELL_PORT_WIDTHS[cell_type] = _scalar_ports("A", "EN") if cell_type != "$equiv" else _scalar_ports("A", "B", "Y")

CELL_PORT_WIDTHS["$initstate"] = {"Y": 1}
for cell_type in ("$anyconst", "$anyseq", "$allconst", "$allseq"):
    CELL_PORT_WIDTHS[cell_type] = {"Y": "WIDTH"}
CELL_PORT_WIDTHS["$anyinit"] = _same_width("WIDTH", "D", "Q")
CELL_PORT_WIDTHS["$print"] = {"EN": 1, "TRG": "TRG_WIDTH", "ARGS": "ARGS_WIDTH"}
CELL_PORT_WIDTHS["$check"] = {"A": 1, "EN": 1, "TRG": "TRG_WIDTH", "ARGS": "ARGS_WIDTH"}
CELL_PORT_WIDTHS["$sr"] = _same_width("WIDTH", "SET", "CLR", "Q")

CELL_PORT_WIDTHS["$ff"] = _same_width("WIDTH", "D", "Q")
CELL_PORT_WIDTHS["$dff"] = {**_same_width("WIDTH", "D", "Q"), **_scalar_ports("CLK")}
CELL_PORT_WIDTHS["$dffe"] = {**_same_width("WIDTH", "D", "Q"), **_scalar_ports("CLK", "EN")}
CELL_PORT_WIDTHS["$dffsr"] = {**_same_width("WIDTH", "SET", "CLR", "D", "Q"), **_scalar_ports("CLK")}
CELL_PORT_WIDTHS["$dffsre"] = {
    **_same_width("WIDTH", "SET", "CLR", "D", "Q"),
    **_scalar_ports("CLK", "EN"),
}
CELL_PORT_WIDTHS["$adff"] = {**_same_width("WIDTH", "D", "Q"), **_scalar_ports("CLK", "ARST")}
CELL_PORT_WIDTHS["$aldff"] = {**_same_width("WIDTH", "AD", "D", "Q"), **_scalar_ports("CLK", "ALOAD")}
CELL_PORT_WIDTHS["$sdff"] = {**_same_width("WIDTH", "D", "Q"), **_scalar_ports("CLK", "SRST")}
CELL_PORT_WIDTHS["$adffe"] = {
    **_same_width("WIDTH", "D", "Q"),
    **_scalar_ports("CLK", "ARST", "EN"),
}
CELL_PORT_WIDTHS["$aldffe"] = {
    **_same_width("WIDTH", "AD", "D", "Q"),
    **_scalar_ports("CLK", "ALOAD", "EN"),
}
CELL_PORT_WIDTHS["$sdffe"] = {
    **_same_width("WIDTH", "D", "Q"),
    **_scalar_ports("CLK", "SRST", "EN"),
}
CELL_PORT_WIDTHS["$sdffce"] = {
    **_same_width("WIDTH", "D", "Q"),
    **_scalar_ports("CLK", "SRST", "EN"),
}
CELL_PORT_WIDTHS["$dlatch"] = {**_same_width("WIDTH", "D", "Q"), **_scalar_ports("EN")}
CELL_PORT_WIDTHS["$adlatch"] = {**_same_width("WIDTH", "D", "Q"), **_scalar_ports("EN", "ARST")}
CELL_PORT_WIDTHS["$dlatchsr"] = {
    **_same_width("WIDTH", "SET", "CLR", "D", "Q"),
    **_scalar_ports("EN"),
}
CELL_PORT_WIDTHS["$fsm"] = {"CLK": 1, "ARST": 1, "CTRL_IN": "CTRL_IN_WIDTH", "CTRL_OUT": "CTRL_OUT_WIDTH"}
CELL_PORT_WIDTHS["$memrd"] = {"CLK": 1, "EN": 1, "ADDR": "ABITS", "DATA": "WIDTH"}
CELL_PORT_WIDTHS["$memrd_v2"] = {"CLK": 1, "EN": 1, "ARST": 1, "SRST": 1, "ADDR": "ABITS", "DATA": "WIDTH"}
CELL_PORT_WIDTHS["$memwr"] = {"CLK": 1, "EN": "WIDTH", "ADDR": "ABITS", "DATA": "WIDTH"}
CELL_PORT_WIDTHS["$memwr_v2"] = {"CLK": 1, "EN": "WIDTH", "ADDR": "ABITS", "DATA": "WIDTH"}
CELL_PORT_WIDTHS["$meminit"] = {"ADDR": "ABITS", "DATA": ("mul", "WORDS", "WIDTH")}
CELL_PORT_WIDTHS["$meminit_v2"] = {"ADDR": "ABITS", "DATA": ("mul", "WORDS", "WIDTH"), "EN": "WIDTH"}
CELL_PORT_WIDTHS["$mem"] = {
    "RD_CLK": "RD_PORTS",
    "RD_EN": "RD_PORTS",
    "RD_ADDR": ("mul", "RD_PORTS", "ABITS"),
    "RD_DATA": ("mul", "RD_PORTS", "WIDTH"),
    "WR_CLK": "WR_PORTS",
    "WR_EN": ("mul", "WR_PORTS", "WIDTH"),
    "WR_ADDR": ("mul", "WR_PORTS", "ABITS"),
    "WR_DATA": ("mul", "WR_PORTS", "WIDTH"),
}
CELL_PORT_WIDTHS["$mem_v2"] = {
    "RD_CLK": "RD_PORTS",
    "RD_EN": "RD_PORTS",
    "RD_ARST": "RD_PORTS",
    "RD_SRST": "RD_PORTS",
    "RD_ADDR": ("mul", "RD_PORTS", "ABITS"),
    "RD_DATA": ("mul", "RD_PORTS", "WIDTH"),
    "WR_CLK": "WR_PORTS",
    "WR_EN": ("mul", "WR_PORTS", "WIDTH"),
    "WR_ADDR": ("mul", "WR_PORTS", "ABITS"),
    "WR_DATA": ("mul", "WR_PORTS", "WIDTH"),
}
CELL_PORT_WIDTHS["$set_tag"] = _same_width("WIDTH", "A", "SET", "CLR", "Y")
CELL_PORT_WIDTHS["$get_tag"] = _same_width("WIDTH", "A", "Y")
CELL_PORT_WIDTHS["$overwrite_tag"] = _same_width("WIDTH", "A", "SET", "CLR")
CELL_PORT_WIDTHS["$original_tag"] = _same_width("WIDTH", "A", "Y")
CELL_PORT_WIDTHS["$future_ff"] = _same_width("WIDTH", "A", "Y")
CELL_PORT_WIDTHS["$connect"] = _same_width("WIDTH", "A", "B")
CELL_PORT_WIDTHS["$input_port"] = {"Y": "WIDTH"}


def _parse_param_int(text: str) -> int | None:
    raw = text.strip()
    try:
        return int(raw, 0)
    except ValueError:
        pass
    if "'" not in raw:
        return None
    _, literal = raw.split("'", 1)
    if not literal:
        return None
    base = literal[0].lower()
    digits = literal[1:].replace("_", "")
    base_map = {"b": 2, "d": 10, "h": 16, "o": 8}
    if base not in base_map or not digits:
        return None
    try:
        return int(digits, base_map[base])
    except ValueError:
        return None


def _eval_width_spec(spec: WidthSpec | None, params: dict[str, str]) -> int | None:
    if spec is None:
        return None
    if isinstance(spec, int):
        return spec
    if isinstance(spec, str):
        value = params.get(spec)
        if value is None:
            return None
        return _parse_param_int(value)
    op = spec[0]
    if op == "add":
        lhs = _eval_width_spec(spec[1], params)
        rhs = _eval_width_spec(spec[2], params)
        if lhs is None or rhs is None:
            return None
        return lhs + rhs
    if op == "mul":
        lhs = _eval_width_spec(spec[1], params)
        rhs = _eval_width_spec(spec[2], params)
        if lhs is None or rhs is None:
            return None
        return lhs * rhs
    if op == "shl":
        lhs = _eval_width_spec(spec[1], params)
        rhs = _eval_width_spec(spec[2], params)
        if lhs is None or rhs is None:
            return None
        return lhs << rhs
    if op == "sum_chunks16":
        packed = params.get(spec[1])
        count = params.get(spec[2])
        if packed is None or count is None:
            return None
        packed_value = _parse_param_int(packed)
        count_value = _parse_param_int(count)
        if packed_value is None or count_value is None:
            return None
        return sum((packed_value >> (16 * idx)) & 0xFFFF for idx in range(count_value))
    return None


def cell_port_width(cell_type: str, params: dict[str, str], port_name: str) -> int | None:
    spec = CELL_PORT_WIDTHS.get(cell_type, {}).get(port_name)
    return _eval_width_spec(spec, params)


def cell_port_signed(cell_type: str, params: dict[str, str], port_name: str) -> bool:
    signed_param = CELL_PORT_SIGNED_PARAMS.get(cell_type, {}).get(port_name)
    if signed_param is None:
        return False
    signed_value = params.get(signed_param)
    if signed_value is None:
        return False
    parsed = _parse_param_int(signed_value)
    return parsed == 1 if parsed is not None else signed_value == "1"



