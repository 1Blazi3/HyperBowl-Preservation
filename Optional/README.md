# Optional tools

The main build uses the precompiled settings DLL. Nothing in this folder is needed to produce or play the game.

Run these examples from the tools root.

- `py Optional/compare_release.py HyperBowl HyperBowl-Portable.zip` compares every relative filename and byte with a portable release. Run before launching the game, as playing or changing settings can alter files. An exit code of 1 means differences were found.
- `py Optional/package_tools.py MyBuildTools.zip` creates a new tools archive from the builder, patches and developer files. Choose a new name. The archive excludes installer media, game outputs and compiler intermediates.

## Release check

Both interfaces use the same build.py, source checks and patch scripts. The standalone EXE contains a snapshot. Rebuild it and the tools ZIP from the same source folder after changing the builder, runtime files or patch defaults. Then run this from the extracted tools folder, adjusting the paths.

```powershell
py Optional/check_parity.py "..\HyperBowl Builder.exe" "D:\Plus" "D:\Hyperbowl Arcade Edition CD-ROM.iso" "D:\dgVoodoo2_87_8.zip" --portable "D:\HyperBowl-Portable.zip"
```

The check runs the Python entry point used by Build.cmd and the standalone EXE with identical inputs, compares all output paths and bytes, and removes both temporary game folders. Omit `--portable` when intentionally changing the game output. Both sources must be available simultaneously.

## Standalone builder

`py Optional/package_gui.py` packages the GUI and current patch defaults as HyperBowl Builder.exe in the folder above the source kit. Use a 64-bit Windows Python with Tk and PyInstaller installed. Previous builds used Python 3.14 and PyInstaller 6.22.3. Run `py -m pip install pyinstaller` in your development environment if needed. Repackage after changing a patch to use the new defaults in the standalone EXE. The end user needs no Python installation.

## SettingsDLL

Only use these files to work on the native extension. Run `SettingsDLL/build_menu.cmd` from this folder with Visual Studio 2022 Build Tools and the x86 C++ toolchain installed. The script uses the default installation path. A successful compile creates BowlSettings.dll here. Copy it to Builder/Runtime to include your changes in future builds. Recompilation may change the DLL bytes.

| File | Purpose |
| --- | --- |
| build_menu.cmd | Selects the 32-bit compiler and builds the DLL. |
| BowlSettings.cpp | Implements the pause menu, callbacks and settings control. |
| game_config.h | Loads and saves the game's INI settings. |
| display_outputs.h | Enumerates monitors and supported display modes. |
| graphics_quality.h | Applies graphics quality options. |
| window_mode.h | Handles fullscreen, window focus and cursor behaviour. |
| loading_layout.h | Positions loading artwork and progress elements. |
| texture_clamp.h | Prevents selected textures from wrapping across edges. |
| live_switch.h | Applies display changes at runtime. |
| LiveRanges.h | Lists executable fields belonging to the live display profile. |
| profile_math.h | Computes resolution-dependent values. |
| profile_seeds.h | Provides the reference values for profile calculations. |
| hud_projection.h | Anchors the live HUD to the active play area and applies the optional width limit. |
| speed_meter.h | Combines the Arcade Ball Speed panels and masks and displays the selected sensitivity during play. |
| player_banner.h | Adjusts the banner ends and player name when the width limit is active. |
