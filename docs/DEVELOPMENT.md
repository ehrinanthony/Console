# Development

The runtime source of truth is `Package/Scripts/Ehrin Stage Mixer` and
`Package/Effects`. The historical folder name is kept for project compatibility.

## Native menu build

Install Zig from its official distribution and put `zig.exe` on PATH, or pass
`-ZigPath` to `native-menu/build.ps1`. The shipped DLL was compiled with Zig 0.17.1.

```powershell
.\native-menu\build.ps1 -ZigPath "C:\Tools\zig\zig.exe"
```

The script refuses to build while REAPER is running. Close REAPER yourself and
rerun it. It builds the standard DLL in `Package/UserPlugins`; it never substitutes
an alternate executable or terminates the user's application.

## Tests

Install `requirements-dev.txt`, then run `python -X utf8 tools/check.py` from the
repository root. Lua checks execute the actual modules with a mocked REAPER host.
On Windows the native bridge check loads the compiled DLL and exercises actual
Win32 menu objects. These tests do not replace listening tests or a live REAPER
session; live audio and window behavior should also be checked before release.

## Release

Run `python -X utf8 tools/package_release.py`. This refreshes the Lua installer
file list and SHA-256 manifest, runs validation, creates the installable ZIP and
source ZIP, and writes checksums in `dist`. Runtime DSP and the compiled DLL are
packaged unchanged. No app or executable is rebuilt by this command.

## Research and artwork

`research/` preserves authored generators, prototypes and circuit-model source.
Many are historical experiments requiring external fixtures, installed Windows
fonts, KiCad/ngspice, or additional Python packages. They are not part of CI and
should be reviewed before execution. The release uses the checked-in final JSFX
and packed PNG assets; old generators can overwrite them with experimental versions.
`build_theme.py` uses the checked-in original theme plus `native-mixer.walter`.

## Processing layout regression checks (6.45)

`tests/eq_pre_layout_check.py` is included in the standard release checks.
`research/build_processing_layout.py` regenerates the combined channel processor
and split stages from the frozen authored JSFX under
`research/processing-layout-baseline`. Close REAPER before regenerating DSP.
The existing `build_mode80.py` is historical; run the layout generator afterward
if rebuilding that earlier Mode 80 implementation.

For numerical split-stage checks, install NumPy, SciPy and llvmlite, set
`CONSOLE_ZIG` to your Zig executable, then run
`python -X utf8 tests/processing_split_audio.py`.
Native tests use a disposable REAPER resource folder and generated audio only.
The published validation summary is in `tests/validation/6.45.json`.
