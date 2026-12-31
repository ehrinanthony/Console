## Effect returns — Plate, Room and Hall

Space generates a stereo impulse response at the project sample rate. These
are synthetic spaces. No recordings or third-party impulse libraries are needed.
The first 24 paths per side reflect from one or two surfaces of a rectangular
space. Size scales the path differences and Pre-Delay offsets all arrivals.
Two virtual microphone positions give the left and right ears different times.

Independent, repeatable scattering patterns supply the later reflections.
Partitioned convolution keeps the first arrivals on time. High frequencies
fade faster as the modeled paths lengthen. Damping sets the overall brightness.
Decay sets the nominal time for the diffuse energy to fall by 60 dB.

Plate uses a compact space with a fast, dense buildup. Room emphasizes the
first reflections and a quieter, shorter tail. Hall has wider path spacing and
a slower buildup. Width collapses the return to mono at zero. The signal path
is fully wet. No recirculating delay lines are used in these three effects.

## ATB

The Toft ATB input strip sets the shelf selections, mid ranges and 80 Hz
high-pass frequency. ATB and Custom share the filter with a two-pole
Butterworth alignment, independent of EQ In.

[Bo Hansén's account of the LRAB variant](https://groupdiy.com/threads/trident-80-input-transformer.14618/)
describes a Jensen 1:10 transformer, a non-inverting first stage, and a
second inverting stage with split gain. ATB uses the loaded 19.7 dB
transformer gain from the [Jensen JE-115K-E data sheet](https://www.technicalaudio.com/pdf/Jensen_Transformers/JE_RE_JT_Mic_Input_Transformers/Jensen_JE-115K-E_mic_input_xfmr.pdf).
At −18 dBFS sine peak = +4 dBu, the mic path integrates primary voltage
minus nonlinear loss to estimate flux. A fitted odd polynomial models
magnetizing current. The fit targets the published 20 Hz response and
1% distortion levels at 20, 30 and 50 Hz. The two gain sections share
the remaining dB equally and restore polarity. Line skips the transformer.
The modeled amplifier curvature, +24 dBu ceiling, gain division, and
high-frequency loss are engineering estimates. No random noise is added.

The shelves use reciprocal first-order analog responses with half the dB
change at the selected frequency. The midrange stages match analog poles
and center gain with reciprocal boost and cut. The damping law assumes
a complementary gain pot and Q of 1.1 near flat. A new filter bank fades
in over 8 ms. EQ stages are linear. Component tolerances, hysteresis,
interstage loading and EQ overload have not been measured on this desk.

Run tests/atb_audio.py with CONSOLE_ZIG pointing to Zig for the offline
sample tests. The test host translates the shipped JSFX arithmetic to C++.
It does not measure a physical console or reproduce REAPER scheduling.

## Custom processing and floating editors

Choose Clipper in Preamp, Stereo Width or Mid/Side in Filters, and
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
ReaEQ (default) or 7-Band Parametric EQ. Click the graph to open the selected
editor. The purple dots mark enabled bands. Effect tracks retain the Pre switch.

Right-click the upper-right Saturation section on a Sub-Master to choose
Silky (default), Transformer Saturation, Color, Vintage Exciter or No Module.
Click In to bypass or enable the selected processor. No Module leaves the
slot empty. Selecting a processor again recalls its settings and bypass state.

Color starts at 0 dB Drive and 0 dB Output with Auto Gain on. Auto Gain
subtracts the Drive setting from the output gain. The Preamp strip shows
Drive alone. Open Color in the FX chain for Output and Auto Gain. The Sub-Master strip
exposes all three controls. Vintage Exciter offers Input, Mix and Output.
Heavy switches from Normal to the phase-shaped return.

- **Preamp → Transformer Saturation** (copper). Click Tone to switch to Drive.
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

## Console 7.0 shared processing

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

On the 737, **EQ Pre** moves EQ ahead of compression. On 4000 input channels,
**In** places dynamics before the EQ and **Out** places them after it.
**Split** keeps the filters at the input by default. With Split off they follow
the EQ. **SC** takes priority, keeping program audio full-band while both
the gate and compressor respond to the filtered key. Custom keeps its own
detector routing. G-Bus retains its separate controls.

SC reserves a separate detector pair above existing track channels.
On 4000 channels and buses, the dots select Brown, Black and Pink from left to right.
  Brown is the default. Click the lit dot to select UV with all three dots off.
  UV uses the Pink 4000 filters and shares their settings with Pink.
  On buses, In sits beside the three model buttons for every EQ.
  Green Focus doubles HMF gain and quadruples Q. Blue Focus does the same for LMF.

Use the Console controls for linked 737 settings and routing. Custom slots are
independent. In both Custom and 2448, **BP** on the 550A engages the 50 Hz to
15 kHz band pass. Switching to 550B bypasses it and keeps the 550A setting
for recall. Use the HPF switch on ATB EQ for the 80 Hz cut.
Abbey Gain runs from 0 to +12 dB of drive. A linked stereo level correction
compensates for the drive and saturation loss. Zero drive is transparent.

Earlier notes below describe previous versions.

## Mode 1073 DSP Repair — December 5, 2026

Mode 1073 now processes audio instead of passing it through unchanged. The existing
8024 EQ/transformer implementation supplies input gain, color, high/low shelves,
mid EQ and high-pass filtering. The sub-master adds the existing 2254-style
stereo-linked feedback compressor with threshold, ratio, recovery and makeup.
Comp Out bypasses both compression and makeup; output trim remains active.
Parameter numbers, ranges, defaults and effect filenames are preserved.
These are the project's engineering models, not a new hardware-accuracy claim.

Offline tests cover gain, trim, all EQ bands, high-pass, bypass, color, compression,
makeup, stereo linking and extreme controls at 32–192 kHz. Native REAPER loaded
and rendered both processors; +6 dB measured +6.00 dB. Mode recall tests passed.
Historical references to Mode 1073's pending DSP below describe earlier releases.

# Console 6.44 — Per-channel modes

Each track persists its own active mode. The mode switch stages the selected
managed effect family, bypasses other managed families and preserves their settings.
Unrelated effects are preserved. A top-button selection applies the mode to every
track and the master. Channel menus affect only the clicked track.

Mode 1073 now includes active DSP; see the repair notes below. The 4000 Jensen input stage defaults off.

## Historical processing notes

# Console 6.41 - Classic channel and bus strips

Double-click a knob or fader to restore its default. Double-click its value to type a setting, then press Enter to apply or Escape to cancel.

Stop transport and choose 610, 2448, A-Range or ISA from Console's Mode menu. Each input controls its family's EQ. A track designated Bus also gets the matching compressor above the EQ controls. Use A/B on the 2448 EQ to select three or four bands. Mode changes keep the inactive processors and their settings for recall. New tracks acquire the current family while transport is stopped and Console is open.

# Console 6.7 - Regular Channel Order

UI-only: Trim/Color below input Gain, EQ and HP shifted down. No changes
to parameter mappings or audio processors. The fixed Sub-Master/folder
bank now applies in both 1073 and 4000, preserving REAPER track order.

# Console 6.6 - 1073 Alignment

UI-only correction: smaller compressor knobs and shared utility-row
positions. Native alignment checks pass at 1280x800, 1920x1080 and
2560x1440; visual inspection confirms label clearance. DSP unchanged.

# Console 6.5 - 1073 Placement Update

UI-only: record controls below channel peak meters, full-width Sub-Master
GR meter, separate Gain/Trim row, and Master Routing above Plugins/Sends.
Native checks cover button bounds, trim clearance and routing order at
three sizes. All audio processor files are unchanged.

# Console 6.4 - 1073 Controls And Layout

Exposes the existing Sub-Master input-gain parameter, rearranges EQ into
a two-column grid, and replaces its level knob with a normal track fader.
Knob reset and inline value editing use existing control/undo handling.
Typed physical values map to the nearest available stepped setting.
Native checks cover numeric entry, frequency/ratio/recovery parsing,
matching fader travel, EQ grid alignment, and controls at three sizes.
4000 rendering and DSP files remain unchanged.

# Console 6.3 - Layout Update

UI only. 1073 gains matching bottom names, larger fader caps and a fixed
Sub-Master/folder bank. Both modes share window controls including Close.
4000 strip rendering and all DSP files remain identical to 6.2.

# Console 6.2 — Scaling And Readability

UI-only update: dynamic strip/fader height, cached 4x knob rendering,
readable EQ values, Pan clearance, and an upper-right close button in 1073.
All audio effect files remain identical to 6.1. Native control checks cover
1280x800, 1920x1080 and 2560x1440, including resize-back and close dispatch.

# Console 6.1 — Startup And UI Correction

The 4000 channel and Sub-Master JSFX load their immutable detector lookup
from `console_detector_table.txt` rather than compiling 12,000 numeric
literals for every effect instance. Values and their order are identical to
6.0; circuit equations, parameter mappings and processing quality are unchanged.
The data file is part of the verified installation payload. If absent or
incomplete, the effect displays a reinstall message and passes audio through.

The processors also report their settling tails and avoid running the audio
path on initial digital silence. Control smoothing still advances; once any
input arrives, normal processing continues, including gaps and release tails.
No global REAPER audio preferences or template files were changed.

Validation: the installed template contains 163 tracks and 324 Console FX.
An isolated fixture containing all those enabled Console FX loaded in 65.02
seconds and remained responsive. Its 177 other plugins were excluded from
that loading measurement. Four baseline/fixed renders (Brown, Black, bus
compressor, and filters) were sample-for-sample identical, including initial
silence, signal onset, a silent gap, resumption and a rendered tail. All 12,000
lookup values were independently checked against the previous source.
Native control bounds/mode-switch tests passed; the revised 1073 layout was
visually inspected in REAPER. Mode 1073 DSP remains deferred.

1073 has textured panels, three-dimensional controls, explicit frequency-ring
pointers, a record button clear of the panel boundary, 24% longer fader throw,
and one analog meter design shared by GR and LUFS. Static panel texture is
cached to avoid regenerating noise every frame.

# Console 6.0 — Processing Status

Mode 1073 is an interface and mode-management release. Its JSFX provide stable
parameter storage and transparent audio pass-through, with no EQ, filtering,
input coloration, gain processing or compression. Gain reduction is zero.
These processors are labeled DSP Pending in REAPER. No claim of Neve circuit
emulation is made. The 4000 processors below are unchanged from version 5.8.

Native REAPER checks cover switching in both directions, parameter/bypass
preservation, duplicate avoidance, duplicated tracks, cancellation and injected
creation-failure rollback, unrelated FX preservation, project serialization,
control bounds at three resolutions, concentric control targets, matching
fader geometry and the native Mode submenu. Testing used isolated projects.

# Ehrin Stage Mixer 5.8 â€” Processing Notes

December 3, 2026. The EQs and filters now solve the original component networks.
The bus compressor uses a nonlinear feedback detector and coupled timing
network, replacing the earlier generic knee and ballistics. The mixer layout
and established control positions are retained.

This is a circuit-derived emulation with measured validation, not a certified
clone of an individual SSL console. Numerical implementation accuracy and
agreement with physical hardware are different quantities, reported separately.

## Version 5.8 Meter Display

The shared channel/Sub-Master/Master level bars use green, yellow and red
segments, transitioning at approximately -12 and -3 dBFS. Momentary and
Short-Term loudness use two vertically stacked cream faces with dark curved
scales and a red upper arc, inspired by the supplied SSL console VU photo.
They continue to display absolute LUFS, not VU: the dial spans -48 to 0 LUFS,
and the red arc spans -9 to 0. Numeric readouts preserve values beyond that
visual range. Integrated, Peak (dBTP) and Reset remain available below.

The static face is supersampled and cached once for both dials. Needles use
80 ms visual interpolation and are clipped inside the frame. This does not
change the loudness analysis windows, post-master-fader measurement position,
peak computation or any audio DSP. All effects and the mixer backend retain
their version 5.7 bytes. The production drawing was previewed in isolated
REAPER with fixed test levels spanning green/yellow/red and different LUFS
values for the two needles.

## Version 5.7 Brown/Black Low-CPU Processing

Auto quality now runs the Brown and Black circuit poles/zeros at the host sample
rate, with a 97-tap correction that matches both magnitude and phase to the same
analog component networks. The correction is rebuilt from the current knob
positions, including shelf/Bell states; it is not a fixed preset or static EQ.
This replaces ordinary-channel oversampling at sample rates of 44.1 kHz and
above. It uses the existing console_eq.jsfx file and parameter contract, so
mixer knobs, EQ In, model switching, reset/inline edits, and saved automation
continue to address the same parameters. No ReaEQ controller or additional FX
instance is required. Brown remains the default and switching models retains
normalized knob positions. Selected-track relative adjustments are retained.

The 960 native coefficient captures cover 160 endpoint/random Brown/Black
settings at 44.1, 48, 88.2, 96, 176.4 and 192 kHz. All poles were stable, every
case used the intended SOS/FIR path, and comparison to an independent direct
AC circuit solve over 20 Hz–20 kHz stayed within
0.002808 dB and 0.044959 degrees.
Thirty-two paired, padded stereo impulse renders in REAPER at 44.1/48 kHz
stayed within 0.006907 dB and 0.069727 degrees of the version 5.6
processor. These are numerical circuit/reference comparisons, not new physical
hardware measurements or a guarantee for every possible continuous setting.

Rapid frequency/gain/Q, Bell, Brown/Black and EQ-In switching was rendered in
REAPER. Outputs were finite, the silent right channel remained exactly silent,
and peak amplitude was 4.43% above the old processor in this deliberately severe
transition fixture; RMS ratios were 1.00001 and 1.00192. Thus the static response
is closely matched, while transient behavior during abrupt changes is not
bit-identical. Native mixer-backend checks covered every knob type, model
position preservation, grouped relative gain, grouped EQ In and preservation
of an existing automation envelope. Gain tests allow the declared slider-step
quantization (0.015/0.018 dB per normalized gain step).

Eight active Black/Warmth EQs were compared in six alternating-order 20-second
playback phases, excluding the first four seconds of each phase. Median REAPER
process CPU load fell from 2.2789 to 0.8151 CPU-core equivalents:
**64.2% lower CPU with phase correction enabled**. The actual Dummy Audio device
rate was 44.1 kHz with 1024-sample blocks; the project requested 48 kHz but the device
reported 44.1 kHz, so this result is explicitly a 44.1 kHz playback comparison.
This full-control custom processor is a different implementation from the
prior fixed-preset ReaEQ experiment. The CPU result is not an ASIO underrun test
or a certification of a particular active-track limit.

Auto Brown/Black reports 48 samples of latency (1 ms at 48 kHz; about 1.09 ms at
44.1 kHz). REAPER compensates this fixed delay during mixing. Explicit manual
quality settings and Auto below 44.1 kHz retain the previous processing path.
Ten paired native compatibility renders, covering both models at manual
1x/2x/4x/8x, low-rate Auto and the legacy Pink path, matched bit for bit.
The separate Sub-Master and filter JSFX are byte-for-byte unchanged from 5.6.
Existing manual or host-oversampling choices are preserved; select Auto and
host oversampling Off for the new low-CPU path.

Reproduction: research/efficient_eq.py is applied by build_production_dsp.py.
research/dynamic-eq contains the raw native results and analysis JSON; the
analyze_dynamic_* scripts verify them. The release DSP matches the tested
candidate apart from its description/version comments. Previous package and
installed payload files are backed up before replacement. No user project or
template is automatically saved, migrated, or rewritten.

## Original EQ And Filter Circuits

Brown follows [82E02](https://www.ka-electronics.com/images/SSL/ssl_82E02.pdf).
Black follows [82E242](https://www.ka-electronics.com/images/SSL/ssl_82E242.pdf) and its
[engineering changes](https://www.ka-electronics.com/images/SSL/ssl_82E242_eco.pdf).
Pink follows 82E292, drawing T82292.71, in the
[4000G service manual](https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/SSL-4000G-Console-Service-Manual-v1_1.pdf).
Factory trim targets follow the
[SSL 611 calibration procedure](https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/SSL/611-I_O-Module-Calibration.pdf).

The models include gain-pot loading, E-series band interaction, compensation
capacitors, shelf/bell switching, and Pink shelf overshoot/undershoot. Pink's
original switched capacitors implement HMF Ã—3 and LMF Ã·3. Those labels are
nominal; the measured frequency ratios need not be exactly three.

Filters use the original networks: Brown's two-pole HP, Black/Pink's three-pole
HP, and their low-pass networks. Endpoints remain Out. Black's HP corner trimmer
uses a nominal Butterworth alignment because its exact factory corner target
was not established. Small output-resistor loading interactions are omitted.

Readouts represent nominal panel positions. Actual frequency, bandwidth, and
gain depend on the circuit and other settings. The Q pot's exact taper is not
fully established; a reverse audio taper preserves its endpoints and useful
travel. Switching Brown/Black retains normalized positions and changes the
circuit. Saved v4.1 positions survive, but their sound can change with this update.

Version 5.1 adds a 49-tap correction for the remaining digital conversion error.
Its magnitude and phase target comes from the same original analog networks,
not from fitting another plugin. The target is bounded above the audible band;
an unsuitable numerical result falls back to a delayed identity. The correction
is active at internal rates of at least 88.2 kHz. Lower-rate manual quality
choices retain the uncorrected circuit response. A structured QR conversion
and cached rate-dependent calculations reduce coefficient-update cost without
changing the circuit equations.

## Bus Compressor

The production model follows the console's
[82E26 detector](https://www.ka-electronics.com/images/SSL/ssl_82E26.pdf),
[82E27 timing network](https://www.ka-electronics.com/images/SSL/ssl_82E27.pdf), and
G-revision changes in the service manual. It includes separate stereo rectifier
branches, diode conduction, ratio-dependent feedback and threshold, separate
manual-release capacitors, and coupled two-capacitor Auto release. It does not
substitute a generic soft knee or weighted fast/slow envelope blend.

Original [DBX 202 service data](https://audiocircuit.dk/downloads/dbx/DBX-202-vca-sm.pdf)
provides the console 202X's 832-ohm control input. Production retains console
control loading/filtering rather than using the different 202C or later
replacement values. Compressor then Pink EQ remain inside one movable FX,
with independent In switches. Other effects can go before or after that pair.

Threshold 0 uses a chosen digital reference of approximately âˆ’18 dBFS at 4:1.
Ratio changes the onset of compression as the circuit dictates. Attack/release
labels are switch markings, not simple exponential time constants. Threshold,
Make-Up and bypass are smoothed. EQ changes crossfade over 20 ms; this is not a
physical simulation of a moving potentiometer.

## Physical Hardware Reference And Limits

Measurements are from Benjamin R. Thompson and Michael C. Heilemann,
*Evaluating Dynamic Range Compressor Models Using Control-Voltage Measurements:
an Approach and Dataset* (2026): [paper](https://arxiv.org/abs/2606.18573),
[dataset DOI](https://doi.org/10.60593/ur.d.31892026),
[files](https://huggingface.co/datasets/bthomp23/SSL_bus_compressor_control_voltage_dataset).
The CC BY 4.0 dataset measures a serviced 1991 SSL Logic FX G384. Its sidechain
uses DBX 2151 VCAs. Validation uses that revision's control sensitivity and
filtering; production deliberately uses console 202X loading. These are not
direct measurements of a 4000 console.

Three designated ramps calibrate shared level/tracking constants. Designated
manual decays and one Auto decay calibrate effective capacitor values. Applying
those timing values to the console is an explicit extrapolation. Reserved
bursts/music were not used for fitting. Alignment is estimated from hardware
audio/CV pairs, not by minimizing model error.

No arbitrary audio saturation, noise, hum, or random variation is added. EQ
opamps are ideal linear devices. NE5534/LF351 datasheet sensitivity studies did
not justify adding an unverified nonlinear approximation. The compressor's 14 V
detector source limit is an explicit headroom approximation, not a measured
overload characteristic. Audio-path VCA distortion, extreme overload, component
aging, and temperature dependence remain unmodeled. Fast onset and modulation
distortion are the main compressor limitations.

## Processing Quality And CPU

The native FX window exposes **Processing Quality: Auto, 1x, 2x, 4x, 8x**.
Auto targets at least 176.4 kHz internally for EQ/filters and 352.8 kHz for the
Sub-Master, capped at 8x. At 44.1/48 kHz this is 4x EQ/filters and 8x Sub-Master.
The standalone G-Bus module uses a lower Auto target of 88.2 kHz (2x at
44.1/48 kHz). Select 8x explicitly to restore the previous rate at 44.1/48 kHz.
Higher project rates need fewer stages. Use 8x on an ordinary EQ for the closest
high-frequency match; 1x/2x trade accuracy for lower CPU.

The processors use internal linear-phase FIR resampling. Leave REAPER's separate
per-instance oversampling Off for the intended response. New instances are set
this way. Existing manual choices are preserved.

Filters add 0/64/80/84 project samples at 1x/2x/4x/8x. EQ and Sub-Master add
24/88/104/108 samples, including the correction's fixed 24-sample delay. REAPER
receives correct delay compensation, including internal bypass. At 48 kHz,
Auto EQ adds 2.17 ms and Auto Sub-Master adds 2.25 ms; their separate Filters
effect adds another 1.67 ms. Change quality with transport stopped to avoid
changing state/latency during audio. Bypass ripple is below 0.0021 dB in tested
cases; compensation places the impulse back at its original sample.

On this PC, a 30-second stereo 48 kHz render took about 3.9â€“4.1 seconds for an
ordinary EQ at 4x, and 11.1 seconds for Pink plus compressor at 8x. These are
single-instance offline benchmarks, not a guarantee of real-time track capacity.
During rapid knob automation, complete coefficient updates had medians around
1.7 ms for Brown/Black and 0.87 ms for Pink, with 95th percentiles around 2.2 ms
and 1.18 ms respectively. Occasional longer scheduling times occurred. Very
small live-monitoring buffers can therefore be sensitive to simultaneous EQ
changes; lower manual quality choices reduce processing cost. No hardware-driver
dropout or listening-session guarantee is inferred from offline tests.

## Validation Results

Native tests used isolated REAPER resources and Dummy Audio, with no studio
outputs. References use independent AC nodal analysis, SPICE, and a separate
nonlinear solver. No commercial plugin is treated as original-hardware truth.

| Check | Result And Scope |
|---|---|
| EQ circuit transcription | 120 Brown/Black and 120 Pink SPICE comparisons; magnitude disagreement below 0.000029 dB |
| Filter transcription | 21 SPICE comparisons; disagreement below 0.000022 dB |
| EQ coefficient stability | 240 endpoint/random cases; stable, with no fallback needed in the final sweep; guarded fallbacks remain available |
| Native EQ vs independent corrected reference | 18 renders; maximum magnitude discrepancy 0.0000021 dB |
| Complete path vs analog EQ | Six plotted 44.1 kHz settings: at most 0.0053 dB over 20 Hzâ€“20 kHz, using Brown/Black 4x and Pink 8x |
| Wider corrected EQ parameter sweep | At 44.1 kHz project rate: at most 0.053 dB / 0.353 degrees at 2x, 0.0152 dB / 0.118 degrees at 4x, and 0.0038 dB / 0.026 degrees at 8x among swept settings; not whole-control-space bounds |
| Complete filter path | 36 renders at 44.1/48 kHz; passband analog error at most 0.050 dB; stopband relative error reaches 0.741 dB at 20 kHz with a 3 kHz LP cutoff |
| Compressor implementation | Six complete native 48 kHz/8x renders match the independent solver within 1.52eâˆ’8 sample amplitude, about float-output precision |
| Static hardware calibration | 0.105 dB RMS on three designated ramps; training error |
| Reserved hardware bursts | 99 tests; active-window RMS error at most 0.354 dB after fixed hardware-only alignment |
| Complete hardware switch grid | 270 bursts: all 90 combinations at 10 ms, 100 ms and 1 s; maximum active-window RMS error 0.354 dB after the explicit metadata correction below; includes calibration examples |
| Brief fast-attack difference | Full-grid maximum 3.254 dB at 0.1 ms / 10:1 / 1.2 s; the earlier 99 reserved bursts reached 2.30 dB |
| Reserved stereo music | 18 tests, approximately 0.090â€“0.398 dB RMS gain-reduction error; maximum sample error 2.982 dB in the additional fast 10:1 cases |
| Rate and delay compensation | 27 final EQ/Sub-Master cases, 32â€“384 kHz; correct Auto factors, native correction coefficients, and sample-aligned bypass output; filters passed their earlier unchanged-DSP checks |
| Stress behavior | Finite overload/stereo/silence/bypass output; no right-channel leakage under left-only EQ automation |
| Project compatibility | Genuine v4.1 parameters, automation, GUIDs, bypass, routing, volume/pan, stereo input and record-arm survive reload |
| Mixer regression | Conversion/Undo, independent bypass, Pink lock, Brown/Black positions, Rec, stereo meters, knob reset/edit, Escape and Ctrl+M pass |

The wider sweep includes extreme settings. The tighter six-setting figure is
not a bound for every knob combination. Higher quality reduces high-frequency
analog error. Tiny implementation errors mean the code matches the equations,
not that hardware is accurate to those decimal places.

The additional nine fast 10:1 music checks used the same first/middle/last clip
selection, with no additional fitting. Their RMS errors were 0.140â€“0.197 dB,
but brief errors reached 2.982 dB. Errors above 1 dB occupied at most 0.055% of
a clip, with a longest continuous run of 3.81 ms. This is a measured limitation,
not a claim that the differences are inaudible. The earlier one-second tone
outlier exceeded 1 dB for approximately 0.18 ms.

The full grid exposed one published metadata inconsistency: p059 is labeled
0.6 s release but lists 270 kohm instead of the schematic's 560 kohm. The measured
decay independently agrees with the other 0.6 s captures. Using the original
metadata gives 1.396 dB active-window RMS error; the schematic-derived correction
gives 0.155 dB. Both results and the untouched source metadata are retained.
No plugin parameter was fitted to remove this outlier.

Independent MLS and audio/CV timing checks show residual capture phase matters
at very fast onset. Accounting for measured per-capture audio delay reduces the
worst inspected case to about 2.58 dB, but does not eliminate it. The conservative
shared-delay result remains reported above. An 8x-to-128x numerical
convergence check found at most 0.013 dB difference for the production console
model in the tested fast-onset traces; integration resolution alone does not
explain the hardware discrepancy.

Additional MLS checks establish idle/baseline behavior only: the supplied MLS
is below threshold, so it does not validate broadband compression. No blind
listening comparison with an original console or direct EQ hardware null was
performed. [Recycled Audio's published plots](https://recycledaudio.co.uk/wp-content/uploads/2014/02/EQ_information.pdf)
provide qualitative corroboration but insufficient control-position detail for
an exact numerical fit.

## Reproduction And Recovery

The workspace `research` folder retains references, generators, frozen
calibration JSON, manifests, results, and figures. `tests` contains isolated
REAPER fixtures. `research/build_production_dsp.py` regenerates the three JSFX;
`research/build_release.py` creates the matching installer archive and hashes.
The release excludes downloaded music, source PDFs, libraries, and test audio.

Representative final validators: `validate_correction_eq.py`,
`validate_correction_stress.py`, `validate_correction_rates.py`,
`validate_correction_rate_coefficients.py`, `validate_correction_compressor.py`,
`validate_final_switch.py`, `validate_final_lowrate.py`,
`validate_complete_bursts.py`, and `validate_fast_music.py`.
`tests/final_release.lua` runs the final native rendering and compatibility
fixtures. Earlier filter/SPICE and frozen-calibration validators are retained.
Run each corresponding native render fixture first; validators assert expected
case counts. Build generation was checked for identical hashes on repeat runs.

Previous package and installed files are backed up before replacement. The
installation report identifies the backup and hashes. Restoring the previous
Effects and Scripts files with REAPER closed restores the earlier processing.
No user project or template is automatically saved or converted.

## Version 5.5 Loading And Hang Investigation

Windows recorded an AppHangB1/Application Hang for REAPER at 08:08 on December 3, 2026. The 5.4 selected-track EQ enable loop performed every insertion synchronously. Native REAPER measurements showed roughly 2â€“3 seconds for individual new instances, with slower outliers. Issuing 160 insertions without returning to the event loop can therefore cause a long unresponsive period. This is evidence of a loading bottleneck; it does not establish a memory fault or a specific crash exception.

Version 5.5 stages large processing updates one track per UI turn, shows progress, and supports cancellation between native calls. Stop playback before starting a bulk update. Each completed track has an individual Undo step. Tests showed that an Undo block spanning deferred callbacks did not reliably include earlier parameter edits, so each track now begins and ends its Undo block in the same callback. Repeat Undo to revert a completed or cancelled batch. A single native insertion cannot be interrupted by the script and may still take several seconds. First-use bulk knob edits also use staged insertion when processors are missing.

The circuit initializer now runs through one block-level path. Equations, component values, processing quality and latency are unchanged. Twelve EQ/compressor comparisons and fifteen sample-rate/quality-transition comparisons matched the preceding rendered audio bit for bit. Repeated production generation was checked against the exact tested DSP hashes.

An isolated, stopped 160-track project successfully loaded and enabled 160 EQ instances. REAPER was responsive afterward and used approximately 1,140 MB of private memory (including other isolated test tabs). The total test wall time includes deliberate checkpoints and diagnostic pauses; it is not a load-time benchmark. Recent individual insertions in the run took about 2â€“3 seconds. One earlier UI-turn outlier exceeded 12 seconds and recovered. These results do not certify uninterrupted UI response during every native insertion or real-time playback of 160 active processors on this four-core PC.

The earlier 160-track navigation test had used only a few active effects and did not validate mass insertion. That gap is explicitly corrected by the new load test. The user's project and template files were not opened or modified during this investigation.


## Version 5.6 CPU Optimization

The channel EQ uses fixed streaming oversampling paths and fixed scalar DF2T state/coefficient banks. The Sub-Master uses the scalar EQ banks with its existing resampling path, which measured faster than the streaming alternative for that processor. The circuit matrices, SOS coefficients, FIR coefficients, compressor solver, smoothing and crossfades remain unchanged. Parameter identifiers, ranges, automation interfaces, quality selection, latency and mixer controls are preserved. Existing instances use the update when REAPER reloads their JSFX files.

The filters remain byte-for-byte identical to version 5.5. Two attempted filter shortcuts matched static settings but failed the rapid-automation comparison; neither is included. No silence gating, tail truncation, lower oversampling, reduced compressor solver accuracy or bypass-history shortcut is used.

Forty-two paired native renders covered Brown, Black and Pink/Sub-Master processing, 32/44.1/48/96/384 kHz, explicit 1x/2x/4x/8x quality settings, extreme knob positions, EQ/comp bypass changes, rapid control changes, and all six attack positions with release/ratio variations. Every retained comparison had zero sample difference in the rendered float audio. The previous circuit/hardware references therefore remain applicable to these tested cases; this is processing-equivalence evidence, not a new claim that the original hardware is perfectly modeled.

Four alternating-order offline trials per processor at 48 kHz and Auto quality used the same 15-second source. Median render times were Brown 2.276 to 1.478 seconds (35.1% less), Black 2.326 to 1.413 seconds (39.2% less), and Sub-Master 9.106 to 7.503 seconds (17.6% less). Other benchmark effects were bypassed between trials. All 24 timed render outputs also matched their corresponding baseline exactly. These figures include native render overhead and are not a guarantee of a particular track limit in another project.

The production build is regenerated from the original circuit generators plus the reproducible optimization pass. Its bytes are checked against the exact tested candidates, and repeat generation must produce identical hashes. Installation backs up previous payload files and does not save or convert user projects/templates.

A separate real-time test alternated eight active Brown/Black EQ instances between original and optimized DSP for three trials each, at 48 kHz with Auto quality and the isolated Dummy Audio device. The first four seconds of each 20-second phase were excluded. Median REAPER process CPU load fell from 3.519 to 2.402 CPU-core equivalents (31.7% less). Absolute load varied between trials. This is an isolated relative comparison, not an ASIO underrun test or a certification of 160-track playback. The measurement uses OS process CPU counters; the native render comparisons above independently check the output audio.

## 4000 channel dynamics, version 6.12

Regular 4000 channels show one processing panel at a time. Dynamics and EQ change the view independently per channel during the mixer session. DYN IN engages both sections. Ratio at 1 and Range at 0 give unity. The compressor's clockwise endpoint selects limiting. Both detectors see the stereo input and apply a common gain to left and right. The effect is instantiated on first edit. It is inserted before the managed EQ when present, otherwise at the end of the track chain. The bus and master strips retain their own processing.

The model uses SSL's Revision 4 compressor attack rates (3 or 30 ms for 20 dB), soft knee, threshold-linked automatic makeup and logarithmic recovery. Gate opening rates are 100 microseconds for 40 dB or 1.5 ms for 30 dB. Gate and 2:1 expansion have independent threshold, range and release controls. The peak detector is aligned to Console's -18 dBFS nominal level (sine peak). Stereo linking, knee interpolation, automatic makeup law, detector decay and hysteresis magnitudes are engineering approximations. The two knee widths were fitted to the fast and slow 82E10 alignment readings. This stage models dynamics only and adds no noise or saturation.

Sources: SSL 4K E Channel Strip User Guide (Dynamics Section), https://support.solidstatelogic.com/hc/en-gb/articles/14959276554525 ; SSL SL611 I/O Module Daughter Card Alignment, https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/SSL/611-I_O-Module-Calibration.pdf ; UA SSL 4000 E Channel Strip Manual (Expand mode), https://help.uaudio.com/hc/en-us/articles/30847477384212 .

## Abbey • D120

Abbey inputs and buses use Abbey gain, filters, dynamics and EQ in sequence.
The meter reads the input module. Dynamics starts bypassed. The master has
no Abbey processing chain.

### Model and calibration

- The [Abbey Road / Waves guide](https://assets.wavescdn.com/pdf/plugins/tg12345.pdf)
  describes the Mk I microphone EQ and feedback compressor. The model uses a
  50 Hz bass shelf, 5 kHz bell boost and 10 kHz shelf cut. A shelf frequency is
  the half-gain point in dB. Treble Q of 0.78 is an estimate. Group Presence and
  the later Mk II input Presence are excluded.
- The [EMI handbook scan](https://www.atomheartstudio.com/Download/schematics/EMI/EMI%20TG12345%20console.pdf#page=41)
  includes the later AE208 F1 drawing. With ideal buffers, 1 µF coupling caps,
  R1 at 360 Ω, R8 open, C3 at 1 nF, C5 at 2 nF and R9 at 3.9 kΩ, the
  calculated pole pairs are 24.36 Hz (Q 1.524) and 31.44 kHz (Q 0.650).
  The LF resonance raises 30 Hz by about 4 dB even at flat EQ. Real cassette
  trims, transformer loads and component tolerances vary. The digital high
  poles are matched in the z plane with the numerator fitted at up to 18 kHz.
- The model applies gain and smooth asymmetric overload, band limiting,
  linked feedback dynamics, then EQ. The output detector follows the louder
  side. The model uses the guide's 1.5/13.875 V crossover (about −19.3 dBFS),
  2:1 and 7:1 slopes, 1 ms nominal attack and the six recovery positions.
  The later CE226A alignment tests on pages 76–79 illustrate the gain law
  and its limits. Their timing and calibration differ from the Mk I model.
  Hold maps to a maximum available gain from +13.5 to −20 dB. This range,
  detector timing, overload shape and trim are engineering approximations.
- This is a behavioral emulation. There are no measurements from a specific
  original D120 unit, transformer hysteresis model, generated hum or noise.
  The smoothed input peak meter is not a calibrated
  hardware VU instrument. The JSFX is a musical limiter, not a peak safety
  ceiling.

## Custom EQP-1A

Select EQP-1A from the Custom EQ menu while playback is stopped. The four amount knobs and Width use a 0 to 10 scale. Turn Width clockwise from Sharp toward Broad for a wider, lower treble peak. The two high frequency switches work independently.

For a bass lift with a low-mid dip, start at 60 Hz with Boost and Atten both at 5. The two controls share a passive circuit model and interact. With both high controls at zero this setting gives about +4.2 dB at 60 Hz and -2.5 dB at 1 kHz for a quiet signal. Leave headroom for boosts. In bypasses or restores the entire model, including the approximate output amplifier.


# Console Custom stereo compressors

With playback stopped, right-click **Compressor** on a Custom input or bus and select a name. The check mark identifies the current model. **In** bypasses or engages the whole insert. Previously selected FX remain parked in bypass so automation and saved settings survive. A strip has one shared stereo set of controls and a common gain envelope per stage or band. Mid/side mode changes the matrix while maintaining shared gain.

## Controls and references

These original JSFX use behavioral models. Component topology, timing settings and operating levels inform the models. The tube curves, bridge bias, optocell memory, filters, detent spacing where unpublished, transformer coloration and meter ballistics are estimates. No hardware captures or proprietary plug-in code were used. Feed a sine with a peak of −18 dBFS for the nominal +4 dBu alignment. A dBu readout is a calibrated internal level. Knobs without physical units are control positions.

| Custom menu | Operation and modelling basis |
|---|---|
| 33609 / C | **Comp** and **Limiter** select control pages. The two In switches below them independently enable their sidechains. Both control one attenuator. Makeup affects the limiter drive. The default 3 ms compressor attack reflects the [C handbook](https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/Neve-33609C-Manual.pdf) and [UA control notes](https://help.uaudio.com/hc/en-us/articles/33536131639956-Neve-Dynamics-Collection-Manual). Slow adds the later [N option](https://www.ams-neve.com/wp-content/uploads/2022/01/33609N1.0usermanual.pdf) with reduced bass sensitivity. Automatic settings use two discharge rates. |
| 670 | **Left / Right** or **Mid / Side**, input attenuation, AC threshold and the six positions of the [original 670 schematic and manual](https://thehistoryofrecording.com/Manuals/Fairchild/Fairchild_670_stereo_limiting_amplifier_instructions_Schematics.pdf). Positions 5 and 6 add storage for sustained compression. The measured steady-state curve approximates the closed-loop response. The [DAFx circuit study](https://www.dafx.de/paper-archive/2012/papers/dafx12_submission_9.pdf) describes a more detailed wave digital approach. This implementation uses a reduced model. |
| Vari-Mu | **Compress** gives gentle 1.5 to 1 compression. **Limit** progressively increases the ratio from 4 to 20. The sidechain filter is first order at 70 Hz. The [Manley manual](https://www.manley.com/s/VARIABLE-MU-MANUAL-WEB-REV-521.pdf) describes multiple revisions. This model uses the 15–90 ms mastering attack range with five recovery positions. |
| CL 1B | **Fixed** locks timing at 1 ms and 50 ms. **Fix / Man** uses fast attack and changes the transition to the manual release with the attack knob. **In**, **GR** and **Out** beside the meter select its signal. The top In button always controls the insert. See the [owner's manual](https://www.tube-tech.com/wp-content/uploads/2018/05/Manual-CL-1B-180515.pdf) and [sidechain drawings](https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/Tube-Tech-CL1B-Compressor-SM.pdf). |
| TG12413 | Mode changes the values of all 11 attack and 21 release positions. **High** adds 12 dB. **THD** releases compression while retaining drive. Distortion calibrated against examples from the [Chandler manual](https://chandlerlimited.com/wp-content/uploads/2013/01/zener-limiter-manual.pdf). |
| SMC 2BM | Select a band to adjust threshold, ratio, gain, attack and release. **Main** controls both splits, the ×4 range, output and balance. The three indicators show separate band reduction. **Solo** and **Band In** are convenience controls. First-order complementary splits follow the [2B/M manual](https://www.tube-tech.com/wp-content/uploads/2023/02/Manual-SMC-2B-230227.pdf). Timing and ratio use estimated logarithmic spacing across the [mastering version's 31 detents](https://www.tube-tech.com/smc-2bm-multiband-mastering-compressor/). |
| 1973 | **Main** contains crossovers, mix, output and the two voicing switches. Each band can pass unchanged or mute. **Big** reduces bass sensitivity and **Air** adds a filtered contribution from the high band. Soft-knee slope and voicing amounts are inferred from the [operator manual](https://www.drawmer.com/uploads/manuals/1973_operator_manual.pdf) and [Sound On Sound hardware review](https://www.soundonsound.com/reviews/drawmer-1973). |
| Alpha | **Feed Fwd** changes the gain computer from feedback to feedforward, including negative slopes at high ratio settings. The knob shows the feedback scale. **Filter & Mix** exposes tilt, pivot, sidechain filters, blend and soft clip. Automatic timing responds to abrupt changes. See [elysia's hardware explanation](https://www.elysia.com/alpha-compressor/) and [response graphs](https://s3.amazonaws.com/sonicc/uploads/Elysia-Alpha-Compressor-Manual.pdf). |
| Shadow | Optical compression precedes the discrete stage. Page selection changes the meter source. Both stage switches and the shared 90 Hz sidechain filter live on the Optical page. Nickel, Iron and Steel have distinct nonlinear curves and recording-derived frequency responses. See the [hardware manual](https://www.floatingpointaudio.com/Shadow_Hills_Mastering_Compressor.pdf) and [Mix review of an existing emulation](https://www.mixonline.com/technology/reviews/review-shadow-hills-mastering-compressor). |

## Evidence and limits

The [33609 DIY builder discussion](https://groupdiy.com/threads/official-33609-builders-tread-see-1st-page-for-updates.26218/), [Poor Man 660 discussion](https://groupdiy.com/threads/the-poor-man-660-support-thread.28274/page-14) and [independent variable-mu design](https://ghr.fi/varimu/index.html) concern related builds. Their specific parts and tuning cannot establish original factory calibration. Where versions differ, the table above records the chosen behavior.

The linked detector compares absolute magnitudes and does not cancel opposite polarities. Audio stays stereo. The coloration stage samples the nonlinear residual at two points between adjacent samples without delaying the dry path. This reduces some high-frequency artifacts but does not eliminate aliasing. Gain reduction can differ from a particular unit, especially on bass transients, long optical recovery and extreme drive. Output gain can exceed digital full scale.

## Validation

Run `python tools/custom_modules.py` to regenerate the catalog and standalone FX, then `python tests/mastering_audio.py` (NumPy and Zig on Windows) and `python -X utf8 tests/drums_check.py` (Lupa). The audio suite compiles the generated DSP in Console's numeric host. It checks both stereo directions, quiet-channel reduction and recovery, finite samples, control extremes and silence at 44.1, 48 and 96 kHz. Additional 48 kHz checks include the Neve limiter step, five compressor slopes, threshold calibration, distortion, response peaks, crossover recombination and Alpha negative slopes. These are model checks. Verifying a physical match would require calibrated input/output recordings at the same settings.


## Calibration from hardware recordings

These comparisons use selected frequencies, compression settings and test excerpts. A small error at those points does not imply a full hardware match. Recording chains include converters, gain staging and sometimes lossy encoding. Calibration used no third-party audio in the distributed JSFX.

| Menu | Evidence and decision |
|---|---|
| 33609 / C | [AMAZONA 33609/N](https://www.amazona.de/test-ams-neve-33609-n-limiter-und-kompressor/) mix bus bypass and transformers-only MP3s. Absolute correlation 0.988 after 96 samples of alignment. Relative lifts were about 0.2 dB at 30 Hz and 0.1 dB at 10 kHz. Only small shelving corrections transferred from this later revision. The polarity reversal in the capture was excluded. |
| 670 | [Bonedo original versus clones](https://www.bonedo.de/artikel/kompressoren-erkennt-ihr-den-unterschied-zwischen-dem-original-und-einem-clone/) identifies B as the original. The vocal pair gave 0.999 correlation after alignment. Its 5th–95th percentile gain range was just 0.06 dB in active 2,048-sample blocks. It informed the low and high roll-offs only. The static curve uses the factory trace numbered 3 on [page 12 of the manual](https://www.barryrudolph.com/recall/manuals/670manual.pdf#page=12), referenced to the post-pad level at threshold 4. The rest of the threshold travel is an estimate. |
| Vari-Mu | [Bonedo Manley test](https://www.bonedo.de/artikel/manley-variable-mu-compressorlimiter-test/) linked medium and slow settings in Compress and Limit. The consistent low-frequency drop of roughly 0.8 dB at 30 Hz led to a 13 Hz coupling pole. A secondary vocal test had much darker treble, so treble correction is deliberately small. |
| CL 1B | [Riccardo Simionato, CL 1B OPTICAL COMPRESSOR Dataset, 2022](https://doi.org/10.5281/zenodo.6497085), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Derived response and knee estimates from the 48 kHz test pair, with corroborating [Bonedo examples](https://www.bonedo.de/artikel/lydkraft-tube-tech-cl-1b-test/). Broadband sections show about −0.57 dB at 10 kHz and −1.2 dB at 14 kHz. The descending sweep also indicates a progressive knee. Control position to dBu mapping was inferred, so the model retains its manual-defined 1 dB threshold. |
| TG12413 | [AMAZONA Chandler test](https://www.amazona.de/test-chandler-zener-limiter-tg12413-kompressor-limiter/) trumpet and guitar WAVs in Comp 1 and THD show a modest common presence rise. Added a 4.3 kHz shelf and rechecked THD against Chandler's operating examples. |
| SMC 2BM | [Bonedo SMC 2B](https://www.bonedo.de/artikel/lydkraft-tube-tech-smc-2b-test/2/) Funky WAVs span conservative to severe compression. The bass response changed sign with settings. Band levels are not specified precisely enough to infer a fixed EQ. The model instead uses the shared [2B/M specifications](https://www.tube-tech.com/wp-content/uploads/2023/02/Manual-SMC-2B-230227.pdf) for the 5 Hz coupling corner and separate input and output overload stages. Detents remain estimates. |
| 1973 | [AMAZONA 1973 examples 1 and 2](https://www.amazona.de/test-drawmer-1973-stereo-kompressor/3/) use a high split near 6 kHz. Comparing aligned post-fill portions isolated Air. A high-pass contribution inside the upper band fits the dip around 3.2 kHz and rise above 6 kHz. This replaces the earlier gain-reduction multiplier. |
| Alpha | [elysia hardware pairs](https://www.elysia.com/alpha-compressor/) show different tonal tilts between mixes. No fixed mix EQ was copied. The [hardware response plots](https://s3.amazonaws.com/sonicc/uploads/Elysia-Alpha-Compressor-Manual.pdf) support a progressive feedback law. At the 2.5 setting the local ratio increases from about 2.5 at 6 dB of reduction to 4.5 at 17 dB. |
| Shadow | [Flotown Mastering shootout](https://flotownmastering.com/blog/shmc-shootout) hardware takes identified by the included key. Compared the three transformer-only recordings against the source. Iron has a relative downward tilt. Nickel and Steel were nearly indistinguishable in magnitude on this song. Broad, restrained corrections replace the earlier nominal 1 dB peaks. Nonlinear differences are still estimates. |

### Method and interpretation

Aligned pairs by the strongest absolute cross-correlation on the first channel. Compared stereo power in 8,192-sample Hann windows, using frequency bands spanning 0.8 to 1.2 times each center and subtracting the median change at 200, 400, 800 and 1,600 Hz per block. Excluded low-energy bands and poorly aligned takes. The CL 1B noise measurement uses 4,096-sample Welch spectra relative to the 300–2,000 Hz band. Shadow was also checked directly because its files were loudness matched by the producer.

The following errors are root mean square differences at calibration points, measured with the numeric JSFX host at 48 kHz. They quantify agreement with those targets, not prediction on unseen songs. The targets themselves are rounded and less precise than the numerical tests.

| Selected target | Previous | Revised |
|---|---:|---:|
| 670 factory curve, 5 output levels | 0.94 dB | 0.01 dB |
| CL 1B broadband roll-off, 5 frequencies | 1.10 dB | 0.01 dB |
| 1973 Air difference, 5 frequencies | 2.74 dB | 0.07 dB |
| Shadow Iron, 3 frequencies | 0.31 dB | 0.04 dB |

The Vari-Mu menu and FX description changed while the original JSFX filename, parameter numbering and old saved name remain supported. Model panels inherit the Custom strip background. Labels and values are grey with yellow selections.


### Signal checks

At 48 kHz the +8 dBu limiter test gave +8.04 and +8.13 dBu at +10 and +20 dBu input. CL 1B Fixed mode measured 1.00 dB reduction at threshold. TG12413 Low with THD enabled and 20 dB of drive measured 2.05% at 0 dBu and 4.95% at +4.5 dBu, using a 1 kHz sine. These are model outputs. The optional CONSOLE_NATIVE_RENDERS test compares a 16-bit stereo tone.wav with 24-bit REAPER renders named for the JSFX stems.

## Console Preamp Gain

Except on ISA, Gain starts at zero and drives the saturation stage. Linked stereo level compensation follows the input over time. Transients can still change as the circuit saturates. The 737 Output module keeps its separate output level control.

ISA uses real input gain before the transformer and output trim after it. In Custom, drag the center for Gain and the outer ring for Trim. Both controls range from -24 to +24 dB and default to 0 dB.

## Compactor

Select Compactor in a Custom compressor slot. Raise Low from 0 to +48 dB for upward compression. Pull High down from 0 to -48 dB for 4:1 compression with automatic makeup. Limit sets the linked stereo sample-peak ceiling from 0 to -48 dBFS. The three meters show boost, cut before makeup, and limiting. Both compressors use automatic timing. Boost fades out near silence. The limiter reports 3 ms of lookahead to REAPER, rounded up to a whole sample.

## Additional Custom EQ modules

- BAX combines stepped low and high shelves with low and high cuts. Out bypasses each cut independently.
- 560 uses ten horizontal faders with proportional Q. Double-click a number on the right to enter gain in dB. The middle half of each fader covers ±4 dB.
- UV and BAX highlight each selected fixed frequency around its knob. UV provides stereo shelves, two swept mid bands, an 18 dB/octave high pass and trim. Focus doubles the selected mid gain range and narrows the band.
- Envelope cycles through Full Range, Dual Band and EQ. Full Range uses Freq A for attack detection and offers Auto Gain. Dual Band applies attack above Freq A and sustain below Freq S. EQ assigns Attack to the high shelf and Sustain to the low shelf.

These stereo models share settings across channels. Published curves and controls informed the designs. Q laws, envelope timing and compensation are approximations. Analog overload and noise are omitted.

## 901 II dynamic EQ

Select **901 II** in a Custom EQ slot. Choose **LF**, **LM**, **HM** or **HF** below the strip graph. The four knobs set frequency, width in octaves, compression or expansion, and threshold. The switches control band In, Shelf or Defeat, Below, and Fast. Switching pages leaves all bands processing. The ring marks the selected band and the upper right shows its live gain change. Click the graph to open the full editor or bring it to the front. REAPER also lists the standalone effect as **Console EQ - 901 II (Dynamic EQ)**.

The four stereo-linked bands start neutral. For vocal de-essing, start with HF at 7 kHz, width 1 octave, C/Exp at −6 dB and Fast on. Hold Listen to find sibilance. Release it and lower the threshold until the live curve dips only on the offending sounds. The threshold scale assumes a full-scale sine corresponds to +20 dBu, so −4 dBu corresponds to −24 dBFS peak.

- In the full editor, drag a graph point horizontally for frequency and vertically for the signed Comp/Exp setting. Scroll over a point to adjust bell width. Gold shows the combined limit and green shows the current EQ response before output trim. The analyzer starts off on new instances. Click Spec beside the color key to toggle the input analyzer. It lights up when enabled and follows the Spectrum switch in the full editor. The strip uses the same 4096-sample window and mono sum at half gain, with fewer display points. It works with the editor closed.
- Drag knobs vertically, hold Ctrl for finer changes, or double-click to restore a default. Drag the output value to trim the processed signal.
- Negative settings attenuate and positive settings boost. The response grows steeper toward the extremes. Below reverses the trigger condition. Fast shortens recovery. Shelf replaces the outer bells and Defeat turns a middle band into a broadband processor. Listen auditions one filtered path independently of its band In switch.
- The [DPR-901ii manual](https://bssaudio.com/en/product_documents/dpr901iiumpdf) describes the filtered addition/subtraction principle and control limits. This implementation cascades four such stages, with a shared detector per stereo pair and no lookahead. Split routing is omitted. The detector, knee, time constants, filter shapes and digital calibration are approximations. Analog overload is omitted. Leave headroom when expanding multiple bands.
