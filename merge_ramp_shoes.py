"""Append separately cooked Night Wagon landing shoes without replacing original geometry."""
import struct
import sys
from pathlib import Path

PART = struct.Struct("<32sIfII")
VERTEX = struct.Struct("<8f8B4f")


def read_parts(data):
    tag, bones, count = struct.unpack_from("<4sII", data)
    if tag != b"RWS1" or bones != 3 or not 0 < count <= 8:
        raise ValueError("Wrong Night Wagon format")
    at = 12 + 36 * bones
    header = data[:at]
    parts = {}
    for _ in range(count):
        name, flags, spec, nv, nt = PART.unpack_from(data, at)
        at += PART.size
        end_v = at + VERTEX.size * nv
        end_i = end_v + 12 * nt
        if name in parts or end_i > len(data):
            raise ValueError("Invalid mesh part")
        parts[name] = [flags, spec, nv, nt, data[at:end_v], data[end_v:end_i]]
        at = end_i
    if at != len(data):
        raise ValueError("Trailing mesh data")
    return header, parts


def merge(base, shoes):
    header, original = read_parts(base)
    _, insert = read_parts(shoes)
    key = b"wagon_06".ljust(32, b"\0")
    if len(original) != 8 or set(insert) != {key} or key not in original:
        raise ValueError("Expected the original eight materials and one shoe material")
    flags, spec, nv, nt, verts, indices = original[key]
    _, _, snv, snt, new_v, new_i = insert[key]
    if (snv, snt) != (744, 372) or max(nv + snv, nt + snt) >= 65536:
        raise ValueError("Unexpected ramp shoe dimensions")
    for vertex in VERTEX.iter_unpack(new_v):
        x, y, z = vertex[:3]
        if not (.69 <= abs(x) <= 1.16 and -4.86 <= y <= -4.16 and -.15 <= z <= .13
                and vertex[12] == 0):
            raise ValueError("Only fixed geometry at the ramp toes can be appended")
    refs = [idx for (idx,) in struct.iter_unpack("<I", new_i)]
    if max(refs) >= snv:
        raise ValueError("Shoe triangle index is out of range")
    appended = struct.pack("<%dI" % len(refs), *(idx + nv for idx in refs))
    original[key] = [flags, spec, nv + snv, nt + snt, verts + new_v, indices + appended]
    return header + b"".join(PART.pack(k, f, s, n, t) + v + i
                              for k, (f, s, n, t, v, i) in original.items())


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("Usage: python merge_ramp_shoes.py ORIGINAL.mesh SHOES.mesh NEW.mesh")
    src, insert, out = map(Path, sys.argv[1:])
    combined = merge(src.read_bytes(), insert.read_bytes())
    with out.open("xb") as stream:
        stream.write(combined)
