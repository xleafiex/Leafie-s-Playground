"""Read only the two jetpack resources and idle clip from a classic PC installation."""
import hashlib
import json
import math
from struct import pack, unpack, unpack_from


def check(ok, message):
    if not ok:
        raise ValueError(message)


def chunk(kind, data):
    return kind + pack("<I", len(data)) + data + bytes(-len(data) % 4)


def clips(data, wanted):
    check(data[:4] == b"ANP3", "Expected classic San Andreas ANP3 ped.ifp")
    length, = unpack_from("<I", data, 4)
    check(28 <= length <= len(data) - 8, "Truncated animation bank")
    count, = unpack_from("<I", data, 32)
    cursor = 36
    found, seen = [], set()
    supported = {0, 1, 2, 3, 4, 5, 21, 22, 23, 24, 25, 31, 32, 33, 34, 35, 41, 42, 43, 51, 52, 53}
    for _ in range(count):
        title, tracks, size, _flags = unpack_from("<24sIII", data, cursor)
        cursor += 36
        title = title.partition(b"\0")[0]
        selected = wanted is None or title.lower() in wanted
        if selected:
            check(title.lower() not in seen, "Duplicate animation")
            seen.add(title.lower())
        start = cursor
        parts = []
        for _ in range(tracks):
            name, kind, frames, idx = unpack_from("<24sIII", data, cursor)
            cursor += 36
            check(kind in (3, 4), "Unsupported SA key type")
            offset = cursor
            cursor += frames * (10 if kind == 3 else 16)
            check(cursor <= length + 8, "Truncated animation track")
            if not selected or idx not in supported:
                continue
            keys = bytearray()
            previous = -1
            for _ in range(frames):
                x, y, z, w, t = unpack_from("<5h", data, offset)
                offset += 10
                norm = math.sqrt(x*x + y*y + z*z + w*w)
                check(.8 * 4096 < norm < 1.2 * 4096 and t >= previous, "Invalid idle key")
                previous = t
                keys.extend(pack("<4f", -x/norm, -y/norm, -z/norm, w/norm))
                if kind == 4:
                    delta = unpack_from("<3h", data, offset)
                    keys.extend(pack("<3f", *(v / 1024 for v in delta)))
                    offset += 6
                keys.extend(pack("<f", t / 60))
            header = pack("<28s4I", name.partition(b"\0")[0], frames, 0, 0, idx)
            body = chunk(b"ANIM", header)
            if keys:
                body += chunk(b"KRT0" if kind == 4 else b"KR00", keys)
            parts.append(chunk(b"CPAN", body))
        check(cursor - start - tracks * 36 == size, "Invalid SA animation size")
        if selected:
            check(len(parts) >= 20, "Incomplete movement skeleton")
            tracks_chunk = chunk(b"INFO", pack("<I", len(parts))) + b"".join(parts)
            found.append(chunk(b"NAME", title + b"\0") + chunk(b"DGAN", tracks_chunk))
    check(cursor == length + 8 and (wanted is None or seen == wanted), "Missing or invalid clip")
    return found


def idle_clip(data):
    found = clips(data, {b"jetpack_idle"})
    meta = chunk(b"INFO", pack("<I", 1) + b"leaf_jetpack\0")
    return chunk(b"ANPK", meta + found[0])


def assets(root):
    image, bank = root / "models/gta3.img", root / "anim/ped.ifp"
    check((root / "data/gta.dat").is_file(), "Select the classic San Andreas PC game folder")
    expected = {"jetpack.dff": 16, "jetpack.txd": 22}
    output = {}
    size = image.stat().st_size
    with image.open("rb") as archive:
        magic, count = unpack("<4sI", archive.read(8))
        check(magic == b"VER2" and 1 <= count <= 200000, "Expected a classic SA VER2 image")
        table_end = 8 + 32 * count
        for _ in range(count):
            sector, sectors, _, raw = unpack("<IHH24s", archive.read(32))
            item = raw.partition(b"\0")[0].decode("ascii").lower()
            if item not in expected:
                continue
            offset, length = sector * 2048, sectors * 2048
            check(item not in output and table_end <= offset and offset + length <= size
                  and 0 < length <= 16 * 1024**2, "Invalid jetpack resource range")
            resume = archive.tell()
            archive.seek(offset)
            block = archive.read(length)
            tag, payload, _ = unpack_from("<III", block)
            check(tag == expected[item] and 0 < payload <= length - 12 and len(block) == length,
                  "Unexpected jetpack model or texture format")
            output[item] = block
            archive.seek(resume)
    check(output.keys() == expected.keys(), "Jetpack resources missing from SA")
    check(bank.stat().st_size <= 64 * 1024**2, "Oversized animation bank")
    output["jetpack-vc.ifp"] = idle_clip(bank.read_bytes())
    info = {name: hashlib.sha256(data).hexdigest() for name, data in output.items()}
    output["SA-JETPACK-SOURCE.json"] = json.dumps(
        {"sources": ["models/gta3.img", "anim/ped.ifp"], "hashes": info}, sort_keys=True
    ).encode()
    return {"assets/" + name: data for name, data in output.items()}

