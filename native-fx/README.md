# Console FX Native 1.1.0

The full native distribution includes ConsoleFX and ConsoleTape together on Windows x64, macOS universal and Linux x64. Use the platform installer. See native-platform/README.md in the source tree for build dependencies and tests. The individual installation instructions below apply to Windows.

ConsoleFX.clap contains 88 processors in one binary. The separate native
Console Tape engine handles the shared tape reels. The smaller Silky
processor is included here. Host and third-party plug-ins stay as installed.

## Windows installation and use

1. Install Console 7.0 with the Project FX Engine menu.
2. With REAPER closed, copy ConsoleFX.clap to %LOCALAPPDATA%\Programs\Common\CLAP.
3. Open REAPER and check for Console Native effects in the FX browser.
4. Start a fresh project. Console uses native processors by default.
5. Install ConsoleTape.clap separately for the native shared Tape engine.

The 78 custom editors embed the original drawing programs and artwork.
WDL runs the display on the UI thread while the window is visible. Audio
processing stays in C++. Ten effects and Console Tape use host controls.
The host toolbar, preset handling and automation belong to REAPER.

With both engines installed, stop playback and choose Project FX Engine
in a Custom module menu to switch eligible inserts. Tape has its own menu.
Native-only setups hide these switches. Restoring old sessions requires
the archived Effects/Ehrin folder. The Windows and Lua installers respect
a Console Archives/native-only.txt marker under the REAPER resource path.
Importing the cross-platform configuration directly can reinstall JSFX.

## Scope

Console copies control values, names, wet level, Delta, stereo mappings,
Console detector pair settings, bypass and order. Replacements get new FX
GUIDs. Check custom mappings, sends, other plug-ins linked to those GUIDs,
and host options such as oversampling. Offline, automated, modulated,
monitor-routed and parallel inserts may stay on the original engine.
Conversion does not traverse containers, take effects or input FX.
Keep both members of a 4000 stereo link in the same engine and process.
Native 4000 has one auxiliary stereo bus. Use JSFX for simultaneous separate
monitor and key pairs. The 901 II spectrum uses hidden CLAP meter outputs.
The native return processors include the existing room, hall and plate
impulse responses in double precision. See the included attribution files.

## Tests and build for developers

From Console-GitHub with REAPER closed, use Zig 0.14.1, Python 3, NumPy
with stb_truetype.h in .cache/stb, Cockos WDL in .cache/fxwdl/WDL and CLAP 1.2.6 headers at .cache/clap-sdk/include. Run the following.

    ./native-fx/build.ps1 -ZigPath zig
    python native-fx/sync.py
    python native-fx/manifest.py
    python native-fx/editor_check.py
    python native-fx/check.py
    python native-fx/priority.py
    python native-fx/bench.py
    python native-fx/package.py

The generator consumes only the project's known JSFX DSP subset. Avoid
using it with arbitrary source. It generates C++ under .cache/fxgen.
The audio tests need .cache/returns_eel.dll from tests/effect_returns_audio.py.
The timing harness compares the two DSP paths and Python host wrappers,
excluding actual REAPER scheduling, hardware and the mixer interface.
The 4000 link and 901 II spectrum use native adapters, tested in REAPER.

Host tests require the dedicated Console-REAPER-Test portable installation,
Dummy Audio, the current JSFX and the ConsoleNativeTest probes from
native-tape/stress.ps1. Keep the portable startup project empty.

    ./native-fx/run.ps1 -Script scan
    ./native-fx/run.ps1 -Script migrate
    ./native-fx/run.ps1 -Script routing
    ./native-fx/buffer-test.ps1 -Frames 512
    ./native-fx/buffer-test.ps1 -Frames 1024

Stress runs use 31 native Tape instances with shared Bleed, 27 gain, EQ
and gate instances, two linked 4000 processors, a 901 II analyzer and
Roominator, G Bus and True Peak Limit on the master. The middle pass opens all three master editors. The master monitor
measures intervals over 1.5 block periods after warmup. This is a scheduling
probe, not an ASIO dropout counter.
