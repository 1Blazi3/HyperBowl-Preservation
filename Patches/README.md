# Game patches

## Lobby audio

The [builder](../Builder/README.md#lobby-audio) applies the [lane previews](../README.md#lobby-audio) automatically after the graphics patches. No separate command is needed. To change the mix, edit `MIXES` in [lobby_sounds.py](../Builder/lobby_sounds.py) and rebuild so the sound bank, door assignments and executable stay in sync.

## Result animations

The builder restores the Arcade Edition GUTTER and OUT OF TIME animations on all lanes. Plus selects the animation using the same flag as the result sound. The text animation patch adjusts both entrances and exits for taller and wider aspect ratios while preserving the original playback duration.

To change an existing build, close the game and run one command from the build tools folder. The second command restores the original Plus selection.

```cmd
py Patches\Fixes\patch_result_text.py "D:\Games\HyperBowl"
py Patches\Fixes\patch_result_text.py "D:\Games\HyperBowl" original
```

## Game clock

Close the game. From the build tools folder, run the following command with your game folder and preferred mode. This edits only the clock in Hyperbowl.exe. You can switch modes without rebuilding.

```cmd
py Patches\Fixes\patch_game_clock.py "D:\Games\HyperBowl" realtime
```

| Mode | Game seconds per 10 real seconds |
| --- | --- |
| `classic` (default) | 10.60, matching the original at 60 updates per second |
| `realtime` | 10.00 |
| `original` | Restores the original code. Speed varies with game update rate. |

The builder patches the executable separately after the graphics patches. Both fixed modes retain the 50 ms cap per update, so long stalls can slow the game clock.

## Graphics patches

The builder runs all fixes, then all enhancements, in the order below. Close the game before changing a patch. Run scripts from the extracted tools folder against the built game's Data directory. Append `original` to undo a patch or omit it to apply the default.

## Fixes

| Script | Default |
| --- | --- |
| patch_lobby_geometry.py | Correct piston textures, divider visibility, wall shadows and ceiling geometry |
| patch_classic_geometry.py | Stabilise pillars, posts, alcove shadows and scrolling water |
| patch_sf_bridge_mesh.py | Split the bridge into three meshes (fixes vertex bug introduced on transfer due to plus edition having a lower maximum transformed vertices per mesh. 1,575 compared to 1,824 ) |
| patch_sf_sky_ship_paths.py | Extend both sky ship formations |
| patch_sf_truck_lighting.py | 0.15 fill | Fixes the lighting on the trucks on the bridge (bug introduced on transfer) |
| patch_sf_geometry.py | Stabilise street and building shadows, align crossroads textures and fix the first hillside backdrop |
| patch_tokyo_train.py | Correct train rotation and carriage spacing and hide both return runs |
| patch_tokyo_geometry.py | Stabilise bridge, tunnel and metro shadows, fix crossings and shop windows, and correct vehicle shadows on the bridge |
| patch_high_seas_geometry.py | Stabilise wall shadows, level stair landings and set right island distance to 80% |
| patch_rome_geometry.py | Repair grass, pillars, shadows, paving, dip walls and doorway lighting |

## Widescreen Enhancements

| Script | Default |
| --- | --- |
| patch_sf_gutter_signs.py | Correct gutter sign edges |
| patch_sf_bridge.py | Extend the bridge and its traffic |
| patch_sf_sky.py | 5.5× width, 3× height |
| patch_tokyo_sky.py | 3.2× sky, 1.5× water, automatic strip, skyline offsets 175 and 195 |
| patch_tokyo_crossroads.py | Extend the street fronts at all three crossings and the bridge at the last one |
| patch_tokyo_traffic.py | 2× traffic, 68 generated animations across 34 routes |
| patch_rome_sky.py | 3× width, 2.5× disc, 1.5× height and cloud coverage |
| patch_rome_aqueduct.py | Adds four arches on the left and three on the right for 32:9. Both extensions curve 7 degrees per span and meet the grass at the end piers. |
| patch_yosemite_butterflies.py | Extend crossing flights to 10 seconds with a partner 5 seconds behind |
| patch_classic_walls.py | 2.25× reach |
| patch_scoreboard.py | Extend post-roll scoreboard bars for displays up to 32:9 |
| patch_ScreenTransition.py | 3× reach |
| patch_text_animations.py | Extend BOWL, STRIKE and SPARE vertically. Keep GUTTER (120 keys) off screen at the start and end on tall displays up to 9:21, and smooth the horizontal travel of OUT OF TIME (90 keys) on wide displays up to 32:9. |
| patch_trophy_disc.py | 1.5x backdrop radius |

To undo all graphics changes, reverse the enhancements and then the fixes.

## Tokyo patch compatibility

Apply or restore the five Tokyo patches in any order. Sky changes preserve crossing heights and lighting. Crossroads changes preserve the shop window fix. Keep `patch_tokyo_geometry.py` in `Patches/Fixes` so the crossroads script can use its window routines when needed. The train patch edits the train records independently. The Tokyo traffic script manages the extra animation files when switching between original, 2 and 3.

## Classic geometry, scoreboard and Tokyo geometry

Classic geometry edits `level3.dat` before the rear wall extension. The scoreboard patch edits `common.dat` and moves only the outer ends of the bars. Tokyo geometry edits `level6.dat` with or without the scenery enhancements.

```cmd
py "Patches\Fixes\patch_classic_geometry.py" "C:\Games\HyperBowl\Data"
py "Patches\Widescreen Enhancements\patch_scoreboard.py" "C:\Games\HyperBowl\Data"
py "Patches\Fixes\patch_tokyo_geometry.py" "C:\Games\HyperBowl\Data"
```

Append `original` to any command to restore that patch.

## High Seas geometry

The fix stabilises shading on the inner walls and stair sides, aligns both top steps with the upper deck and brings the right island closer to prevent cloud clipping. It edits only `level1.dat`.

The optional distance is a percentage from 50 to 100. The default is 80. Use 100 to keep the island at its original distance while retaining the wall and stair fixes. Use `original` to restore all three.

```powershell
py "Patches\Fixes\patch_high_seas_geometry.py" "C:\Games\HyperBowl\Data"
py "Patches\Fixes\patch_high_seas_geometry.py" "C:\Games\HyperBowl\Data" 60
py "Patches\Fixes\patch_high_seas_geometry.py" "C:\Games\HyperBowl\Data" original
```

## Lobby geometry

The fix edits `common.dat`. It corrects the piston bases and divider visibility, stabilises shadows on both levels of the corner walls and repairs the ceiling trim and grid. The ceiling wire clamp is configured separately in `HyperBowl.ini`.

```powershell
py "Patches\Fixes\patch_lobby_geometry.py" "C:\Games\HyperBowl\Data"
py "Patches\Fixes\patch_lobby_geometry.py" "C:\Games\HyperBowl\Data" original
```

## Pins of Rome geometry

The fix closes the grass gap, corrects fire pillar textures and shadows, levels uneven paving, aligns the walls at the dip and blends the doorway lighting. Both Rome patches edit `level4.dat`. Apply the geometry fix before the sky enhancement and restore them in reverse order.

```powershell
py "Patches\Fixes\patch_rome_geometry.py" "C:\Games\HyperBowl\Data"
py "Patches\Fixes\patch_rome_geometry.py" "C:\Games\HyperBowl\Data" original
```

## Yosemite butterflies

Each of the 16 crossing butterflies gets a partner in the same formation. They share a random start and fly five seconds apart. While one follows the original crossing, the other loops behind the forest backdrop and approaches diagonally. The circling butterflies keep their original paths.

The patch edits `level2.dat` and `v5-forestscene3.enc`. The butterfly texture clamp is a separate setting in `HyperBowl.ini`.

```powershell
py "Patches\Widescreen Enhancements\patch_yosemite_butterflies.py" "C:\Games\HyperBowl\Data"
py "Patches\Widescreen Enhancements\patch_yosemite_butterflies.py" "C:\Games\HyperBowl\Data" original
```

## Tokyo crossroads

The crossroads patch uses the lane's own window, brick and shopfront textures. It covers the dark walls at the first crossing, continues the shops and offices at the second and extends both sides of the last crossing along with the elevated bridge. The deck turns at the shop corner and follows the wall. The same command adjusts or restores the six k_tokyo_highway_animation_a.gaf through k_tokyo_highway_animation_f.gaf files. Each vehicle keeps its 100 animation keys. Only the right straight beyond X=41 speeds up, moving the turns to roughly X=88 and X=96 while keeping the original frame timing. The traffic patch independently generates 68 animations at 2x or 102 at 3x for the other 34 routes. Each phase takes a different pass to preserve crossing times. The original 34 GAFs remain as source files for switching modes and restoring stock traffic. For a whole-level preview, use only the animations referenced by anim_load in v5-tokyoscene6.enc. One background office rises above the low shops with a gap for Tokyo Tower. The patch can be applied or undone independently of the Tokyo sky, train and traffic patches.

```powershell
py "Patches\Widescreen Enhancements\patch_tokyo_crossroads.py" "C:\Games\HyperBowl\Data"
py "Patches\Widescreen Enhancements\patch_tokyo_crossroads.py" "C:\Games\HyperBowl\Data" original
```

## San Francisco

### Street and building geometry

The geometry fix edits only `level5.dat`. It triangulates roads, kerbs, pavements and building faces to prevent flickering shadows. It also aligns the rails and road markings at all four crossroads and keeps the hillside backdrop visible at wall height on both sides of the first crossing. A faint seam can still appear at some viewing angles.

Run the first command to apply the fix or the second to restore the converted geometry. The bridge, traffic and sky patches remain in place.

```powershell
py "Patches\Fixes\patch_sf_geometry.py" "C:\Games\HyperBowl\Data"
py "Patches\Fixes\patch_sf_geometry.py" "C:\Games\HyperBowl\Data" original
```

### Bridge

The widescreen bridge extension requires the three-piece bridge. To return to the single mesh, undo the extension first. Keep bridge_layout.zlib beside the mesh script. The mesh script checks the bridge before writing and refuses a restore while the extension is active.

```powershell
py "Patches\Widescreen Enhancements\patch_sf_bridge.py" "C:\Games\HyperBowl\Data" original
py "Patches\Fixes\patch_sf_bridge_mesh.py" "C:\Games\HyperBowl\Data" original
```

To reapply, run the mesh fix first. Stop if it reports an error.

```powershell
py "Patches\Fixes\patch_sf_bridge_mesh.py" "C:\Games\HyperBowl\Data"
py "Patches\Widescreen Enhancements\patch_sf_bridge.py" "C:\Games\HyperBowl\Data"
```

More details regarding the SF Bridge Mesh issue:
The relevant initialization routines are:

| Plus | Arcade | Buffer |
| `0x4467B0` | `0x447DB0` | Transformed coordinates |
| `0x4467D0` | `0x447DE0` | Projected coordinates |
| `0x4467F0` | `0x447E10` | Rendering workspace |

The unsplit bridge exceeds the allocated coordinate buffers by 249 vertices. To fix without splitting the bridge mesh we'd need to increase the renderer capacity to match Arcade. A more fundamental engine improvement, but it requires relocating the buffers and updating their references throughout the executable. Simply changing the allocation counts would overwrite adjacent data.
