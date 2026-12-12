# Leaf inputs: 28 optional packages

Inventory of package IDs, DLL entries and declared dependencies observed in one
local profile. The input descriptions are based on the corresponding project
packagers, asset preparation scripts and archive metadata. They are source
requirements, not proof of authorship, rights, or availability for distribution.
A dash means no other **Leaf** declared in that manifest, not that the module
works without its host, external data or a compatible world.

Every row includes native code and requires a trusted local DLL matched to the
Playground host. None of those binaries, third-party sources or assets is
provided here. The project-side integration code lives in the external checkout.
**Build** means this kit compiles that module from the checkout. **Local** means
there is no rebuild recipe here: a trusted existing compatible pack is needed.
Use a private build where the underlying content and dependencies are present.

| Leaf ID | Native entry | Required inputs beyond the base installation | Depends on | Route |
|---|---|---|---|---|
| animal_photo | leaf_animal_photo.dll | Photo logic and motion banks derived from the installed animal Leaves | animals,cabela,sims2_pets,fable_animals,fable2_animals,horses,vehicles | Local |
| animals | leaf_animals.dll | GUN animal meshes, motions, audio and donor scripts | - | Local |
| arcade | leaf_arcade.dll | Emulator integration and KNES license; optional local ROMs remain separate | - | Local |
| balls | leaf_balls.dll | San Andreas PC sports models, textures and generated skins | - | Local |
| bike_trix | leaf_bike_trix.dll | Mirra PC movement conversion | bmx | Local |
| bmx | leaf_bmx.dll | San Andreas PC bicycle models, textures, collisions, animations and audio | - | Local |
| cabela | leaf_cabela.dll | Cabela disc R8YE52 wildlife assets and conversion tools | - | Local |
| debug | leaf_debug.dll | Project debug/release variant plus generated startup script matched to the host | - | Local |
| delorean | bttf_delorean.dll | BTTF HV donor models, textures, sounds, equipment and project effects | - | Local |
| fable2_animals | leaf_fable2_animals.dll | Fable II disc resources and conversion tools | physics | Local |
| fable_animals | leaf_fable_animals.dll | Fable: The Lost Chapters PC game resources and conversion tools | physics | Local |
| graphics | leaf_graphics.dll | Local particle texture dictionary, project water resources and shaders | - | Local |
| gun_weapons | leaf_gun_weapons.dll | GUN donor resources and conversion tools | physics | Local |
| horses | leaf_horses.dll | GUN horse and rider models, motions and sounds | - | Local |
| hoverboard | leaf_hoverboard.dll | BTTF HV boards, handlebar and pose plus Tony Hawk's Underground motion subset | - | Local |
| jetpack | leaf_jetpack.dll | San Andreas PC model, texture and idle animation | - | Build |
| jetski | leaf_jetski.dll | Vice City Stories **PSP** model, textures, collision and animations | - | Local |
| parachute | leaf_parachute.dll | San Andreas canopy, backpack, animation conversion and cloth variants | - | Local |
| physics | leaf_physics.dll | Jolt library integration and license | - | Local |
| player | leaf_player.dll | TV code, Media Foundation and OpenAL; local videos stay separate | - | Build |
| sa-tow-cable | sa_tow_cable.dll | Project tow extension; requires a host/world with the SA truck present | - | Local |
| sims2_pets | leaf_sims2_pets.dll | The Sims 2 Pets data, local custom pet pack and generated conversions | - | Local |
| skateboard | leaf_skateboard.dll | San Andreas board art plus Tony Hawk's Underground PC animations and audio | - | Local |
| time-trains | bttf_time_trains.dll | BTTF HV rail vehicle models, textures, collision and sound assets | - | Local |
| traversal | leaf_traversal.dll | San Andreas PC swim and climb clips plus 18 Vice City PC pool meshes | - | Build |
| value-van | bttf_value_van.dll | BTTF HV truck model, collision and textures plus opening audio | - | Local |
| vehicles | leaf_vehicles.dll | San Andreas PC vehicle art, collision and animations plus project menu data | - | Local |
| wagons | leaf_wagons.dll | GUN wagons, motion and driver data | horses | Local |

The optional **Jetski** has a different donor requirement from city-wide
Stories conversions that use PS2 disc data. Neither is a city adapter in this
kit. Installing a single module does not install its map, era tables, or any
unlisted loose game data. The base installer is not a migration utility for
an existing profile, and never sweeps its folder for plugins.
