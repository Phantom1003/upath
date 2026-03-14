#!/usr/bin/env python3
"""compare_regs.py – Diff a JasperGold dump_regs.rpt against a Yosys
dump_regs pass report.

Usage:
    python3 scripts/compare_regs.py [options]

Options:
    --jg    <file>    JasperGold report  (default: build/dump_regs.rpt)
    --yosys <file>    Yosys report       (default: build/yosys_regs.rpt)
    -o      <file>    Write comparison summary to <file> (default: stdout)
    --strip-top       Remove the leading top-module component from names
                      before comparing (useful when the two tools use
                      different top names).
    --no-width        Ignore bit-width differences (compare names only).

Exit code:
    0  – reports are identical (after any normalisation requested)
    1  – differences found
    2  – one or both input files cannot be opened
"""

import argparse
import re
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------
_RE_TRAILING_RANGE = re.compile(r'^(?P<name>.+)\[(?P<hi>\d+):(?P<lo>\d+)\]$')

def parse_report(path: Path) -> dict[str, int]:
    """Return {register_name: width} parsed from a dump_regs report.

    Lines that don't match the register pattern (header, separator, empty)
    are silently skipped.
    """
    regs: dict[str, int] = {}
    try:
        text = path.read_text(errors='replace')
    except OSError as exc:
        print(f"ERROR: cannot open '{path}': {exc}", file=sys.stderr)
        sys.exit(2)

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        # Skip header / separator lines
        if line.startswith(('Top', 'Total', '=')):
            continue
        # Support names that may contain array indices in the middle, e.g.
        #   foo.bar[0].field
        # and optional trailing bit range, e.g.
        #   foo.bar[0].field[7:0]
        m = _RE_TRAILING_RANGE.match(line)
        if m:
            name = m.group('name')
            width = int(m.group('hi')) - int(m.group('lo')) + 1
        else:
            name = line
            width = 1
        regs[name] = width
    return regs


def strip_top(regs: dict[str, int]) -> dict[str, int]:
    """Remove the first component of every hierarchical name."""
    out: dict[str, int] = {}
    for name, width in regs.items():
        parts = name.split('.', 1)
        out[parts[1] if len(parts) == 2 else name] = width
    return out


_RE_SINGLE_INDEX = re.compile(r'^(?P<base>.+)\[(?P<idx>\d+)\]$')


def _deindex_last_component(name: str) -> str | None:
    """If the last hierarchy token is '<id>[<number>]', drop the index.

    Example:
      a.b.content_q[0] -> a.b.content_q
      a.b.genblk1[0]   -> a.b.genblk1
    """
    if '.' in name:
        head, tail = name.rsplit('.', 1)
    else:
        head, tail = '', name

    m = _RE_SINGLE_INDEX.match(tail)
    if not m:
        return None

    stripped_tail = m.group('base')
    return f"{head}.{stripped_tail}" if head else stripped_tail


def merge_jg_fields(jg: dict[str, int], yosys: dict[str, int]) -> dict[str, int]:
    """Collapse JasperGold field-level names onto Yosys parent names.

    Example:
        csr_regfile_i.dcsr_q.cause[2:0]
        csr_regfile_i.dcsr_q.step
    can be merged to:
        csr_regfile_i.dcsr_q[31:0]

    Strategy:
        - Keep exact JG names as-is when they already exist in Yosys.
        - Otherwise, search ancestors by stripping the last path component
          until an ancestor exists in Yosys, then accumulate widths there.
        - During ancestor search, also try removing a trailing single index
          from the current component (e.g. content_q[0] -> content_q) to
          support array-of-struct expansions from JasperGold.
        - If the ancestor already exists explicitly in JG, keep only the
          explicit parent and drop child field lines.
        - Names that cannot be mapped are kept unchanged.
    """
    original_names = set(jg.keys())
    out: dict[str, int] = {}
    aggregated: dict[str, int] = {}
    yosys_names = set(yosys.keys())

    for name, width in jg.items():
        if name in yosys_names:
            out[name] = width
            continue

        # Fast-path for array element leaves, e.g.
        #   ...shared_tag_valid_q[10]   (parsed from ...[10][1:0])
        # where Yosys exposes:
        #   ...shared_tag_valid_q
        deindexed_name = _deindex_last_component(name)
        if deindexed_name and deindexed_name in yosys_names:
            mapped_parent = deindexed_name
            if mapped_parent not in original_names:
                aggregated[mapped_parent] = aggregated.get(mapped_parent, 0) + width
            continue

        parts = name.split('.')
        mapped_parent = None
        for i in range(len(parts) - 1, 0, -1):
            candidate = '.'.join(parts[:i])
            if candidate in yosys_names:
                mapped_parent = candidate
                break

            deindexed = _deindex_last_component(candidate)
            if deindexed and deindexed in yosys_names:
                mapped_parent = deindexed
                break

        if mapped_parent is None:
            out[name] = width
            continue

        if mapped_parent in original_names:
            continue

        aggregated[mapped_parent] = aggregated.get(mapped_parent, 0) + width

    for name, width in aggregated.items():
        out[name] = width

    return out


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------
def compare(jg: dict[str, int],
            yosys: dict[str, int],
            ignore_width: bool
            ) -> tuple[list, list, list, list]:
    """
    Returns (matching, jg_only, yosys_only, width_mismatch).
    """
    jg_keys    = set(jg)
    yosys_keys = set(yosys)
    common     = jg_keys & yosys_keys

    matching:        list[tuple[str, int, int]] = []
    width_mismatch:  list[tuple[str, int, int]] = []

    for name in sorted(common):
        jw, yw = jg[name], yosys[name]
        if ignore_width or jw == yw:
            matching.append((name, jw, yw))
        else:
            width_mismatch.append((name, jw, yw))

    jg_only    = sorted(jg_keys    - yosys_keys)
    yosys_only = sorted(yosys_keys - jg_keys)

    return matching, jg_only, yosys_only, width_mismatch


# ---------------------------------------------------------------------------
# Report printer
# ---------------------------------------------------------------------------
def print_report(out,
                 jg_file: str, yosys_file: str,
                 jg: dict[str, int], yosys: dict[str, int],
                 matching, jg_only, yosys_only, width_mismatch,
                 ignore_width: bool) -> int:

    total_jg    = len(jg)
    total_yosys = len(yosys)
    n_match     = len(matching)
    n_jg_only   = len(jg_only)
    n_yo_only   = len(yosys_only)
    n_wmm       = len(width_mismatch)

    bar = '=' * 72

    print(bar, file=out)
    print("Register comparison report", file=out)
    print(bar, file=out)
    print(f"  JasperGold : {jg_file}  ({total_jg} registers)", file=out)
    print(f"  Yosys      : {yosys_file}  ({total_yosys} registers)", file=out)
    print(bar, file=out)
    print(f"  Matching              : {n_match}", file=out)
    if not ignore_width:
        print(f"  Width mismatches      : {n_wmm}", file=out)
    print(f"  In JasperGold only    : {n_jg_only}  (missing from Yosys)", file=out)
    print(f"  In Yosys only         : {n_yo_only}  (extra in Yosys)", file=out)
    print(bar, file=out)

    # ── Width mismatches ────────────────────────────────────────────────────
    if not ignore_width and width_mismatch:
        print("\n[WIDTH MISMATCH]", file=out)
        print(f"  {'Register':<60}  JG-width  Yosys-width", file=out)
        print(f"  {'-'*60}  --------  -----------", file=out)
        for name, jw, yw in width_mismatch:
            print(f"  {name:<60}  {jw:>8}  {yw:>11}", file=out)

    # ── In JasperGold only ──────────────────────────────────────────────────
    if jg_only:
        print(f"\n[IN JASPERGOLD ONLY – missing from Yosys] ({n_jg_only})", file=out)
        for name in jg_only:
            w = jg[name]
            suffix = f"[{w-1}:0]" if w > 1 else ""
            print(f"  {name}{suffix}", file=out)

    # ── In Yosys only ───────────────────────────────────────────────────────
    if yosys_only:
        print(f"\n[IN YOSYS ONLY – extra vs JasperGold] ({n_yo_only})", file=out)
        for name in yosys_only:
            w = yosys[name]
            suffix = f"[{w-1}:0]" if w > 1 else ""
            print(f"  {name}{suffix}", file=out)

    if not jg_only and not yosys_only and not width_mismatch:
        print("\nReports are IDENTICAL.", file=out)
    else:
        print("\nReports DIFFER – see sections above.", file=out)

    print(bar, file=out)

    # Return exit code
    return 0 if (not jg_only and not yosys_only and not width_mismatch) else 1


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Diff a JasperGold dump_regs report against a Yosys dump_regs report."
    )
    ap.add_argument('--jg',          default='build/dump_regs.rpt',
                    metavar='FILE',  help='JasperGold report (default: build/dump_regs.rpt)')
    ap.add_argument('--yosys',       default='build/yosys_regs.rpt',
                    metavar='FILE',  help='Yosys report (default: build/yosys_regs.rpt)')
    ap.add_argument('-o',            default=None,
                    metavar='FILE',  help='Write summary to FILE (default: stdout)')
    ap.add_argument('--strip-top',       action='store_true',
                    help='Remove leading top-module component from BOTH reports before comparing')
    ap.add_argument('--strip-yosys-top', action='store_true',
                    help='Remove leading top-module component from the Yosys report only')
    ap.add_argument('--strip-jg-top',    action='store_true',
                    help='Remove leading top-module component from the JasperGold report only')
    ap.add_argument('--no-width',    action='store_true',
                    help='Ignore bit-width differences')
    ap.add_argument('--merge-jg-fields', action='store_true',
                    help='Merge JasperGold field-level names to Yosys parent-level names when possible')
    args = ap.parse_args()

    jg_path    = Path(args.jg)
    yosys_path = Path(args.yosys)

    jg_regs    = parse_report(jg_path)
    yosys_regs = parse_report(yosys_path)

    if args.strip_top or args.strip_jg_top:
        jg_regs    = strip_top(jg_regs)
    if args.strip_top or args.strip_yosys_top:
        yosys_regs = strip_top(yosys_regs)

    if args.merge_jg_fields:
        jg_regs = merge_jg_fields(jg_regs, yosys_regs)

    matching, jg_only, yosys_only, width_mismatch = compare(
        jg_regs, yosys_regs, args.no_width
    )

    if args.o:
        with open(args.o, 'w') as fout:
            rc = print_report(fout,
                              str(jg_path), str(yosys_path),
                              jg_regs, yosys_regs,
                              matching, jg_only, yosys_only, width_mismatch,
                              args.no_width)
        print(f"Comparison report written to '{args.o}'.")
    else:
        rc = print_report(sys.stdout,
                          str(jg_path), str(yosys_path),
                          jg_regs, yosys_regs,
                          matching, jg_only, yosys_only, width_mismatch,
                          args.no_width)

    sys.exit(rc)


if __name__ == '__main__':
    main()
