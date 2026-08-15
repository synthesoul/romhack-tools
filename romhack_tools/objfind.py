"""objfind — locate a Genesis ROM's object pointer table and resolve owners.

The S1/S2 object manager dispatches objects through a table addressed
pc-relative with an index register:

    movea.l Obj_Index-2(pc,d0.w),a1
    jsr     (a1)

This tool finds those dispatch sites, recovers the table (4-byte dc.l
pointers or 2-byte dc.w relative offsets), and can resolve which object
ID owns a given routine address.
"""
import re
import sys

from .genesis import load, disasm, op, find_bytes, base

PCIDX_RE = re.compile(r"\$([0-9a-f]+)\(pc,\s*d([0-7])\.w\)")


def dispatch_sites(data, insns):
    """Yield (idx, table_guess) for movea.l (pc,dN.w) sites.

    table_guess is derived from the raw signed d16 displacement rather than
    Capstone's rendered operand: pc + 2 + disp.  The classic S1 dispatch is
    `movea.l Obj_Index-4(pc,d0.w),a1`, so the true table start is often
    guess+4; candidate offsets are tried during validation.
    """
    for i, (addr, size, mn, ops) in enumerate(insns):
        m = PCIDX_RE.search(op(ops))
        if mn == "movea.l" and m:
            disp = int.from_bytes(data[addr + 2:addr + 4], "big", signed=True)
            yield i, addr + 2 + disp


def table_candidates(data, insns):
    """Score object-table guesses at each dispatch site."""
    cands = []
    for i, target in dispatch_sites(data, insns):
        for target in (target, target + 2, target + 4):
            # try 4-byte BE pointers (dc.l), classic S1/S2 style
            if target < len(data) - 0x200:
                n = 0
                while n < 0x100 and n * 4 < len(data) - target:
                    v = int.from_bytes(data[target + n * 4:target + n * 4 + 4], "big")
                    if not (0x100 <= v < len(data)):
                        break
                    n += 1
                if n >= 16:
                    cands.append((target, 4, n))
            # try 2-byte relative offsets (dc.w offsetTable style)
            if target < len(data) - 0x200:
                n = 0
                while n < 0x100 and n * 2 < len(data) - target:
                    off = int.from_bytes(data[target + n * 2:target + n * 2 + 2], "big")
                    v = target + off
                    if not (0x100 <= v < len(data)):
                        break
                    n += 1
                if n >= 16:
                    cands.append((target, 2, n))
    # dedupe by (target,size) keeping max count
    best = {}
    for t, s, n in cands:
        key = (t, s)
        if key not in best or n > best[key]:
            best[key] = n
    # score by object-dispatch prologue frequency at the entries
    scored = []
    for (t, s), n in best.items():
        scored.append((t, s, n, _prologue_score(data, insns, t, s, n)))
    return sorted(scored, key=lambda kv: (-kv[3], -kv[2]))


def _prologue_score(data, insns, table, size, count):
    """Fraction of entries whose code begins like an object routine:
    moveq #0,d0 / move.b X(a0),d0 / move.w idx(pc,d0.w),d1 / jmp."""
    by_addr = {a: i for i, (a, _, _, _) in enumerate(insns)}
    ok = 0
    for i in range(min(count, 0x80)):
        start = read_entry(data, table, size, i)
        idx = by_addr.get(start)
        if idx is None:
            continue
        seq = [base(insns[idx + k][2]) for k in range(min(8, len(insns) - idx))]
        want = ["moveq", "move", "move", "jmp"]
        pos = 0
        for m in seq:
            if m == want[pos]:
                pos += 1
                if pos == len(want):
                    break
        if pos == len(want):
            ok += 1
    return ok / max(1, min(count, 0x80))


def read_entry(data, table, size, i):
    if size == 4:
        return int.from_bytes(data[table + i * 4:table + i * 4 + 4], "big")
    off = int.from_bytes(data[table + i * 2:table + i * 2 + 2], "big")
    return table + off


def owners(data, table, size, count, target):
    """Object IDs whose code region contains target (routine dispatch start)."""
    found = []
    for i in range(count):
        start = read_entry(data, table, size, i)
        if start <= target < start + 0x400:
            found.append((i + 1, start))
    # prefer the closest routine start at or before the target
    found.sort(key=lambda x: (target - x[1], x[0]))
    return found


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    path = argv[0]
    target = None
    for a in argv[1:]:
        if a.startswith("--target"):
            target = int(a.split("=")[1], 16)
    data = load(path)
    insns = disasm(data)
    print(f"== {path} ({len(data)} bytes) ==")
    cands = table_candidates(data, insns)
    if not cands:
        print("  no object table found")
        return
    for table, size, n, score in cands[:3]:
        print(f"  table @0x{table:06X} ({size}-byte entries, {n} valid, prologue {score:.0%})")
        if target is not None:
            for oid, start in owners(data, table, size, n, target):
                print(f"    target 0x{target:06X} -> object {oid:02X} (routine @0x{start:06X})")
        else:
            ids = " ".join(f"{i+1:02X}" for i in range(n))
            print(f"    ids: {ids}")
    # dump full map for the best candidate
    if cands:
        (table, size, n, _) = cands[0]
        print("  object map (best candidate):")
        for i in range(min(n, 0x7F)):
            start = read_entry(data, table, size, i)
            print(f"    {i+1:02X} -> 0x{start:06X}")


if __name__ == "__main__":
    main()
