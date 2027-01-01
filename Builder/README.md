# Builder files

Start with [Build.cmd](../Build.cmd) or follow the [build instructions](../README.md). Both interfaces use [build.py](../build.py) to assemble the game in a temporary folder and run the [graphics patches](../Patches/README.md) before moving the finished game into place.

## Build and verification

| File | Purpose |
| --- | --- |
| `sources.py` | Locates the game files in folders, on discs or inside ZIPs, ISOs and the Arcade installer. Extracts the required files without running the installer. |
| `manifest.json` | Lists the 203 base Data files, where each comes from and its expected SHA-256 checksum. Also records the ordered edits to the Plus executable and the checksum after each stage. |
| `executable.py` | Checks the original Plus executable, applies the lane and display edits in order, verifies each stage and calls `link_settings.py`. |
| `link_settings.py` | Connects the game to `BowlSettings.dll` for the live HUD, loading screens, window controls and texture fixes. |

## Game data

| File | Purpose |
| --- | --- |
| `convert_assets.py` | Checks the source files, coordinates the sound and lane conversions, pads each level to its expected size and verifies the converted files against the manifest. |
| `geometry.py` | Uses the matching layout map to read Arcade meshes, materials and animation records and write them in Plus format. |
| `lane_scenes.py` | Updates scene references and sound IDs for High Seas, Yosemite and San Francisco. Converts the Yosemite and San Francisco flythrough cameras for Plus. |
| `sounds.py` | Decodes Arcade audio, adds 70 missing sound IDs to the Plus `common.dat` and updates `v5-commonscenes.enc` to match. |
| `banner.py` | Mirrors the right end of the player name banner in `common.dat` to finish the left edge exposed on wider screens. |

## Lane layouts

The number in each compressed map matches the **Arcade input**. Use the **Plus output** column to find the converted lane in the finished game's Data folder.

| Lane | Layout map | Arcade input | Plus output |
| --- | --- | --- | --- |
| High Seas | `layouts/arcade_level3.zlib` | `level3.dat` | `level1.dat` |
| Yosemite | `layouts/arcade_level5.zlib` | `level5.dat` | `level2.dat` |
| San Francisco | `layouts/arcade_level4.zlib` | `level4.dat` | `level5.dat` |
| Tokyo | `layouts/arcade_level6.zlib` | `level6.dat` | `level6.dat` |

Classic and Pins of Rome keep their Plus slots, 3 and 4. Tokyo keeps its Arcade slot, but its geometry still needs conversion. The builder copies Tokyo's scene, animations and textures directly from Arcade before applying the graphics patches.

After converting San Francisco, the builder runs [patch_sf_geometry.py](../Patches/Fixes/patch_sf_geometry.py) on `level5.dat` to fix street and building shadows, crossroads textures and hillside visibility. It runs after the truck lighting fix and before widescreen enhancements.

## Runtime files

The builder copies these three files from `Runtime` into the game folder beside `Hyperbowl.exe`.

| File | Purpose |
| --- | --- |
| `Runtime/BowlSettings.dll` | Provides the in-game settings menu and handles display and HUD changes. The [DLL source](../Optional/SettingsDLL/) is included for developers. |
| `Runtime/HyperBowl.ini` | Sets the initial resolution, layout, HUD width, display mode list and per-texture clamp rules. Defaults to native resolution with the game and HUD at full width. |
| `Runtime/dgVoodoo.conf` | Configures the graphics wrapper. The builder takes `DDraw.dll` and `D3DImm.dll` from the supplied dgVoodoo ZIP. |
