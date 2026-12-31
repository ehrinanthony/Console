# Console Tape Native 1.0.0

The full native distribution includes ConsoleFX and ConsoleTape together on Windows x64, macOS universal and Linux x64. Use the platform installer. See native-platform/README.md in the source tree for build dependencies and tests. The individual installation instructions below apply to Windows.

Use the Console 7.0 distribution with the Project Tape Engine menu.
With REAPER closed, copy ConsoleTape.clap to %LOCALAPPDATA%\Programs\Common\CLAP.
Create the folder if needed. Start REAPER and look for Console Tape Native
in the FX browser. Keep the JSFX installed for older projects.

## Using it

* With the plug-in available, new projects use native Tape. An existing
  JSFX reel stays on JSFX until you explicitly change it.
* Save a project copy and stop playback. Click the machine name on the
  Tape master. Under Project Tape Engine select Native C++. Use JSFX to
  switch back before moving to a machine without this plug-in.
* Enable Bleed and uncheck Stereo Bleed Only. Start with A800 Studio Full
  and a 512 or 1024 sample mixing buffer. Make latency changes while stopped.
* The switch converts ordinary top-level track Tape inserts in one undo
  step. It copies Tape settings, reel assignments, pin mappings, bypass,
  wet level and Delta. Automated, modulated, offline, outdated or duplicate
  instances can block conversion. Custom host settings such as aliases,
  shortcuts or external links to a replaced FX GUID may need reassignment.
  Containers, master FX, take FX and input FX are outside this conversion.

## Limits

Each track processes its own tape head and publishes a pre-bleed signal.
Only adjacent physical slots on the same reel and bank exchange audio.
Keep the same engine, sample rate and processing context across a reel.
Console disables anticipative processing on participating tracks. Shared
playback adds one maximum host block to the base seven samples of Studio
latency. Physical mode also has its own motion delay. No audio thread waits
for another. Missing, late or ambiguous neighbors contribute silence.

The in-process exchange supports up to 192 simultaneously activated Tape
instances across projects and host blocks up to 8192 frames. Keep duplicate
copies of a project from playing simultaneously because copies retain
the same reel IDs. Separate processes cannot exchange Bleed. Check an
offline bounce against playback if using unusual routing, oversampling
or a different render block size. The tests covered real-time Dummy Audio
playback, not ASIO hardware or offline bounces.

## Reproducing the build and tests from the source tree

From Console-GitHub with REAPER closed, place free-audio/clap tag 1.2.6
(commit 69a69252fdd6ac1d06e246d9a04c0a89d9607a17) in .cache/clap-sdk.
Use Python 3 and Zig 0.14.1. Run ./native-tape/build.ps1 -ZigPath zig
to extract profiles from the JSFX and build dist/ConsoleTape.clap.
The CLAP headers and Console license notices accompany the binary.

Run python tests/native_tape_audio.py with NumPy and the repository WDL
test harness .cache/returns_eel.dll. Add --benchmark for an isolated
512-frame A800 stereo Full comparison. This times each host wrapper and
the DSP, with no neighbor, excluding the JSFX @block handler. It does
not measure total REAPER CPU.

The following PowerShell tests require the dedicated portable Dummy Audio
installation in %LOCALAPPDATA%\Console-REAPER-Test, an empty startup project
and the current Console_Tape.jsfx in Effects\Ehrin. They use the installed
CLAP when available. Verify that it matches the build before testing.

    ./native-tape/run.ps1 -Script scan
    ./native-tape/run.ps1 -Script migrate
    ./native-tape/buffer-test.ps1 -Frames 512

Run migration at the default 1024 frames. The stress test uses 31 A800s,
9 gain stages, 10 EQs and 8 gates on synthetic signals. Each buffer test
runs two Full passes and one Economy pass at seven seconds each. The
monitor checks a silent neighbor for missing blocks after warmup and a
second neighbor for regeneration. Long intervals are master-clock gaps
above 1.5 block periods, sampled over the latest 1,000 blocks after startup.
A timing warning is not proof of an audible dropout.
