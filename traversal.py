"""Convert movement animations and derive level water surfaces from local games."""
from math import isfinite
from struct import pack, unpack_from, iter_unpack
from jetpack import check, chunk, clips

# Resource selectors only: no geometry, coordinates or keyframes are distributed.
POOLS = frozenset("""
ap_hotelpool cokpoolwater man_pool_water nbeachwater1 newpools
nbt_apartpool01 nbt_apartpool02 nbt_apartpool03 od_bighotpool poolwaterwshs
spad_water spad_watr1 spad_watr2 stpoolw1 stpoolwater stpoolwater02
stpoolwater5 wshhotelwater1
""".split())
MATERIALS = {b"waterclear256", b"starwater", b"spad_water", b"spad_water2"}
CLIMBS = frozenset(b"""
climb_idle climb_jump climb_jump2fall climb_jump_b climb_pull climb_stand climb_stand_finish
""".split())


def swim_bank(path):
    length = path.stat().st_size
    with path.open("rb") as src:
        header = src.read(8)
        magic, total = unpack_from("<4sI", header)
        check(magic == b"VER2" and 0 < total <= 50000, "Invalid movement archive")
        end = 8 + 32 * total
        matches = [(sector * 2048, sectors * 2048)
                   for sector, sectors, _, name in iter_unpack("<IHH24s", src.read(32 * total))
                   if name.partition(b"\0")[0].lower() == b"swim.ifp"]
        check(len(matches) == 1, "Missing or duplicate SA swim bank")
        pos, size = matches[0]
        check(end <= pos and 0 < size <= 16 * 1024**2 and pos + size <= length,
              "Truncated or overlapping swim data")
        src.seek(pos)
        data = src.read(size)
        check(len(data) == size, "Short read of SA swim bank")
        return data


def motion(sa):
    ped = sa / "anim/ped.ifp"
    check((sa / "data/gta.dat").is_file() and ped.stat().st_size <= 64 * 1024**2,
          "Expected classic PC San Andreas")
    swim = clips(swim_bank(sa / "anim/anim.img"), None)
    climbs = clips(ped.read_bytes(), CLIMBS)
    check(len(swim) == len(climbs) == 7, "Expected seven swim and seven climb clips")
    header = chunk(b"INFO", pack("<I", 14) + b"leaf_traversal\0")
    return chunk(b"ANPK", header + b"".join(swim + climbs))


def blocks(data):
    cursor = 0
    while cursor < len(data):
        check(len(data) - cursor >= 12, "Incomplete geometry header")
        tag, size, version = unpack_from("<III", data, cursor)
        cursor += 12
        check(size <= len(data) - cursor, "Truncated geometry")
        yield tag, data[cursor:cursor + size], version
        cursor += size


def child(data, tag):
    parts = [body for kind, body, _ in blocks(data) if kind == tag]
    check(len(parts) == 1, f"Expected exactly one geometry section {tag}")
    return parts[0]


def water_materials(mesh):
    library = child(mesh, 8)
    materials = [payload for tag, payload, _ in blocks(library) if tag == 7]
    ids = set()
    for i, material in enumerate(materials):
        for kind, texture, _ in blocks(material):
            if kind != 6:
                continue
            first = next((bytes(s).partition(b"\0")[0] for tag, s, _ in blocks(texture)
                          if tag == 2), b"")
            if first.lower() in MATERIALS:
                ids.add(i)
    return ids


def horizontal(points):
    a, b, c = points
    dx, dy, dz = (b[i] - a[i] for i in range(3))
    ex, ey, ez = (c[i] - a[i] for i in range(3))
    x, y, z = dy * ez - dz * ey, dz * ex - dx * ez, dx * ey - dy * ex
    return abs(z) >= .0001 and z*z >= .94**2 * (x*x + y*y + z*z)


def triangles(mesh, version, name):
    water = water_materials(mesh)
    if not water:
        return
    data = child(mesh, 1)
    flags, faces, vertices, targets = unpack_from("<4I", data)
    check(not flags & 0x01000000 and targets and 0 < vertices <= 65536, "Invalid pool geometry")
    layers = (flags >> 16) & 255 or (2 if flags & 128 else 1 if flags & 4 else 0)
    face_start = 16 + (12 if version < 0x34000 else 0)
    face_start += vertices * (8 * layers + (4 if flags & 8 else 0))
    vertex_start = face_start + faces * 8 + 24
    check(vertex_start + vertices * 12 <= len(data) and
          unpack_from("<I", data, vertex_start - 8)[0], "Pool vertex data missing")
    for ib, ia, mat, ic in iter_unpack("<4H", data[face_start:vertex_start - 24]):
        if mat not in water:
            continue
        check(max(ia, ib, ic) < vertices, "Invalid water triangle")
        points = [unpack_from("<3f", data, vertex_start + 12 * i) for i in (ia, ib, ic)]
        check(all(isfinite(x) and abs(x) < 8192 for xyz in points for x in xyz),
              "Invalid pool coordinate")
        if name == "man_pool_water" and any(v[2] > .06 for v in points):
            continue  # decorative fountain spray, not a swimmable surface
        if horizontal(points):
            yield " ".join(format(x, ".9g") for xyz in points for x in xyz)


def pools(vc):
    index = vc / "models/gta3.dir"
    check(0 < index.stat().st_size <= 32 * 200000, "Bad classic VC index")
    locations = {}
    for sector, sectors, key in iter_unpack("<II24s", index.read_bytes()):
        file = key.partition(b"\0")[0].lower().decode("ascii")
        if file.endswith(".dff") and file[:-4] in POOLS:
            check(file[:-4] not in locations, "Duplicate pool model")
            locations[file[:-4]] = sector * 2048, sectors * 2048
    check(locations.keys() == POOLS, "Some VC pool models are missing")
    output = ["LEAF_POOL_WATER 1"]
    path = vc / "models/gta3.img"
    total = path.stat().st_size
    with path.open("rb") as src:
        for name in sorted(POOLS):
            offset, size = locations[name]
            check(0 < size <= 16 * 1024**2 and offset + size <= total, "Bad pool location")
            src.seek(offset)
            data = memoryview(src.read(size))
            check(len(data) == size, "Short read of VC pool model")
            kind, length = unpack_from("<II", data)
            check(kind == 16 and length <= len(data) - 12, "Invalid VC clump")
            meshes = child(data[12:12 + length], 26)
            rows = [row for tag, mesh, version in blocks(meshes) if tag == 15
                    for row in triangles(mesh, version, name)]
            check(rows, f"No horizontal water geometry in {name}")
            output.append(f"MODEL {name} {len(rows)}")
            output.extend(rows)
    return ("\r\n".join(output) + "\r\n").encode("ascii")


def assets(vc, sa):
    return {"assets/traversal-vc.ifp": motion(sa), "assets/pool-water.dat": pools(vc)}
