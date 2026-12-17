# Console for REAPER

Console is a dockable mixer for REAPER with six analog-console-style panels,
managed channel and bus effects, native track menus, routing, sends, and master
metering. Built by Ehrin Anthony / Shadow Studios.

**Current release: 6.48 · Windows x64 · MIT license**

[Download the latest release](https://github.com/ehrinanthony/Console/releases/latest)


- Knob and fader drags apply before each redraw. Console reuses fonts across strips.
- Selecting a track centers it in the scrolling area when space allows. The master and pinned strips stay fixed. Manual scrolling remains available until the next selection.
- The audio effects are unchanged from the original 6.47 release.

## Configuration Import

The release also includes **Console-6.48-Cross-Platform.ReaperConfigZip** with the
latest scripts, effects, artwork and optional theme. Import it using REAPER’s
configuration import. Native extensions are supplied separately by the Windows installer.

## Install

1. Download **Console-6.48-Windows-x64.zip** from Releases and extract the entire ZIP.
2. Close REAPER. Double-click **Install Console.cmd**. It verifies the package,
   backs up replaced files, and copies Console into your normal REAPER resource folder.
3. Open REAPER. Choose **Actions > Show Action List > New Action > Load ReaScript**.
   Load `Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua` from REAPER's resource folder.
4. Run the **Console** action. Assign a shortcut if desired. Running it again closes it.

For portable REAPER, run PowerShell:

```powershell
."Install Console.ps1" -ResourcePath "D:\PortableREAPER"
```

REAPER's **Options > Show REAPER Resource Path** identifies the correct folder.
The installer preserves projects, preferences, keyboard assignments, and your active theme.
The bundled theme is optional. See [installation details](docs/INSTALL.md).

## Modes and controls

The top buttons are **4000, 80, 610, 2448, A-Range, ISA**.

- Click a top mode button to set every channel and the master to that mode.
  Clicking the already-selected button also resets mixed channel modes.
- Right-click a channel and choose **Mode** to change only its effects and panel.
- Stop playback before changing modes. Inactive managed effects retain their
  settings for recall; instruments and unrelated effects stay in place.
- Right-click a channel for REAPER's native track commands and the **Bus** option.
- Right-click empty space for docking, zoom, routing, and utility commands.
- Double-click a knob or fader to restore its default; double-click its value
  to type a setting. Enter applies it and Escape cancels it.
- Left-click **Plugins** to open the FX chain; right-click it to bypass/restore it.

**80 mode now processes audio**, including gain, color, EQ, high-pass filtering,
and bus compression.

- 4000 channels combine compressor/gate and EQ in one JSFX. **EQ Pre** in the
  **Gain/Dyn** view puts EQ before dynamics; off keeps EQ after dynamics.
- 80, 2448/API, A-Range and ISA use separate input/gain and filter effects.
- Bus order is **saturation/gain → filters → compressor → EQ**.
- After upgrading, open Console while stopped to migrate managed tracks.
  Existing settings and parameter envelopes migrate; bypass states and later
  manual FX moves are preserved. Automatic track migrations have Undo steps.
  Save the project normally when you want to retain the updated chains.

Models are software approximations. Their names describe the intended style
and do not imply manufacturer endorsement.

The 4000 input saturation stage defaults off; its Gain/In controls opt into it.
See the [processing history](Package/Processing%20Notes.md) for engineering details.

## Project layout

| Folder | Contents |
| --- | --- |
| `Package/` | Complete installable Lua, JSFX, artwork, extensions and optional theme |
| `native-menu/` | Windows native track-menu extension source and build script |
| `tests/` | Automated host-mocked and native Win32 regression checks |
| `research/` | Engineering source, circuit models, DSP generators and artwork tools |
| `tools/` | Release packaging and validation scripts |
| `docs/` | Installation, development and project-scope documentation |

The source includes current runtime assets so rebuilding the native DLL is optional.
Downloaded reference manuals, third-party measurement recordings, toolchains,
Python dependencies, portable REAPER installations, personal sessions and old
backup trees are not redistributed. See [project scope](docs/PROJECT-SCOPE.md).

## Develop and test

Python 3.11+ is required for the automated checks:

```powershell
python -m pip install -r requirements-dev.txt
python -X utf8 tools/check.py
python -X utf8 tools/package_release.py
```

The packaging command verifies the installer payload and writes a Windows ZIP,
source ZIP and SHA-256 checksums to `dist/`.
See [development instructions](docs/DEVELOPMENT.md) to rebuild the extension.

## License and credits

Original project contributions are available under the [MIT license](LICENSE).
Bundled third-party components retain their own notices; see
[third-party notices](THIRD_PARTY_NOTICES.md). REAPER itself is not included.
