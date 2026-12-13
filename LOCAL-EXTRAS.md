# Optional local extras

These files are source and setup only. No game assets, music, or arcade ROMs are distributed.

- **CJ's unarmed movement:** Apply cj-movement.patch to the matching host source after the JVC PlayerPed patch. Generate the optional animation bank with: python convert_cj.py <Playground source checkout> <your San Andreas installation> <game-data>/data/cj/cjmove.ifp. The output is generated locally from your own SA installation. The game leaves stock movement intact if this bank is absent or invalid.
- **Pause music:** Apply pause-song.patch after the leaf cursor and Escape patches. Run Install-PauseSong.ps1 -EngineDirectory <folder containing Leafie.exe> with Aviators - Imagine.mp3 already in your Downloads. The installer does not overwrite a different existing pause track.
- **Arcade:** Place local compatible NES files in the active profile's leaves/roms folder. This repository does not contain ROMs.
