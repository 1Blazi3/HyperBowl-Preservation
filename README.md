# HyperBowl build tools

Start with **Build.cmd** or run `py builder_gui.py` for the graphical builder. Build into a new folder so the game, settings DLL, configuration and banner mesh stay together.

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

A default build contains 277 files. The six files at the top level are the game EXE, BowlSettings.dll, DDraw.dll, D3DImm.dll, HyperBowl.ini and dgVoodoo.conf. Data contains 203 base files and 68 additional Tokyo traffic animations. First launch uses the native resolution. The settings DLL handles later display changes.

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

The links identify third-party sources. The builder reads local files only. The two tested Arcade ISOs contain identical copies of all 244 Data files, including the 81 used here. Their setup and autorun files, licence and Arcade executables differ. Either image produces the same game.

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
| Builder/sounds.py | Decodes Arcade audio and adds the missing sound records and scene declarations. |
| Optional/SettingsDLL/hud_projection.h | Shifts HUD meshes using the live projection. The stock timer is preserved. |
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
