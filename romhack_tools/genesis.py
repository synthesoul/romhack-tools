"""Shared Genesis ROM helpers: loading, headers, disassembly."""
from capstone import Cs, CS_ARCH_M68K, CS_MODE_BIG_ENDIAN, CS_MODE_M68K_000

HEADER_OFFSET = 0x100


def load(path):
    with open(path, "rb") as f:
        return f.read()


def header(data):
    off = HEADER_OFFSET
    if data[off:off + 4] != b"SEGA":
        return None
    return {
        "name": data[off + 0x20:off + 0x30].decode("latin1").rstrip(),
        "serial": data[off + 0x80:off + 0x8A].decode("latin1").rstrip(),
        "checksum": int.from_bytes(data[off + 0x8E:off + 0x90], "big"),
        "rom_start": int.from_bytes(data[off + 0x90:off + 0x94], "big"),
        "rom_end": int.from_bytes(data[off + 0x94:off + 0x98], "big"),
    }


def disasm(data):
    """Decode the whole ROM as 68000 with skipdata (data bytes tolerated)."""
    md = Cs(CS_ARCH_M68K, CS_MODE_M68K_000 | CS_MODE_BIG_ENDIAN)
    md.detail = False
    md.skipdata = True
    BASE = 0x40000000
    return [(ins.address - BASE, ins.size, ins.mnemonic, ins.op_str)
            for ins in md.disasm(data, BASE)]


def op(s):
    return s.lower().replace(" ", "")


def base(mn):
    return mn.split(".")[0]


def find_bytes(data, pat):
    """Yield all offsets where byte sequence pat occurs."""
    i = data.find(pat)
    while i != -1:
        yield i
        i = data.find(pat, i + 1)
