# Console for REAPER

Console is a dockable mixer for REAPER with ten processing modes, 737 input, bus and master strips,
managed channel and bus effects, native track menus, routing, sends, and master
metering. Built by Ehrin Anthony / Shadow Studios.

**Current release: 7.0 · Native CLAP build targets and optional JSFX edition · MIT license**

[Download the latest release](https://github.com/ehrinanthony/Console/releases/latest)


- Knob and fader drags apply before each redraw. Console reuses fonts across strips.
- Selecting a track centers it in the scrolling area when space allows. The master and pinned strips stay fixed. Manual scrolling remains available until the next selection.
- Custom replaces Ehrin. Right-click Saturation (Sat.), Filters, Compressor or EQ while stopped to select a module or No Module. Custom inputs and buses support 26 dynamics processors, including [nine linked stereo models](docs/Custom-Dynamics.md). All preamps compensate drive automatically.

## Choose an edition

The [native build workflow](.github/workflows/native.yml) builds one C++ source tree for Windows x64, macOS universal (Intel and Apple Silicon) and Linux x64 (X11 or XWayland). Each native package includes Tape with adjacent-track Bleed. See [native build and test instructions](native-platform/README.md). Build artifacts are separate from published releases.

- **Windows x64** installs 88 native processors and Console Tape with shared Bleed.
  After verification the installer deletes the 89 earlier Console JSFX without
  backing them up. Save a copy first if you need them for old projects.
- **macOS and Linux native** use the full Console scripts, both CLAPs and the portable menus. Run `bash "Install Console.sh"` after extraction.
- **Cross-platform JSFX fallback** uses 88 JSFX processors including Silky and Vintage Exciter.
  It omits the shared Tape deck, even when native plugins are installed.
  Each edition uses the same action path. Use separate REAPER resource folders
  if you want to keep both available. Projects do not convert automatically.

## Configuration Import

The release also includes **Console-7.0-Cross-Platform.ReaperConfigZip** with the
latest scripts, effects, artwork and optional theme. Import it using REAPER’s
configuration import with ReaScripts selected. On Windows x64, launch Console,
choose **Yes** to install the bundled native menu extension, then restart REAPER.
Choose **No** to keep the portable menu or **Cancel** to decide on the next launch.
On macOS and Linux the portable menu provides all ten modes, Bus on regular
tracks, and **Track Menu** for REAPER commands. The Windows installer also
supplies js_ReaScriptAPI separately.

## Install

1. Download **Console-7.0-Windows-x64.zip** from Releases and extract the entire ZIP.
2. Close REAPER. Double-click **Install Console.cmd**. It verifies the package,
   installs the scripts, extensions and optional theme, and copies both CLAP files
   to `%LOCALAPPDATA%\Programs\Common\CLAP`.
3. Open REAPER. Choose **Actions > Show Action List > New Action > Load ReaScript**.
   Load `Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua` from REAPER's resource folder.
4. Run the **Console** action. Assign a shortcut if desired. Running it again closes it.

For portable REAPER, run PowerShell:

```powershell
& ".\Install Console.ps1" -ResourcePath "D:\PortableREAPER"
```

REAPER's **Options > Show REAPER Resource Path** identifies the correct folder.
The installer preserves projects, preferences, keyboard assignments, and your active theme.
The bundled theme is optional. See [installation details](docs/INSTALL.md).

## Custom processing and floating editors

Choose Clipper in Saturation, Stereo Width or Mid/Side in Filters, and
5-Band Comp or True Peak Limit in Compressor. Click the stereo scope,
multiband graph or limiter meter to open that instance in REAPER.
Module titles do not open editors. For modules without graphs, use
the track's FX chain. Click the full-width graph at the top of the 7-Band EQ
to open its spectrum and seven draggable points. Hold Shift for fine knob
adjustments or double-click a knob to restore its default.

In 5-Band Comp, drag crossover lines to change the bands and drag the
points to adjust thresholds. Solo and Bypass apply to the selected band.
True Peak Limit uses its own stereo detector and reports its latency to
REAPER (5 ms plus 32 samples). Target is a loudness reference. Use Threshold
to adjust drive and Ceiling to set the output limit.

Open Transformer Saturation, Sine Kick, De-Esser, DrumVerb, Duck Delay,
ADT or Dark Reverb in the REAPER FX chain for the full editor. Drag the
threshold line in DrumVerb or Duck Delay. In ADT, drag a voice point
to change pan and delay, or select a voice to adjust its knobs.
Double-clicking Pan or Delay restores that voice's own default.

## Effect returns in Custom

Choose Effect from the track menu, then right-click the effect section.
All four returns are fully wet. Send audio from a source track and use the
return fader for the overall level. Keep some headroom for summed signals.

- **Reverb → DrumVerb** (coral). This uses the original four-line Ambience
  engine at its drum scale, including early reflections and modulated diffusion.
  Drag the threshold across the input history or use Input Threshold. The gate
  controls new input only, so tails ring out. Set it to −80 dB to disable gating.
- **Delay → Duck Delay** (gold). Select a note division. Sync follows project
  tempo. With Sync off, double-click the BPM value to set a manual tempo.
  Input above Threshold mutes the return while feedback continues. Hold and
  Release set when and how quickly the repeats become audible again. The gold
  trace shows return gain. The detector hears the signal sent to this return.
- **Modulation → ADT** (indigo). Use buttons 1–4 to select a voice, or drag
  its point horizontally for pan and vertically for delay. The lower In button
  toggles that voice. Motion and Level are independent. Rate is shared.
- **Reverb → Roominator** starts with Mic Distance at 5.66 ft, Room Size at 30 ft
  and Tone at 50%. The Console module sets Room Level to 100% and Self Destruct
  to On. A standalone JSFX insert starts at 24% with Self Destruct Off.
  Room Size controls the room dimensions in feet.
- **Reverb → Dark Reverb** (black knobs). The eight-line DarkRoom network has a
  darker decay than DrumVerb. Set Decay, Pre-Delay, Damping and Diffusion.
  The upper graph illustrates the decay envelope.

## Custom channel processors

Stop playback and right-click the relevant section in Custom to select a module.
On a Bus, Effect or Sub-Master, right-click the compact EQ graph to choose
ReaEQ or 7-Band Parametric EQ. Sub-Masters default to 7-Band EQ. Other buses and effects default to ReaEQ. Click the graph to open the selected
editor. The purple dots mark enabled bands. Effect tracks retain the Pre switch.

Right-click the upper-right Saturation section on a Sub-Master to choose
Exciter / Big Bottom (default), Silky, Transformer Saturation, Color, Vintage Exciter or No Module.
Click Exciter or Big Bottom to change pages. On switches the displayed bank and the rightmost In
switches the entire processor. Other modules use In for the whole processor.
No Module leaves the slot empty. Selecting a processor again recalls its settings and bypass state.

Color starts at 0 dB Drive and 0 dB Output with Auto Gain on. Auto Gain
subtracts the Drive setting from the output gain. The compact Saturation strip shows
Drive alone. Open Color in the FX chain for Output and Auto Gain. The Sub-Master strip
exposes all three controls. Vintage Exciter offers Input, Mix and Output.
Heavy switches from Normal to the phase-shaped return.

- **Saturation → Transformer Saturation** (copper). Click Tone to switch to Drive.
  Low and High color their respective frequency ranges. Harm adds full-band harmonics,
  and Z-Drive adds a clipping stage. All four start neutral.
- **Filters → Sine Kick** (blue). Set frequency, trigger threshold and level.
  Click the waveform name to cycle through Sine, Square, Sawtooth and Triangle.
  Click Sine Kick for Hold, Release and Audition. In the plugin window,
  Source is on by default. Turn it off to hear only the generated tone
  while the input still triggers it. Audition sustains the tone
  until switched off. Leave headroom for the added tone. With SC engaged the
  filter output feeds the dynamics detector. Exciter's Big Bottom still shapes
  the existing bass and remains available separately.
- **EQ → Smooth** (mint). Set Threshold and Amount between Low and High.
  Click the reduction graph to open the editor. Drag the band edges or use
  the frequency knobs. The full editor defaults to Stereo and also offers Mid
  and Side. Click the resolution button in the module or full editor to cycle
  through Drums (1024), Guitar (2048), Vocal (4096, default) and
  Master (8192). Only the FFT size changes.
  Solo Band isolates the band. Solo Removal auditions what Smooth removes.
  Smooth reports 8,192 samples of delay (about 171 ms at 48 kHz) at every FFT size.
- **Compressor → Transient Shaper** (amber). Punch adjusts attacks and Sustain
  adjusts tails. Both start at zero. Click the illustrative envelope graph to
  open the editor. Grey shows the input and amber shows the shaped envelope.
- **Compressor → De-Esser** (teal). Choose the frequency, threshold and maximum
  reduction in dB. Solo Removal monitors the difference. Turn it off to hear
  the processed signal. The same controls are available in Effect → Compressor.
- **EQ → 7-Band Parametric EQ** (purple). Select a numbered band to edit
  frequency, gain, Q and bypass. Click the filter type to cycle through Bell,
  High Pass, Low Pass, Low Shelf, High Shelf and Notch. The graph marks the selected
  enabled band in yellow. Spectrum defaults to On in the full editor. Pass filters
  and Notch ignore gain. Output trims the whole EQ.

## Modes and controls

The mode buttons include **Custom, 610, 737, 1073, 2448, 4000, A-Range, Abbey, ATB, ISA**.

- The mode bar changes all tracks and the Master regardless of selection.
  New tracks inherit the highlighted project mode.
- Right-click a channel and choose **Narrow Fader** to switch its width.
  The setting follows the track across mode changes and is saved in the project.
  Inputs, buses, effects and the master can each use either width.
  The stereo LEDs show track peaks on the same 24 steps as the regular meters.
- Right-click a selected channel to apply **Mode**, **Narrow Fader** or **Bus** to the selection.
  Bus sets eligible strips to the same state. Fixed Sub-Masters keep their role.
  Right-click an unselected track to change just that track.
- Choosing a Custom module or **No Module** affects only selected Custom
  strips with that slot. Other modes stay unchanged.
- Stop playback before changing modes. The outgoing Console effects are bypassed.
  Instruments and other plugins keep their existing states.
- **737** loads gain, high pass, compression, EQ and output on inputs and buses.
  The master stays clean.
  The independent model starts in Line mode with the compressor and flat EQ on.
  Click the VU meter to switch between gain reduction and output level. Open
  **Plugins** for Mic, High Gain, Pad, Phase, Stereo Link, Fast Attack and Output.
  Continuous JSFX controls use 0–10 knob positions. The response is an approximation,
  particularly during transients, heavy drive and combined settings.
- Click **Clean** at the upper right of the mode bar while stopped to remove other
  Console families from each track. 737 tracks retain their 737 modules. Review
  the count before confirming. Removed effects lose their settings and automation.
  Clean works one track at a time. Cancel stops further removals. Use Undo once per cleaned track.
- Right-click a channel for REAPER's native track commands and the **Bus** option.
- Double-click a knob or fader to restore its default; double-click its value
  to type a setting. Enter applies it and Escape cancels it.
- Left-click **Plugins** to open the FX chain. Right-click to disable or enable
  the chain. The button stays lit while the chain is enabled, even if every
  plugin is individually bypassed. Toggling the chain preserves those settings.

All ten modes use one library of 73 Custom JSFX. Presets create their own instances
of the same files offered in Custom. Each mode keeps its own settings.
The library replaces the old channel and bus effects without project migration.
Projects referencing removed effects need their chains rebuilt.

| Mode | Input and bus signal path | Bus-only processor |
| --- | --- | --- |
| 610 | 610 → 610-A | 176 before EQ |
| 737 | 737 gain → high pass → compressor → EQ → output | |
| 1073 | 1073 gain → high pass → 1073 EQ | 2254 before EQ |
| 2448 | 2448 gain → 550 with A/B selector | 2500 before EQ |
| 4000 | Jensen → filters → 4000 dynamics → EQ | G-Bus replaces dynamics |
| A-Range | A-Range gain → filters → EQ | 9146 before EQ |
| Abbey | Abbey gain → filters → compressor → EQ | |
| ATB | ATB gain → ATB EQ with 80 Hz high pass | 1176 before EQ |
| ISA | ISA gain → filters → ISA 110 | 130 before EQ |

**EQ Pre** moves the EQ ahead of compression on the 737 and 4000 channel.
On a 4000 channel open **Gain/Dyn** and select **Filter SC** to feed the high
and low pass filters to the compressor detector. Program audio and the gate
remain full-band. With **EQ Pre** engaged the detector receives the EQ output.
Console reserves a stereo pair above the existing track channels on first use
and reuses it across Brown, Black and Pink. It leaves the extra channels in
place after disengaging the switch. G-Bus and Custom routing stay independent.

Use the Console controls for linked 737 settings and routing. Custom slots are
independent. In both Custom and 2448, **BP** on the 550A engages the 50 Hz to
15 kHz band pass. Switching to 550B bypasses it and keeps the 550A setting
for recall. Use the HPF switch on ATB EQ for the 80 Hz cut.
Abbey Gain runs from 0 to +12 dB of drive. A linked stereo level correction
compensates for the drive and saturation loss. Zero drive is transparent.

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

## Custom Track Layouts

### 3-Band Splitter

Stop playback and select just the source track. Right-click its name, choose **Effect**, switch to **Custom** and right-click the effect panel to select **3-Band Splitter**. Console links a single existing LOSER splitter or inserts REAPER's stock JS effect. It enables at least six channels and keeps the main send setting. Check the main send if you only want the three routed tracks to play.

Drag a band’s destination to another channel to move that send. **Shift + Drag** adds a destination. **Alt + Click** a destination to remove just that send. Click a destination to open REAPER routing. The panel follows stereo post-FX track sends. New sends are pre-fader, post-FX, at unity gain with MIDI disabled. Existing send automation is protected. Use REAPER routing for automation and other send types.

### Channel Layouts

Custom inputs have Saturation and Filters. A Bus keeps the single-width strip, selectable EQ graph, compressor, EQ and fader. Name a track exactly `Sub-Master` in Custom for the double-width layout. Renaming it restores its underlying input or Bus layout. Console synchronizes processing while playback is stopped.

Press Pre beside a standard Custom EQ's In button to exchange its position with its compressor. Other inserts keep their positions.

The Custom Sub-Master processes the left column first. Its defaults are 7-Band EQ → LA-2A → BAX EQ → Mid/Side → Silky → SMC 2BM. The right column continues with Exciter / Big Bottom → Pul-Q → Compactor. In the small Saturation slot beside Mid/Side, Silky's red knob controls high texture and its blue knob controls low texture.

Cleanup removes effects from unused modes and unselected Custom modules. A selected module stays even when bypassed. Removed instances lose their settings and automation. Use REAPER Undo once per cleaned track.

## Compactor

Select Compactor in a Custom compressor slot. Raise Low from 0 to +48 dB for upward compression. Pull High down from 0 to -48 dB for 4:1 compression with automatic makeup. Limit sets the linked stereo sample-peak ceiling from 0 to -48 dBFS. The three meters show boost, cut before makeup, and limiting. Both compressors use automatic timing. Boost fades out near silence. The limiter reports 3 ms of lookahead to REAPER, rounded up to a whole sample.
