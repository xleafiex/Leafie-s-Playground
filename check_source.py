"""Check only explicitly approved text files; never add or publish anything."""
from pathlib import Path
import re
import stat
import subprocess
import sys

ALLOWED = {".gitignore", "README.md", "Setup.cmd", "jetpack.py", "playground.py",
           "check_source.py", "test_builder.py", "Build.cmd", "build_local.py", "traversal.py", "MODULES.md", "audit_leaves.py", "audio-crash.patch", "menu-navigation.patch", "walkman-controls.patch", "tv-playback.patch", "menu-input.patch", "board-controls.patch", "happiness-collision.patch", "liberty-camera.patch", "train-controls.patch", "train-wheels.patch", "ramp_shoes.py", "merge_ramp_shoes.py", "delorean-cockpit.patch", "walkman-pickup.patch", "iii-headphone-ped.patch", "harbour-spur.patch", "harbour-backup-train.patch", "harwood-pedestrians.patch", "stage_harwood.py", "jvc-video.patch", "value-van-radio-host.patch", "value-van-radio-leaf.patch", "stage_buskers.py", "gullwing-door-contact.patch", "jvc-game-audio.patch", "debug-menu-cleanup.patch", "leaf-cursor.patch", "escape-menu.patch", "jvc-camera-dock.patch", "cj-movement.patch", "convert_cj.py", "pause-song.patch", "Install-PauseSong.ps1", "LOCAL-EXTRAS.md", "horse-pace.patch", "sports-ball-stability.patch", "debug-equipment-menu.patch", "fix_doc_hair.py", "value-van-dimensions.patch", "value-van-instance-fit.patch", "value-van-retention.patch", "value-van-delorean-fit.patch", "value-van-cargo-host.patch", "delorean-fueling.patch", "delorean-lightning-hook.patch", "lightning-hook-menu.patch", "carriage-driving.patch", "horse-reins.patch", "lightning-hook-grip.patch", "carriage-wheel-bands.patch", "value-van-seat-transfer.patch", "delorean-case-tab-priority.patch", "rail-wagon-lanterns.patch", "horse-team-world-coordinates.patch", "value-van-roof-lamps.patch", "value-van-ramp-assist.patch", "hand-lantern-grip.patch", "rail-wagon-curved-ramp.patch", "moonlit-settings.patch", "moonlit-menu-motion.patch", "rail-wagon-foot-fit.patch", "moonlit-pause-pages.patch", "moonlit-cherry-cursor.patch", "moonlit-escape-cues.patch"}
ROOT = Path(__file__).resolve().parent


def check(name, data):
    if name not in ALLOWED or len(data) > 128 * 1024:
        raise ValueError("Not allowlisted or too large: " + name)
    text = data.decode("utf-8")
    if any(ord(v) < 32 and v not in "\n\t\r" for v in text):
        raise ValueError("Control characters in " + name)
    patterns = [r"(?i)[a-z]:[\\/]Users[\\/]", r"(?i)(?:github_pat_|gh[pousr]_|sk-)[A-Za-z0-9_-]{16,}",
                r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"[A-Za-z0-9+/]{180,}"]
    if any(re.search(pattern, text) for pattern in patterns):
        raise ValueError("Review for credentials, personal paths or embedded data: " + name)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def main():
    # Check the work tree including ignored files, and the actual Git index if present.
    seen = set()
    for path in ROOT.iterdir():
        if path.name == ".git":
            continue
        info = path.lstat()
        if path.is_symlink() or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Refusing link: " + path.name)
        if not path.is_file() or path.name not in ALLOWED or info.st_size > 128 * 1024:
            raise ValueError("Unexpected entry: " + path.name)
        check(path.name, path.read_bytes())
        seen.add(path.name)
    if seen != ALLOWED:
        raise ValueError("Missing: " + ", ".join(sorted(ALLOWED - seen)))
    if (ROOT / ".git").exists():
        staged = set()
        for entry in git("ls-files", "--stage", "-z").split(b"\0"):
            if not entry:
                continue
            info, _, name = entry.decode("utf-8").partition("\t")
            mode, oid, stage = info.split()
            if mode not in ("100644", "100755") or stage != "0" or name not in ALLOWED:
                raise ValueError("Review index entry: " + name)
            if int(git("cat-file", "-s", oid)) > 128 * 1024:
                raise ValueError("Oversize index entry: " + name)
            check(name, git("cat-file", "blob", oid))
            staged.add(name)
        if staged != ALLOWED:
            raise ValueError("Stage exactly the reviewed files before publication.")
        print("Index matches allowlist. Existing history is not audited.")
    print("Clean source layout:", ", ".join(sorted(seen)))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
