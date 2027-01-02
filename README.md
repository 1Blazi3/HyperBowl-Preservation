# HyperBowl build tools

Start with **Build.cmd** or run `py builder_gui.py` for the graphical builder. Build into a new folder so the game, settings DLL, configuration and banner mesh stay together.

### Special Mentions

| Name | Contribution | Links |
| --- | --- | --- |
| Lucas C | For starting the preservation of the Arcade Edition & their Plus! Patch. | [Website](https://lucasc.me/post/hyperbowl-arcade-edition-windows-11-patch) |
| Raymond F | For unpacking the EXE and removing the broken DRM. | [GitHub](https://github.com/Raymonf/HyperBowl-unpacked) |
| Dege | For creating dgVoodoo2, helping the game look and run better on modern Windows systems and resolutions. | [Website](https://dege.fw.hu/) / [GitHub](https://github.com/dege-diosg/dgVoodoo2) |
| Technicat | For helping keep the game alive on modern platforms and mobile devices with their licensed Unity port. | [itch.io](https://technicat.itch.io/hyperbowl) |
| Interestor | For creating what looks to be the perfect track ball if someone wants to try a home re-creation of the Arcade machine. | [note.com](https://note.com/murasaki/n/n084d1443cad1?hl=en) |
## Fixes and enhancements

TLDR: Imports all lanes from the Arcade Edition into the Plus Edition, retaining the interactive lane selection screen. Various fixes & enhancements are applied to fix original bugs & to make the game work/look better on modern displays.

Every build applies graphics fixes followed by widescreen enhancements. See the [graphics patch guide](Patches/README.md) for default values, adjustment options and the order to undo patches safely.

### Fixes

| Lane | What changes |
| --- | --- |
| Attract mode | Shuffles all six lanes each cycle and keeps at least two other lanes between repeats. Each lane shuffles its own recordings and plays every take before repeating one. Includes 23 Arcade and two Plus recordings. Each replay ends three seconds after the first pin starts falling. Tokyo demos synchronise the extended map routes to the recorded traffic timing. |
| All lanes | Restores the Arcade Edition GUTTER and OUT OF TIME animations and adjusts them for taller and wider aspect ratios. |
| Classic | Stabilises the large pillars, stone posts, alcove shadows and scrolling water. |
| San Francisco | Splits the bridge into three meshes so each fits within the Plus renderer's vertex limit. |
| San Francisco | Keeps both sky ship formations moving past the bridge so they no longer stop and appear as black dots. |
| San Francisco | Adds fill lighting to the trucks that appeared too dark on the bridge. |
| San Francisco | Corrects mapping on crossroad texture & fixes flickering shadows on some paths/walls |
| Tokyo | Corrects the lead carriage rotation, maintains carriage spacing and hides both trains on their return runs. |
| Tokyo | Stabilises bridge, tunnel and metro shadows, corrects crossings and shop windows, and keeps vehicle shadows on the bridge deck. |
| High Seas | Stabilises wall and stair shadows, levels both top steps with the deck and moves the right island to 80% of its original distance to prevent cloud clipping. |
| Lobby | Corrects piston textures, divider visibility, wall shadows, ceiling trim and grid mapping. |
| Pins of Rome | Closes the grass gap, corrects fire pillars and shadows, levels paving, aligns the dip walls and softens the lighting transition at the doorway. |

Game timing:
The default **Classic** clock advances 10.60 game seconds in 10 real seconds. It matches the original pace at 60 game updates per second and keeps that pace at higher update rates. For a one-to-one clock, tick **Use real-time game clock** in the builder or append `--clock realtime` to the build command. Use `--clock original` for the unmodified, update-dependent clock.
The clock affects gameplay as well as the countdown. Pause handling and the 50 ms limit per update still apply. To change an existing build, see [Game clock](Patches/README.md#game-clock).

### Widescreen enhancements

| Area | What changes |
| --- | --- |
| San Francisco | Makes the background around the arrows on both gutter signs transparent. |
| San Francisco | Extends both ends of the bridge and the traffic routes that cross it. |
| San Francisco | Widens and raises the sky backdrop. |
| Tokyo | Extends the sky, haze, water, waterfront lights and skyline. |
| Tokyo | Extends the buildings at all three crossroads, adds windows and shopfronts to blank walls and aligns the elevated bridge and its six vehicle routes with the shop wall at the last crossing. |
| Tokyo | Extends 34 street and bridge routes. Traffic generates 68 animations at 2x or 102 at 3x. |
| Pins of Rome | Expands the sky and cloud coverage and extends the aqueduct for 32:9. Both ends curve into the grass banks. |
| Yosemite | Extends butterfly flights behind the forest backdrop. Paired butterflies keep the original crossing rhythm as they leave and re-enter the lane. |
| Classic | Extends the rear brick walls and roof trim. |
| Scoreboard | Extends the post-roll side bars to the screen edges up to 32:9 while keeping the panel and animation in place. |
| Screen transitions | Triples the reach of the aperture blades and adjusts their texture coordinates to prevent flickering on the extended sections. |
| Text animations | Extends BOWL, STRIKE and SPARE vertically. GUTTER enters from above and exits below the screen at 9:21. OUT OF TIME slides in from the left and exits to the right at 32:9. |
| Trophy backdrop | Enlarges the disc behind the trophy to 1.5 times its original radius. |

### Lobby audio

Each door plays its lane’s Arcade selection ambience as you roll towards it. The builder mixes five previews automatically and leaves Yosemite’s original sound in place. The recordings used during gameplay stay unchanged.

| Lane | What you hear |
| --- | --- |
| High Seas | Creaking ship timbers and seagulls. |
| Yosemite | The original forest ambience on its own. |
| Classic | Space ambience with a rolling ball and pin impacts. |
| Pins of Rome | The original ambience with a gentle treble boost to bring out the trickling water. |
| San Francisco | City ambience and a cable car. |
| Tokyo | A bus pulling away, a horn, passing cars and the monorail. |

### Mouse sensitivity

Press **Left** or **Right** during play to adjust mouse sensitivity. The Arcade Ball Speed meter appears for two seconds. The game saves your choice as `MouseSensitivity` under `[Input]` in `HyperBowl.ini`.

**Normal** is the dot at level 4 and matches the original Plus mouse response and swipe limit. Both scale together as you change levels.

| Meter level | Speed relative to Normal |
| --- | --- |
| 1 (Slow), 2, 3 | 50%, 66.67%, 83.33% |
| 4 (Normal) | 100% |
| 5, 6, 7, 8, 9 | 125%, 150%, 175%, 200%, 250% |
| 10 (Hyper) | 300% |

### General graphics settings and fixes

Open **Display Settings** from the pause menu. The widescreen patches target displays up to 32:9. Several patches let you extend the scenery further using the options in the [graphics patch guide](Patches/README.md).

| Setting | Options |
| --- | --- |
| Aspect ratio and resolution | Startup tries your saved resolution, then the selected monitor’s native resolution, then 1920×1080 and finally 800×600. It skips unavailable modes and keeps your saved choice. |
| Window mode | Choose Borderless (default), Fullscreen (exclusive) or Windowed. **Alt+Enter** toggles between Windowed and the last fullscreen choice. |
| Display | Choose a monitor and apply the setting, then restart HyperBowl to switch displays in any window mode. Default selects the primary monitor. |
| Layout | **Full play area** removes the borders by default. Choose **Original frame** at 4:3 or **Fitted borders** on wider displays. |
| HUD width | The HUD follows the edges of the play area as the resolution changes. Choose **16:9 max** under **Graphics options** to bring it closer to the centre on ultrawide displays. |
| Graphics quality | Under **Graphics options**, select up to 8x anti-aliasing and 16x anisotropic filtering. |

Other display fixes include the following.

- **Loading screen** preserves the artwork's proportions and keeps the lane preview aligned with its cutout.
- **Player banner** hides the unused portrait, finishes the exposed left end of the banner and adjusts the name position when the HUD moves inwards.
- **Fitted borders** cover a thin gap along the top of the 3D view without stretching the side panels.
- **Pause menu** releases the pointer in all three display modes. Hover to select and click to activate. Click the left or right half of a settings row to cycle values, then click the Apply or Back prompt. Middle-click applies settings and right-click goes back. Click Graphics Options directly to open it.
- **Borderless and Windowed** release the mouse when you pause or switch applications and stay visible on focus loss. Mouse confinement resumes during active play. Exclusive fullscreen minimises on focus loss.
- **Title screen** restores the transition sound when you click to start and keeps the opening animation when returning from demo playback.

### Transparent texture edges

Some transparent textures showed a dark line where the opposite edge wrapped into view. The game now clamps only the affected direction on each of these textures.

| Lane | Texture | Clamped edges |
| --- | --- | --- |
| San Francisco | Lamp post (street light) | Left and right |
| Tokyo | Pedestrians (`tt_person_a`, `tt_girl_front`, `tt_boy_front`) | Top and bottom |
| Lobby | Ceiling wires | Top and bottom |
| Pins of Rome | Central Roman statue | Top and bottom |
| Pins of Rome | Fire animation (all six frames) | Top and bottom |
| High Seas | Lighthouse | Top and bottom |
| Yosemite | Butterfly wings | All four edges |

Edit `[TextureClamps]` at the bottom of `HyperBowl.ini` beside the game EXE. Restart the game to load changes. To change the defaults for future builds, edit `Builder/Runtime/HyperBowl.ini` instead.

```ini
Tokyo tt_person_a = 64x128  ca24c8bb  V
```

The label is for readability. The DLL matches the dimensions and eight-digit FNV-1a fingerprint of the base RGBA pixels. Use `U` for left and right, `V` for top and bottom or `UV` for both. Put `;` at the start of a line to disable it. Keep one entry per texture. A missing or empty section disables these overrides.

To list candidate entries for a lane, run the following from the tools folder. Copy only the affected texture's line and choose the axis that shows the seam. The helper prints `V` by default and does not edit the game.

```powershell
py Optional/texture_clamps.py "C:\Games\HyperBowl\Data\level6.dat"
```

The **HyperBowl title logo** had a similar seam. The builder makes the leftmost and rightmost pixel columns transparent at six texture sizes, from 256 x 256 down to 8 x 8. This fixes the logo without changing how the game wraps it.

## Graphical builder

Use **File** for a ZIP, ISO or the Arcade download installer. Use **Folder / disc** for an installed game, a mounted image or the root of an optical drive. With one drive, insert Plus first and select the same drive root in both fields. Wait for the prompt before switching to Arcade. The builder checks the required game files on discs. ISO files selected directly also need to match a tested ISO checksum.

Browse for an output parent folder, then check the full path shown in the box. You can type a different game folder name. The destination must be new. Select **Build game**, then **Open game folder** when the build finishes.

For a scripted run of the graphical builder, pass `--build` followed by the same four paths as the Python command below. This mode needs both sources available at once. Exit codes are 0 for success, 1 for build failure and 2 for invalid arguments. Build errors go to HyperBowl-build-*.log in the Windows temporary folder.

## Build from editable sources

1. Extract this whole tools ZIP into a writable folder. Use Windows 10 or 11 with Python 3.10 or later. No additional Python packages or compiler are needed.
2. Have your Plus edition, Arcade edition and original `dgVoodoo2_87_8.zip` ready. You can put the wrapper ZIP next to `Build.cmd` to skip its prompt.
3. Double-click **Build.cmd**. Drag each requested file or folder into the window and press Enter. Supply Plus first, then Arcade.
4. Press Enter for a new `HyperBowl` folder beside the builder or enter a different new folder. Pick a location outside either source game. The builder will leave an existing output folder alone.
5. Run **Hyperbowl.exe** in the finished folder. Copy the whole folder to move it. Python is needed only for building or adjusting patches.

A default build contains 315 files. The six files at the top level are the game EXE, BowlSettings.dll, DDraw.dll, D3DImm.dll, HyperBowl.ini and dgVoodoo.conf. Data contains 241 base files and 68 additional Tokyo traffic animations. First launch uses the native resolution in borderless fullscreen. The settings DLL handles mouse sensitivity and display changes.

## Choose one source per edition

| Edition | Accepted input |
| --- | --- |
| Plus | Installed game folder containing Hyperbowl.exe and Data, or its Data folder with the EXE beside it |
| Plus | [Microsoft Plus XP (Patched).zip](https://lucasc.me/post/microsoft-plus-patched-installers) uses `PLUS!/Games/HyperBowl` |
| Plus | [Microsoft Plus! For Windows XP.iso](https://archive.org/download/microsoft-plus-for-collection/Microsoft%20Plus%21%20For%20Windows%20XP.iso) uses `Games/HyperBowl` |
| Plus | [Microsoft Plus SuperPack CD 1](https://archive.org/download/plus-superpack-for-windows-xp/microsoft-plus-superpack-for-windows-xp-cd1.iso) uses `Games/HyperBowl` |
| Arcade | Installed Arcade game folder or its Data folder |
| Arcade | [Hyperbowl Arcade Edition CD-ROM.iso](https://archive.org/download/hyperbowl-arcade-edition/Hyperbowl%20Arcade%20Edition%20CD-ROM.iso) uses `HyperSrc/Data` |
| Arcade | [Hyperbowl CD.iso](https://archive.org/download/hyperbowl_20190626/Hyperbowl%20CD.iso) uses `program files/HyperSrc/Data` |
| Arcade | [HyperSetup-111d.exe](https://archive.org/download/hyper-setup-111d/HyperSetup-111d.exe) uses the embedded cabinet |
| Arcade | [HyperBowlArcadeEdition.zip](https://technicat.itch.io/hyperbowl) is listed as **HyperBowl Arcade Edition CD** and uses `hypercd/HyperDist/Data` |


You can also choose the disc root of either edition. It never runs an installer or the Arcade game. The Arcade ZIP contains all required files as supplied. Skip UpdateCD.exe and hb-sp2fix.exe. Neither is a complete Arcade source. The Plus executable is required because it forms the base of the finished game.
The ISO and download options check the exact tested revisions before extracting with Windows tar.exe or expand.exe. For a differently mastered disc, try the game folder on the mounted disc. The same game file checks apply. If a check fails, confirm the edition and use clean source files. Temporary extraction happens alongside the output and is cleaned up automatically.

## Command line

From the tools folder, supply four paths in order. The output path names the game folder itself.

```powershell
py build.py "D:\Media\Microsoft Plus XP (Patched).zip" "D:\Media\HyperSetup-111d.exe" "D:\Media\dgVoodoo2_87_8.zip" "D:\Games\HyperBowl"
```

Both interfaces run the same build code. After changing the source kit, rebuild the EXE and [check both outputs](Optional/README.md#release-check) before publishing.

## File guide

| File | Purpose |
| --- | --- |
| builder_gui.py | Windows graphical interface. Run with Python and Tk to use the editable patches. |
| Build.cmd | Starts the interactive Windows builder and keeps the result visible. |
| build.py | Reads paths, stages a new build, installs the wrapper, guards the title logo edges, runs the patches and publishes the game. |
| Builder/sources.py | Finds installed files, reads ZIPs, extracts known ISOs and reconstructs the download cabinet. Checks required inputs. |
| Builder/manifest.json | Lists exact source and converted files, checksums and ordered Plus executable edits. |
| Builder/executable.py | Checks the executable at each edit stage, applies the display settings and calls the settings linker. |
| Builder/link_settings.py | Connects the settings DLL, window controls, texture fixes, title sound and wipes to the game. |
| Builder/convert_assets.py | Coordinates the four Arcade lane conversions, camera files and sound merge. |
| Builder/geometry.py | Reads meshes and compressed records and translates Arcade geometry to Plus format. |
| Builder/lane_scenes.py | Adapts scene references, sound IDs and camera paths. |
| Builder/banner.py | Prepares the mirrored end of the player banner. |
| Builder/lobby_sounds.py | Mixes five door previews from the merged sound bank and assigns them to the lobby. |
| Builder/sounds.py | Decodes Arcade audio and adds the missing sound records and scene declarations. |
| Builder/layouts/arcade_level3.zlib | High Seas conversion map. |
| Builder/layouts/arcade_level4.zlib | San Francisco conversion map. |
| Builder/layouts/arcade_level5.zlib | Yosemite conversion map. |
| Builder/layouts/arcade_level6.zlib | Tokyo conversion map. |
| Patches/Fixes/bridge_layout.zlib | Reversible bridge mesh layout used by the mesh fix. |
| Builder/Runtime/BowlSettings.dll | Compiled in-game settings and display extension. |
| Builder/Runtime/HyperBowl.ini | Default display configuration and ordered mode list. |
| Builder/Runtime/dgVoodoo.conf | Portable graphics wrapper settings. The two wrapper DLLs come from your wrapper ZIP. |

See [Patches/README.md](Patches/README.md) for the fixes and enhancements and [Optional/README.md](Optional/README.md) for developer tools. You can omit Optional entirely when building.

## Licence

The [MIT licence](LICENSE) covers the original code and documentation in these build tools, including the [builder](Builder/README.md), graphics patches and settings extension.

HyperBowl, Microsoft Plus!, dgVoodoo and other third-party material remain subject to their respective terms. This licence grants no rights to redistribute game executables, assets, installation media or third-party components, including those in a finished build.
