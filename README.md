# Playground | local release builder v3

This is a source-only Windows kit for assembling a private Playground profile.
It is not a download of the game, the engine, or the complete three-city mod.
No binaries, packs, extracted assets or third-party source trees are included.

See [MODULES.md](MODULES.md) for the 28 optional Leaves and their source
requirements. This kit builds three: TV, Jetpack and swimming/climbing.
It does not include or download any native module or game data.

## Pick a route

- **Build.cmd** compiles a private host and matching modules from a separate
  local source checkout, then runs the assembly step. No prebuilt engine needed.
- **Setup.cmd** assembles a profile using a trusted, already compiled engine.

## Build locally from source

Prerequisites: Windows x64 on a local volume supporting hard links, Python
3.10+, CMake and Ninja on PATH, MSYS2 UCRT64 with GCC/G++, windres, OpenAL,
mpg123, zlib and xz development files. Use a **trusted, complete Playground
source checkout** with the Leaf v1 host, standalone path resolver, TV, Jetpack and
swimming module targets, the required vendor sources (including Jolt and
lodepng), plus its matching patched D3D11 librw source tree. This kit does not
fetch them, and a vanilla engine or an older repository snapshot is insufficient.
Build scripts run local code; inspect your inputs before building.

Double-click **Build.cmd** and enter those paths, classic Vice City, optionally
classic San Andreas, then two **new** local folders for the build and private
output. Choose short paths under existing directories. For a preflight without
running a compiler, supply the equivalent options in PowerShell:

```powershell
.\Build.cmd --source "D:\Dev\Playground" --librw "D:\Dev\renderer" --ucrt "D:\msys64\ucrt64" --vc "D:\Games\Vice City" --sa "D:\Games\San Andreas" --work "D:\Build-01" --out "D:\Private-01" --jobs 4 --dry-run
```

Remove `--dry-run` to compile. The build targets classic VC with OpenAL,
D3D11 and expanded map streaming disabled. All three plugins compile against the
new host; only TV is packaged when SA is omitted. The work tree is private
and preserved for diagnostics on failure. No installation into the source
checkout or original games is requested. Reuse the resulting engine and
module DLLs with **Setup.cmd** if desired. No automatic game launch.

### Private build log and checks

To capture a local log, repeat the example above with fresh output paths,
omit `--dry-run`, and append `*> "$env:TEMP\playground-build.log"` on that same
PowerShell line. Check `$LASTEXITCODE` immediately afterward (zero indicates
success). The log includes the four SHA-256 hashes and output folder. Keep
it outside the repository: compiler diagnostics may include personal paths.

In PowerShell, change the output path below to verify a completed assembly
without launching it. Run from the kit folder:

```powershell
$dest = "D:\Private-01"
Get-FileHash "$dest\engine\Leafie.exe", "$dest\engine\reVC.exe", "$dest\profile\leaves\*.leaf"
python -B -c "from pathlib import Path; import sys,playground as p; root=Path(sys.argv[1]); p.verify_pe((root/'engine/Leafie.exe').read_bytes(),False); p.require((root/'engine/Leafie.exe').samefile(root/'engine/reVC.exe'),'engine alias missing'); [print(f.name,p.read_leaf(f)[:3]) for f in sorted((root/'profile/leaves').glob('*.leaf'))]" "$dest"
```

The local build check used Windows x64, UCRT64 GCC 16.2, CMake 3.31.12,
Ninja 1.13.2, a complete working tree and its patched renderer. A clean
compile and assembly with classic PC Vice City and San Andreas succeeded.
Local archives were checked against the linked DLLs. Jetpack and swimming
resources were compared to the existing private conversions. These are compile and packaging
checks, **not** a game boot or gameplay test. This is not the expanded live
world, its branding patches, or its complete Leaf set. Local PE outputs may
differ across builds. Windows Media Foundation and legacy XInput 1.3 are
runtime requirements for this tested configuration.

## Setup from existing binaries

1. Install Python 3.10+ on Windows x64. Only the standard library is used.
2. Obtain your own **classic PC Vice City** installation and a compatible,
   trusted **Playground D3D11** engine folder. The latter is a separate build
   prerequisite, not the original game executable. It must contain reVC.exe
   (or Leafie.exe), the matching runtime libraries and the Leaf v1 host
   marker `e19f406-leaf-dx11-3`. Use a compatible checkout/toolchain and
   matching module builds. An arbitrary upstream executable will not work.
3. Double-click **Setup.cmd**. Supply game and engine folders, select optional
   modules, then pick a **new** local folder outside this kit and every input.
   Review the plan before confirming. No network or administrator access is needed.
4. After successful assembly use **Start Playground.cmd** in the output.
   Keep that whole directory private. It contains your local game content.

For a noninteractive preview (PowerShell):

```powershell
.\Setup.cmd --vc "D:\Games\Vice City" --engine "D:\Build\engine" --out "D:\Playground-Test" --dry-run
```

Remove `--dry-run` to build. Optional arguments:

- `--player "D:\Build\leaf_player.dll"` builds the TV Leaf. No videos included.
- `--sa "D:\Games\San Andreas" --jetpack "D:\Build\leaf_jetpack.dll"`
  builds the Jetpack Leaf from the classic PC VER2 archive and ANP3 animation bank.
- `--sa "D:\Games\San Andreas" --traversal "D:\Build\leaf_traversal.dll"`
  converts seven swimming clips from `anim/anim.img`, seven climbing clips
  from `anim/ped.ifp`, and 18 pool surfaces from Vice City. Supply `--sa` once
  when combining Jetpack and swimming. No project world files are reused.
- Any module input can instead be a matching trusted local .leaf; the builder
  reads only its matching DLL for the rebuild. It does not reuse donor artwork.
- Repeat `--install "D:\PrivatePacks\name.leaf"` to stage already-built trusted
  compatible Leaves. **A Leaf runs native code.** Structure checks are not a
  security review. Only use files you trust and have permission to use.

## Boundaries

The VC check is a layout and file-format check, not DRM, a complete installation
audit or proof of compatibility. Use an unmodified classic copy. Setup copies
allowlisted game folders, not the original executable, saves, or loose mods.
It builds into a temporary sibling and publishes the folder only after validation.
An identical rerun is a no-op. A different or used destination is never replaced;
build into another fresh folder. Keep the older folder to roll back.

No full III, SA or Stories city conversion, Definitive Edition, PS2 or PSP
installer is included. Full city adapters need separate ID remapping, collision,
streaming and era integration. Existing Stories conversion work used local PS2
disc data, not interchangeable PC installs or PSP files. Unsupported options
fail rather than producing placeholder packages.

## Provenance & checks

New packaging, verification, launcher and conversion source only. The manifest
contract follows Playground's Leaf v1 loader. The Jetpack recipe follows the
project's local SA importer conventions: two sector-aligned resources plus
the idle clip converted to ANPK with the VC skeleton. No game asset is encoded
in this code. The Traversal recipe reads local model materials and geometry,
keeps horizontal water surfaces and converts animation keys to VC bones.
A host marker identifies an ABI family, **not** binary compatibility
across all builds. Use the same revision for host and native modules.

Run `python -B -m unittest test_builder` for local checks. Before committing,
run `python -B check_source.py` and review the exact files staged. Neither the
ignore rules nor the scanner substitutes for reviewing ownership and file contents.

## Verify locally installed Leaves

Run `python audit_leaves.py "D:\Private-01\profile\leaves"` to check enabled
packs without starting the game. The audit checks archive integrity, the
expected host ABI, native entry files, duplicate IDs and dependencies.
It ignores disabled packs and backups. A pass does not verify gameplay.

### Compatibility check: 2026-12-12

All 28 enabled packages in the local Preview passed the static audit. The
installed engine initialized all 28 together in an isolated profile, reached
the sandbox, and remained running through a 12-second observation window.
Separate source-level checks passed for jetpack flight, hoverboard water
movement, swimming/ramp behavior, bicycle riding, and train model normalization.
These results do not establish that every feature works in live gameplay.
The source kit builds only the three Leaves listed above; the rest came
from the matching, already installed local Preview.

### Engine fixes for a compatible local checkout

These source patches are separate from the installer and from the legacy
branch. Review them and use `git apply --check` against your local engine
source before applying. A checkout that already includes the fix should
not apply it again.

- `audio-crash.patch` bounds the stock vehicle audio table and rejects
  invalid OpenAL sample metadata. An isolated native test passed 142 checks.
- `menu-navigation.patch` aligns rendered Options rows with the active menu
  and corrects the Stats Back target. Native scripted Options, Map, Stats
  and Briefs navigation passed. The Graphics label needs row 31 in the
  matching local menu artwork; that artwork is not uploaded here.

Neither patch includes engine binaries, donor models, or audio.

- `walkman-controls.patch` pairs a host update with its matching DeLorean
  module. M toggles headphones, holding R changes station, Shift+R changes
  the MP3 track, and tapping R retains remote control. An isolated in-game
  run with timed input and generated MP3s passed mode changes, track
  advancement and wrapping, and remote acquisition and release. Output was
  muted, so this verifies decoder and control state, not listening quality.

- `tv-playback.patch` discovers new recordings while the TV is running,
  skips unreadable files, and adds channel, fullscreen, and volume controls.
  An isolated native run used synthetic 720p video, decoded audio through a
  muted output, switched to a clip added during playback, and exited TV
  controls without stopping the video. JVC camera recording is separate
  and is not implemented by this patch.

- `menu-input.patch` builds on the Options/navigation patch: accurate
  click hit-testing, Escape Back without dropping pause, no pause footer,
  and a branded exit using existing local artwork. The isolated game
  passed all 26 scripted controller/mouse-state transitions through
  Options, Map, Stats, Briefs, and Quit. This is not a hardware input test.

- `board-controls.patch` uses the mapped vehicle button for both hoverboards,
  updates dry-land movement and scooter foot placement, and stops the
  skateboard pickup from granting a bat. Native scripted checks covered
  mount/dismount, both gamepad layouts, scooter ankle targets, and the pickup
  inventory. The separate deterministic water test retained the 5 mph push cap.

- `happiness-collision.patch` restores solid surfaces for the imported
  Happiness Island buildings and terrain without making unrelated distant
  models solid. In an isolated native run, teleport worked and the matched
  collision survey gained 65,618 hits with no existing hits lost.
- `liberty-camera.patch` prevents overhead geometry from lifting the on-foot
  camera. Native runs checked elevated tracks, awnings, bridges, and a
  tunnel on foot, then verified the existing chase camera on road segments
  beneath overhead geometry. The fix is installed in the local Preview.
  First-person and cinematic cameras were not part of this check.
- `train-controls.patch` and `train-wheels.patch` fix mapped boarding,
  whistle release, and wheel rotation using the donor tread dimensions.
  A native Rogers run checked boarding and exit, stopped the sustained
  whistle on release, and exercised forward and reverse wheel motion.
  The run used silent OpenAL and did not resize or redistribute wheel assets.

### Night Wagon ramp fit

Requires the matching local Night Wagon Blender scene, original cooked
mesh, and local cooker. Run `ramp_shoes.py` in Blender with the original
scene open and a separate output directory in `LEAF_RAIL_WAGON_BUILD_DIR`.
Cook only the two objects whose names start with `Rail landing shoe `
with the matching local cooker. Append the resulting one-material mesh via
`python merge_ramp_shoes.py ORIGINAL.mesh SHOES.mesh NEW.mesh`.
Keep the original textures. The merger preserves the old vertices,
triangles and pivot bytes and writes to a new file only.

The mesh reproduced byte for byte and passed the isolated San Andreas
stock-rail rollout, rail coupling, and wagon removal sequence. The updated
wagon and ramp feet are installed in the local Preview. No stock track data
changed. The Blender scene and cooked assets are not in Git.

### DeLorean cockpit controls

`delorean-cockpit.patch` animates the time-circuit keypad during remote
control with the driver seat empty and avoids double-toggling when both
plus keys are held. An isolated native run verified the keypad digits,
Enter button, confirmation light, and the new destination on the display.

### Vice City Walkman pickup

`walkman-pickup.patch` uses the installed Vice City `pickupmusic` model for
the optional Walkman Pickup debug action. Apply on top of the Walkman
controls patch. The world pickup does not replace the wearable models.
Native testing verified model creation, duplicate prevention, on-foot
collection, preserved weapon slots and ammo, and loading the three
wearable models. The donor model and textures are not included.

### GTA III headphone pedestrian

`iii-headphone-ped.patch` makes the original headphone pedestrian leak
a faint, low-pass-filtered GTA III station from his head. Each spawn keeps
one station; the player radio stays on its own stream. The native muted
test verified position and attenuation, silence at about 3 metres, and no
headphone stream outside Liberty City or the GTA III era. No radio content
or model data is part of this patch.

### Harbour Tunnel backup Time Train

Apply `harbour-spur.patch` to the host and `harbour-backup-train.patch`
on top of `train-controls.patch` in the time-trains Leaf, with the matching
wheel fix. The private Harwood route reuses the existing rails, is not used
by any ambient train route, and keeps a buffered stop before the far portal.
The parked backup is available from 1893 onward and does not duplicate
itself. An isolated in-game test verified absence in 1892, one parked
train in 1893, boarding, and 404 metres of travel to a clean endpoint stop.
The donor train and map data are not included.

### Harbour Tunnel pedestrians

`harwood-pedestrians.patch` restores the four GTA III tunnel figures at
their original positions and makes Darkel a rare Halloween midnight
encounter. Novy is eligible in the GTA III pedestrian rotation; Darkel is
not. `stage_harwood.py` requires local GTA III and Vice City data and the
compatible import helpers from the full local checkout
(`leaf-modules/locations` on PYTHONPATH). Stage in a new directory; retain
all unrelated era files in the game when applying the generated changes.
No donor models or fan-made buskers are included.

The isolated native test checked the group before midnight, a forced
winning roll at midnight, disappearance after the window, no reroll
after a rewind, and removal in the other era. Novy loaded and spawned;
natural street selection was not checked in that run.

### JVC recording and TV playback

Apply `jvc-video.patch` after `tv-playback.patch` and the matching local
JVC equipment integration. The base patch adds the aim transition, a blue
viewfinder, and 720p MP4 capture from the game's own render target.
`jvc-game-audio.patch` adds in-game effects audio, not microphone, desktop
audio, or streamed music and radio. Apply `jvc-camera-dock.patch` after
those patches for placing the camera on the TV and returning it to hand.

Isolated native runs verified the aim transition, capture with game sound
effects, TV video and audio playback, docking, and return to hand. They
used game-local scripted inputs rather than physical mouse operation.
Recording and playback are installed in the local Preview. No recordings
or game assets are included here.

### Value Van rear radio

Apply `value-van-radio-host.patch` after the headphone pedestrian patch and
`value-van-radio-leaf.patch` to the matching local Value Van source
(directory containing ValueVan.cpp). The rear cargo ramp now lets some
radio out as it opens, fades on closure, and stays silent when shut.
An isolated native test passed 122 opening and closing mixer samples
with muted output. The two source patches preserve native cab-door radio.

### Original PS2 busker models

`stage_buskers.py` extends the staged Harbour/Novy era with the four
original GTA III PS2 busker models; it does not include them. Use the
matching local USA PS2 disc image, a local Vice City donor, the staged
era directory, and the original game-data directory as inputs. Use a
new output directory and the same local importer helpers. Preserve all
unrelated era files when deploying. Scripted native checks loaded all
four textures and rigs and verified their GTA III roster slots and
absence from the 1998 roster. Street performances were not added.

### DeLorean gullwing contact

`gullwing-door-contact.patch` targets the earlier local MovingDoors
integration (the matching src/core/MovingDoors.h is required). It keeps
side pushes from closing the gullwing and keeps the player's feet above
the articulated panel during a weight-triggered close. Isolated native
checks on the combined Harwood build verified side contact, dropping
onto the open door, and closing from a standing start. Forced open-door
teleports are not supported by this fix. No engine or game assets are
included.

### Value Van cargo and ramp

Apply the four Leaf patches in order after the matching release-coast
Value Van sources and the rear-radio Leaf patch:

1. value-van-dimensions.patch
2. value-van-instance-fit.patch
3. value-van-retention.patch
4. value-van-delorean-fit.patch

Apply value-van-cargo-host.patch separately to the matching engine
Automobile.cpp with the existing tow support. Rebuild the host and the
Value Van Leaf together. No DeLorean package change is needed.

The van keeps its original length and height and is widened by 5%.
Cargo must fit the bay and ramp sweep. Only an accepted Part I or II
DeLorean paired with this van gets the corrected rear contact geometry;
ordinary road collision is unchanged. In-game checks covered lock,
release, obstruction, reversal, and fit rejection. Other DeLorean
assemblies are not supported for loading by this update.


### DeLorean fueling and case transfer

Apply delorean-fueling.patch to a compatible DeLorean module checkout
after the cockpit integration. It retains the original item and
button sequence while keeping the canister visible during fueling
and until the player returns it. The passenger footwell faces the
case latches toward the seat. Native scripted interaction checks
covered stowing, retrieving, cancellation, refueling, and returning
the empty canister. No original meshes or textures are included.


### Part I lightning hook

Apply delorean-lightning-hook.patch after delorean-fueling.patch and
lightning-hook-menu.patch after the equipment menu changes. Rebuild the
module and host together. Tab transfers the hook at the passenger and
rear mounts. The Playground Weapons menu equips the same in-game prop,
with the normal attack input and without changing a weapon slot.
Native checks covered both mounts, a swing, menu selection, duplicate
prevention, and the case and hoverboard input guards. No assets included.


### Horse-drawn carriage driving

Apply carriage-driving.patch to the local wagons module. It broadens
obstacle checks around the wagon, brakes before reversing, and matches
the wagon cruise to the mounted horse team's pace. Native scripted
driving covered the stagecoach and open carriage; the standalone
geometry tests also exercised a narrow post across both bodies.
This patch does not change the mounted-horse sprint or rider inventory.


### Mounted horse reins and team turning

Apply horse-reins.patch after horse-pace.patch. The reins are pinned
to the rider's hands and the bridle and use local clearance around
the neck. Only the mount and mounted ride draw them. Carriage-team
horses select directional turning clips without changing the wagon
controls, horse sprint, or player inventory.


### Two-handed lightning hook

Apply lightning-hook-grip.patch after delorean-lightning-hook.patch.
The hook sits across both hands and uses the base game's katana attack
animation. The mount interactions, weapon inventory, and hit behavior
are unchanged. The hoverboard's melee helper keeps its previous
default motion; the hook opts into the katana motion.


### Carriage wheel bands

Apply carriage-wheel-bands.patch after carriage-driving.patch in a
full compatible source checkout with the existing stainless and
native D3D11 effect headers. The patch rebuilds just the outer wheel
bands at the original dimensions, with separate spokes and hubs.
The shared DeLorean stainless shading does not require a car instance.
Both wagons also render the bands with a matte fallback. No original
textures or meshes are included in the patch.


### Value Van Tab handoff

Apply value-van-seat-transfer.patch after the four cargo and ramp
Leaf patches, and delorean-case-tab-priority.patch after the hookup
and grip work in the DeLorean module. Rebuild both Leaves. An active
case interaction gets Tab priority. The seat swap waits for a fully
closed or fully open ramp, then switches the chase camera to the
new vehicle with a direct cut. Native tests used the Part I DeLorean
and the Manana, and checked cancellation and occupied-cab rejection.


### Open Stagecoach and lanterns

Apply rail-wagon-lanterns.patch after delorean-case-tab-priority.patch
and the current Debug Lightning Hook menu integration. Apply
horse-team-world-coordinates.patch after horse-reins.patch. Rebuild
the host and the DeLorean and horse modules. The wagon spawns on
nearby stock rails and stays still with the rail feet locked, even
when the team is attached. Hold Tab at the feet to remove the empty
wagon; tap Tab beside a loaded wagon to release the DeLorean first.
The handheld lantern has an inner flame, transparent glass, amber
lighting, and the existing game fire effect on impact. No assets
from other games are included.


### Value Van roof lamps

Apply value-van-roof-lamps.patch after value-van-seat-transfer.patch.
The six donor roof lenses stay visible when off, with their original
unlit face textures. Switching them on selects the matching lit faces
and enables the existing ground lighting; switching them off clears
both. In-game checks covered daylight and night.


### Value Van ramp approach assist

Apply value-van-ramp-assist.patch after value-van-roof-lamps.patch.
The assist gently brakes an eligible player-driven car approaching
a stationary van through its fully open ramp. It does not steer,
alter collision, change the cargo fit check, or brake in reverse.
Scripted native approaches passed with the Part I and II DeLoreans
and a centered Manana. The off-center Manana was correctly rejected.

### Curved rail wagon ramp and lantern shelf

Apply rail-wagon-curved-ramp.patch after rail-wagon-lanterns.patch.
Build the module and recook the separate Night Wagon mesh with the
updated Blender generator in the matching local source checkout.
The curved ramp and wheel path use the same dimensions. The game
continues to use stock tracks. Tap Tab for the brake, hold Tab by the
shelf to take or replace the lantern, and hold Tab at the feet to
clear the empty wagon. The vehicle glass shader is shared and the
inner flame reacts to movement and flickers.

Apply hand-lantern-grip.patch last. It seats the handle inside the
curled fingers by aligning the hand and rolling the forearm, without
changing the elbow pose, wagon light, or throw. No mesh, texture,
binary, film footage or Blender project is included in these patches.


### Moonlit settings screens

Apply moonlit-settings.patch after the current menu and local pause
soundtrack code. Controls, Audio, Display, Graphics, Language and
Player Setup use the Moonlit presentation. Text fallbacks repair
missing captions while preserving original translations. Existing
controls, settings, menu sound requests, and specialized rebinding
UI are retained.


### Moonlit water and blinking

Apply moonlit-menu-motion.patch after moonlit-settings.patch. It
animates the water reflections and occasional blinks using masked
draws over the existing artwork. The art files, menu sound and layout
are unchanged. Tested in native 1280 by 720 and 1024 by 768 captures.


### Moonlit pause screens and Escape

Apply moonlit-escape-cues.patch and moonlit-cherry-cursor.patch after
moonlit-menu-motion.patch. Escape no longer plays the pause/resume
cue, but other menu actions keep their sounds. The cursor is a
compact green cherry leaf with the existing hotspot.

Apply moonlit-pause-pages.patch next. Briefs and Stats use the
Moonlit presentation; the world map uses the same header without
changing native pan, zoom, markers or legend.

### Rail wagon feet

Apply rail-wagon-foot-fit.patch after the curved ramp and hand
lantern patches. The castings fit independently to the rail-head
survey in Liberty City and San Andreas. The ramps, brake behavior,
and DeLorean rollout are unchanged. The locally authored wagon
model is a separate input; no mesh, textures or binaries are included.
