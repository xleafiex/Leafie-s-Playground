"""Assemble a separate Windows Playground profile from trusted local inputs."""
import argparse
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import sys
import tempfile
import zipfile

import jetpack
import traversal

HOST = "e19f406-leaf-dx11-3"
RUNTIME = ("libgcc_s_seh-1.dll", "libmpg123-0.dll", "libopenal-1.dll",
           "libstdc++-6.dll", "libwinpthread-1.dll")
MODULES = {"player": "Leaf TV video player", "jetpack": "San Andreas jetpack",
           "traversal": "Swimming and climbing"}
GAME_TYPES = set(("wav mp3 adf raw sdt col ide ipl dat txd gxt dff zon dir img "
                  "sc cfg bmp scm ifp").split())
LAUNCH = b"""@echo off
setlocal DisableDelayedExpansion
set "LEAF_GTA_DIRECTORY=%~dp0game-data"
set "LEAF_PLAYGROUND_HOME=%~dp0profile"
set "LEAF_LOCATION_LIBERTY_CITY="
set "LEAF_VICE_AIRPORT="
start "" /D "%~dp0engine" "%~dp0engine\\Leafie.exe"
endlocal
""".replace(b"\n", b"\r\n")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(part)
    return result.digest()


def no_link(path):
    info = path.lstat()
    require(not path.is_symlink() and not getattr(info, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT, f"Links and reparse points not accepted: {path}")


def reserved(part):
    return os.path.isreserved(part) if hasattr(os.path, 'isreserved') else Path(part).is_reserved()


def local(value, new=False):
    require(bool(value), "Missing path")
    path = Path(value.strip().strip('"')).absolute()
    require(not str(path).startswith("\\\\") and path.name not in (".", "..", ""),
            "Use a local folder, not a volume root, device or network share")
    for part in path.parts[1:]:
        require(":" not in part and not part.endswith((" ", ".")) and not reserved(part),
                "Unsafe Windows path component")
    for entry in [*reversed(path.parents), path]:
        if new and entry == path and not os.path.lexists(entry):
            continue
        no_link(entry)
    return path.resolve(strict=not new)


def files(folder):
    for entry in folder.iterdir():
        no_link(entry)
        if entry.is_dir():
            yield from files(entry)
        elif entry.is_file():
            yield entry
        else:
            raise ValueError(f"Unexpected entry: {entry}")


def verify_pe(data, dll=True):
    require(data[:2] == b"MZ", "Expected Windows PE binary")
    offset, = struct.unpack_from("<I", data, 60)
    sig, machine = struct.unpack_from("<4sH", data, offset)
    flags, fmt = struct.unpack_from("<HH", data, offset + 22)
    require(offset >= 64 and sig == b"PE\0\0" and machine == 0x8664 and
            fmt == 0x20B and bool(flags & 0x2000) == dll, "Expected matching Windows x64 binary")
    if dll:
        require(b"LeafGetMod\0" in data, "Missing LeafGetMod marker")
    else:
        require(HOST.encode() in data, "This is not the supported Playground D3D11 host")


def member_ok(name):
    require(re.fullmatch(r"[a-zA-Z0-9/._ +()\[\]@-]{1,240}", name), "Unsafe Leaf path")
    for bit in name.split("/"):
        require(0 < len(bit) <= 100 and not bit.endswith((".", " ")) and not reserved(bit),
                "Unsafe Leaf path component")


def read_leaf(source):
    """Read a trusted pack without unpacking it onto the filesystem."""
    with zipfile.ZipFile(source) as z:
        entries = z.infolist()
        require(0 < len(entries) <= 8192 and not z.comment, "Unsupported archive size or comment")
        names = set()
        for item in entries:
            member_ok(item.filename)
            key = item.filename.lower()
            require(item.orig_filename == item.filename and key not in names and
                    item.compress_type == zipfile.ZIP_STORED and not item.extra and
                    item.flag_bits == 0 and item.compress_size == item.file_size and
                    not stat.S_ISLNK(item.external_attr >> 16), "Unsupported or duplicate Leaf entry")
            names.add(key)
        require("leaf.ini" in z.namelist() and z.getinfo("leaf.ini").file_size <= 16384,
                "Missing or oversized root leaf.ini")
        meta = {}
        for line in z.read("leaf.ini").decode("ascii").splitlines():
            key, sep, value = line.partition("=")
            require(sep and key and value and key not in meta and "\0" not in value, "Invalid leaf.ini")
            meta[key] = value
        deps = [v.strip() for v in meta.pop("depends").split(",")] if "depends" in meta else []
        require(set(meta) == {"id", "name", "format", "abi", "architecture", "host_build", "entry"}
                and meta["format"] == meta["abi"] == "1" and meta["host_build"] == HOST
                and meta["architecture"] == "x86_64" and len(meta["name"]) <= 160, "Incompatible Leaf")
        key = meta["id"]
        require(all(re.fullmatch("[a-z0-9_-]{1,48}", v) for v in [key, *deps])
                and len({key, *deps}) == 1 + len(deps), "Invalid module ID or dependencies")
        dll = meta["entry"]
        require(dll.lower().endswith(".dll") and dll in z.namelist()
                and z.getinfo(dll).file_size <= 128 * 1024**2, "Missing or oversized module DLL")
        require(z.testzip() is None, "Leaf CRC mismatch")
        code = z.read(dll)
        verify_pe(code)
        return key, deps, dll, code


def build_leaf(name, source, assets):
    dll = "leaf_" + name + ".dll"
    if source.suffix.lower() == ".leaf":
        key, deps, entry, code = read_leaf(source)
        require((key, deps, entry) == (name, [], dll), "Wrong local module template")
    else:
        require(source.name.lower() == dll and source.stat().st_size <= 128 * 1024**2,
                f"Select the locally built {dll}")
        code = source.read_bytes()
        verify_pe(code)
    manifest = (f"format=1\nid={name}\nname={MODULES[name]}\nabi=1\n"
                f"architecture=x86_64\nentry={dll}\nhost_build={HOST}\n")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED, allowZip64=False) as z:
        for filename, data in {"leaf.ini": manifest.encode(), dll: code, **assets}.items():
            z.writestr(zipfile.ZipInfo(filename), data)
    output.seek(0)
    read_leaf(output)
    return output.getvalue()


def vc_files(root):
    for key, magic in {"data/gta_vc.dat": b"", "models/gta3.img": b"", "models/gta3.dir": b"",
                       "anim/ped.ifp": b"ANPK", "text/american.gxt": b"TABL", "data/main.scm": b"",
                       "audio/sfx.raw": b"", "audio/sfx.sdt": b""}.items():
        file = root / key
        require(file.is_file() and file.stat().st_size > 0, f"Missing classic Vice City input: {key}")
        with file.open("rb") as stream:
            require(stream.read(len(magic)) == magic, f"Wrong classic Vice City format: {key}")
    index = root / "models/gta3.dir"
    length = (root / "models/gta3.img").stat().st_size
    require(32 <= index.stat().st_size <= 32 * 200000, "Bad VC index size")
    rows = struct.iter_unpack("<II24s", index.read_bytes())
    require(all((s + n) * 2048 <= length for s, n, _ in rows), "Truncated VC archive")
    for name in ("anim", "audio", "data", "models", "text", "txd"):
        folder = root / name
        no_link(folder)
        for file in files(folder):
            if file.suffix[1:].lower() in GAME_TYPES:
                yield file


def plan(options):
    require(bool(options.sa) == bool(options.jetpack or options.traversal),
            "Provide --sa with at least one of --jetpack and --traversal")
    out = local(options.out, new=True)
    vc, engine = local(options.vc), local(options.engine)
    roots = [vc, engine, Path(__file__).resolve().parent]
    if options.sa:
        sa = local(options.sa)
        roots.append(sa)
    for raw in [options.player, options.jetpack, options.traversal, *options.install]:
        if raw:
            roots.append(local(raw))
    for root in roots:
        require(not out.is_relative_to(root) and not root.is_relative_to(out),
                "Destination must be separate from the source kit and all inputs")
    require(not out.exists() or out.is_dir(), "Output is not a folder")
    exe = engine / "Leafie.exe"
    if not exe.exists():
        exe = engine / "reVC.exe"
    no_link(exe)
    require(exe.stat().st_size <= 512 * 1024**2, "Unexpected host size")
    verify_pe(exe.read_bytes(), dll=False)
    result = {"engine/Leafie.exe": exe, "Start Playground.cmd": LAUNCH}
    for name in (*RUNTIME, "gamecontrollerdb.txt"):
        file = engine / name
        if name.endswith(".txt") and not file.exists():
            continue
        no_link(file)
        require(file.is_file() and file.stat().st_size > 0, f"Missing runtime {name}")
        result["engine/" + name] = file
    for file in vc_files(vc):
        result["game-data/" + file.relative_to(vc).as_posix()] = file
    modules = {}
    for key in MODULES:
        raw = getattr(options, key)
        if raw:
            resources = {}
            if key in ("jetpack", "traversal"):
                bank = "models/gta3.img" if key == "jetpack" else "anim/anim.img"
                for child in ("data/gta.dat", bank, "anim/ped.ifp"):
                    local(str(sa / child))
                resources = jetpack.assets(sa) if key == "jetpack" else traversal.assets(vc, sa)
            result[f"profile/leaves/{key}.leaf"] = build_leaf(key, local(raw), resources)
            modules[key] = []
    for raw in options.install:
        path = local(raw)
        require(path.suffix.lower() == ".leaf" and path.stat().st_size < 2**32,
                "Supply a local Leaf smaller than 4 GiB")
        key, deps, _, _code = read_leaf(path)
        require(key not in modules, f"Duplicate module: {key}")
        member_ok(key + ".leaf")
        modules[key] = deps
        result[f"profile/leaves/{key}.leaf"] = path
    pending = dict(modules)
    done = set()
    while pending:
        ready = {key for key, deps in pending.items() if set(deps) <= done}
        require(ready, "Missing or cyclic dependencies: " + ", ".join(pending))
        for key in ready:
            del pending[key]
        done.update(ready)
    print("Classic Vice City, local D3D11 engine, modules:", ", ".join(modules) or "none")
    print("Output:", out)
    return out, result


def publish(out, result):
    existing = out.exists()
    if existing:
        present = {p.relative_to(out).as_posix() for p in files(out)}
        require(present == set(result) | {"engine/reVC.exe"}, "Destination already used; choose another")
        require((out / "engine/reVC.exe").samefile(out / "engine/Leafie.exe"), "Unexpected engine layout")
    with tempfile.TemporaryDirectory(prefix=".playground-", dir=out.parent) as stage:
        target = Path(stage) / "release"
        if not existing:
            (target / "profile/leaves").mkdir(parents=True)
        for relative, source in result.items():
            dest = (out if existing else target) / relative
            if not existing:
                dest.parent.mkdir(parents=True, exist_ok=True)
                if isinstance(source, bytes):
                    dest.write_bytes(source)
                else:
                    shutil.copyfile(source, dest)
            expected = hashlib.sha256(source).digest() if isinstance(source, bytes) else digest(source)
            require(digest(dest) == expected, f"Mismatch at {relative}; use a fresh output")
            if relative.endswith(".leaf"):
                read_leaf(dest)
        if existing:
            print("Already identical. Nothing changed.")
            return
        (target / "engine/reVC.exe").hardlink_to(target / "engine/Leafie.exe")
        require(not os.path.lexists(out), "Destination appeared during setup")
        target.rename(out)
    print("Profile assembled. No game was launched.")


def ask(prompt):
    return input(prompt + ": ").strip().strip('"')


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ("vc", "engine", "out", "player", "sa", "jetpack", "traversal"):
        parser.add_argument("--" + key)
    parser.add_argument("--install", action="append", default=[])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    require(os.name == "nt" and sys.version_info >= (3, 10), "Windows with Python 3.10+ required")
    interactive = not argv
    print("Only use trusted native builds and Leaf packages. Keep generated files private.")
    if interactive:
        args.vc = ask("Classic PC Vice City game folder")
        args.engine = ask("Local Playground D3D11 engine folder")
        args.player = ask("Optional TV DLL or player.leaf (Enter to skip)")
        args.sa = ask("Optional classic PC San Andreas folder for Jetpack or swimming (Enter to skip)")
        if args.sa:
            args.jetpack = ask("Matching Jetpack DLL or jetpack.leaf (Enter to skip)")
            args.traversal = ask("Matching traversal DLL or traversal.leaf (Enter to skip)")
        while pack := ask("Other trusted .leaf to install (Enter to finish)"):
            args.install.append(pack)
        args.out = ask("New output folder under an existing local directory")
    out, result = plan(args)
    if args.dry_run:
        print("Preview only, no files written.")
    elif not interactive or input("Build this private copy? [y/N] ").lower() == "y":
        publish(out, result)
    else:
        print("Canceled.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, EOFError, struct.error, zipfile.BadZipFile, RuntimeError) as exc:
        print("Setup stopped:", exc, file=sys.stderr)
        sys.exit(1)
