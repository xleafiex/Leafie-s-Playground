"""Compile a private, matching D3D11 host + TV + Jetpack + Traversal from trusted local sources."""
import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zipfile

import playground as kit
from playground import require


def prepare(options):
    source, renderer, ucrt, vc = map(kit.local, (options.source, options.librw, options.ucrt, options.vc))
    work, out = (kit.local(p, new=True) for p in (options.work, options.out))
    inputs = [source, renderer, ucrt, vc, Path(__file__).resolve().parent]
    if options.sa:
        inputs.append(kit.local(options.sa))
    for destination, other in [(work, out), (out, work)]:
        for folder in [*inputs, other]:
            require(not destination.is_relative_to(folder) and not folder.is_relative_to(destination),
                    "Use two separate new folders outside all inputs")
        require(not os.path.lexists(destination), f"Choose a new folder: {destination}")
    for relative in ("CMakeLists.txt", "src/leaf/leaf_api.h", "src/core/PlaygroundPaths.cpp",
                     "leaf-modules/CMakeLists.txt", "leaf-modules/player/Player.cpp",
                     "leaf-modules/jetpack/Jetpack.cpp", "leaf-modules/traversal/Traversal.cpp",
                     "vendor/JoltPhysics/Build/CMakeLists.txt",
                     "vendor/librw/src/lodepng/lodepng.cpp"):
        require((source / relative).is_file(), "Incomplete Playground checkout: " + relative)
    require(kit.HOST in (source / "src/leaf/leaf_api.h").read_text(encoding="utf-8"),
            "Incompatible host version")
    for relative in ("CMakeLists.txt", "rw.h", "src/d3d/d3d11.cpp"):
        require((renderer / relative).exists(), "Missing D3D11 renderer source: " + relative)
    tools = ucrt / "bin"
    for name in ("gcc.exe", "g++.exe", "windres.exe", *kit.RUNTIME):
        require((tools / name).is_file(), "Missing UCRT64 prerequisite: " + name)
    require((ucrt / "lib/libopenal.dll.a").is_file(), "UCRT64 OpenAL import library missing")
    cmake, ninja = shutil.which("cmake.exe"), shutil.which("ninja.exe")
    require(cmake and ninja, "Install CMake and Ninja on PATH first")
    list(kit.vc_files(vc))
    if options.sa:
        for relative in ("data/gta.dat", "models/gta3.img", "anim/ped.ifp", "anim/anim.img"):
            kit.local(str(inputs[-1] / relative))
        kit.jetpack.assets(inputs[-1])
        kit.traversal.assets(vc, inputs[-1])
    return source, renderer, ucrt, work, out, cmake, ninja


def build(options):
    source, renderer, ucrt, work, out, cmake, ninja = prepare(options)
    print("Will compile reVC, leaf_player, leaf_jetpack and leaf_traversal in", work, flush=True)
    if options.dry_run:
        print("Prerequisite checks only. No compiler or game launched.")
        return
    tools = ucrt / "bin"
    env = os.environ.copy()
    env["PATH"] = str(tools) + os.pathsep + env.get("PATH", "")
    work.mkdir()
    cache = work / "cmake-build"
    args = [cmake, "-S", str(source), "-B", str(cache), "-G", "Ninja",
            "-DCMAKE_MAKE_PROGRAM=" + Path(ninja).as_posix(),
            "-DCMAKE_C_COMPILER=" + (tools / "gcc.exe").as_posix(),
            "-DCMAKE_CXX_COMPILER=" + (tools / "g++.exe").as_posix(),
            "-DCMAKE_RC_COMPILER=" + (tools / "windres.exe").as_posix(),
            "-DCMAKE_PREFIX_PATH=" + ucrt.as_posix(),
            "-DOPENAL_INCLUDE_DIR=" + (ucrt / "include").as_posix(),
            "-DOPENAL_LIBRARY=" + (ucrt / "lib/libopenal.dll.a").as_posix(),
            "-DREVC_LIBRW_SOURCE=" + renderer.as_posix(),
            "-DLIBRW_PLATFORM=D3D11", "-DLIBRW_TOOLS=OFF", "-DLIBRW_INSTALL=OFF",
            "-DCMAKE_BUILD_TYPE=Release", "-DREVC_AUDIO=OAL", "-DREVC_OPEN_WORLD=OFF",
            "-DFETCHCONTENT_FULLY_DISCONNECTED=ON"]
    subprocess.run(args, check=True, cwd=work, env=env)
    # MinGW emits the import library as a link side effect, not a declared Ninja target.
    # Build the host first so a fresh Ninja invocation sees the import library.
    for targets in (["reVC"], ["leaf_player", "leaf_jetpack", "leaf_traversal"]):
        subprocess.run([cmake, "--build", str(cache), "--parallel", str(options.jobs),
                        "--target", *targets], check=True, cwd=work, env=env)
    engine = work / "engine"
    engine.mkdir()
    shutil.copyfile(cache / "src/reVC.exe", engine / "reVC.exe")
    for name in kit.RUNTIME:
        shutil.copyfile(tools / name, engine / name)
    modules = cache / "leaf-modules"
    player = modules / "leaf_player.dll"
    jetpack = modules / "leaf_jetpack.dll"
    traversal = modules / "leaf_traversal.dll"
    for file in (player, jetpack, traversal):
        kit.verify_pe(file.read_bytes())
        print(file.name, kit.digest(file).hex())
    print("Engine", kit.digest(engine / "reVC.exe").hex())
    package_options = argparse.Namespace(engine=str(engine), vc=options.vc, sa=options.sa,
                                         player=str(player), jetpack=str(jetpack) if options.sa else None,
                                         traversal=str(traversal) if options.sa else None,
                                         install=[], out=str(out))
    kit.publish(*kit.plan(package_options))


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    labels = {"source": "Trusted full Playground source checkout", "librw": "Patched D3D11 librw source",
              "ucrt": "MSYS2 UCRT64 prefix (folder containing bin)", "vc": "Classic Vice City game",
              "sa": "Optional classic San Andreas game for Jetpack and swimming (Enter to skip)",
              "work": "New private build folder", "out": "New private output folder"}
    for key, label in labels.items():
        parser.add_argument("--" + key, help=label, required=bool(argv) and key != "sa")
    parser.add_argument("--jobs", type=int, choices=range(1, 17), default=4)
    parser.add_argument("--dry-run", action="store_true")
    options = parser.parse_args(argv)
    require(os.name == "nt" and sys.version_info >= (3, 10), "Windows with Python 3.10+ required")
    if not argv:
        for key, label in labels.items():
            setattr(options, key, kit.ask(label))
        if input("Build scripts execute code. Compile these trusted inputs? [y/N] ").lower() != "y":
            print("Canceled.")
            return
    build(options)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, EOFError, struct.error, zipfile.BadZipFile, RuntimeError,
            subprocess.CalledProcessError) as exc:
        print("Build stopped:", exc, file=sys.stderr)
        sys.exit(1)
