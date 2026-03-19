REG_CELL_HINTS = (
    "$ff",
    "$dff",
    "$adff",
    "$sdff",
    "$aldff",
    "$dffe",
    "$adffe",
    "$sdffe",
    "$dlatch",
    "$adlatch",
)

UNARY_OPS = {
    "$not": "~",
    "$logic_not": "!",
    "$pos": "+",
    "$neg": "-",
    "$reduce_and": "&",
    "$reduce_or": "|",
    "$reduce_xor": "^",
    "$reduce_xnor": "~^",
    "$reduce_bool": "bool",
}

BINARY_OPS = {
    "$and": "&",
    "$or": "|",
    "$xor": "^",
    "$xnor": "~^",
    "$add": "+",
    "$sub": "-",
    "$mul": "*",
    "$div": "/",
    "$mod": "%",
    "$pow": "**",
    "$eq": "==",
    "$eqx": "==?",
    "$ne": "!=",
    "$nex": "!=?",
    "$lt": "<",
    "$le": "<=",
    "$gt": ">",
    "$ge": ">=",
    "$logic_and": "&&",
    "$logic_or": "||",
    "$shl": "<<",
    "$shr": ">>",
    "$sshl": "<<<",
    "$sshr": ">>>",
}

COMMON_OUTPUT_PORTS = ("Y", "Q")
PROGRESS_INTERVAL_SEC = 2.0
SHARED_EXPR_COMPLEXITY_LIMIT = 5000
SHARED_EXPR_OVERRIDE_LIMIT = 128
PARSE_PROGRESS_LINES = 50000
