## Console 6.45 — Processing Order And Separate Filters

4000 regular channels now use one console_eq.jsfx for EQ, compressor and gate.
The Gain/Dyn panel has an EQ Pre button. Off (default) runs dynamics before EQ;
On runs EQ before dynamics. The switch is saved per channel and survives mode
changes. Existing EQ parameter numbers remain unchanged; dynamics occupies
parameters 25–36 and EQ Pre is parameter 37 in the JSFX slider numbering.

80, 2448/API, A-Range and ISA now have separate Gain and Filters JSFX files.
New channel chains start with Gain then Filters, followed by the managed EQ.
Bus chains run Gain, Filters, Compressor, EQ. 80 and 4000 buses retain their
combined bus compressor/EQ files, with compression before EQ internally.
API's band-pass operates in 550A mode only; LF/HF bell/shelf buttons remain EQ.
610 is unchanged because it has no dedicated high-pass or low-pass filters.

Open Console with playback stopped to migrate existing managed tracks. Input
and filter settings and parameter envelopes are copied to the separate stages;
internal input/filter processing is then disabled to avoid double processing.
Standalone EQ instances keep their inline stages by default. Old parameter
slots remain for compatibility, but migrated input/filter envelopes are active
on the new stage. Existing separate 4000 dynamics settings and envelopes move
into its managed EQ, and the old dynamics instance is removed. Each automatic
track update has an Undo step. Existing projects are not saved by installation.

New filters are inserted directly after Gain. Bus compressors are placed before
EQ during the initial split. Subsequent manual FX moves and bypass states are
preserved when switching modes. Failed/cancelled mode changes restore track
snapshots, including automation and pre-migration effects.

Validation: split-vs-inline stereo comparisons pass at 44.1, 48 and 96 kHz.
Native Brown/Black combined processing matches separate dynamics/EQ renders
sample-for-sample in both orders. Native tests cover stage order, control routing,
bypass recall, duplicate prevention, automation migration, rollback and EQ Pre
recall. UI checks cover EQ Pre at four zoom levels and twelve panel sizes.

## Mode 80 DSP Repair — December 5, 2026

Mode 80 now processes audio instead of passing it through unchanged. The existing
8024 EQ/transformer implementation supplies input gain, color, high/low shelves,
mid EQ and high-pass filtering. The sub-master adds the existing 2254-style
stereo-linked feedback compressor with threshold, ratio, recovery and makeup.
Comp Out bypasses both compression and makeup; output trim remains active.
Parameter numbers, ranges, defaults and effect filenames are preserved.
These are the project's engineering models, not a new hardware-accuracy claim.

Offline tests cover gain, trim, all EQ bands, high-pass, bypass, color, compression,
makeup, stereo linking and extreme controls at 32–192 kHz. Native REAPER loaded
and rendered both processors; +6 dB measured +6.00 dB. Mode recall tests passed.
Historical references to Mode 80's pending DSP below describe earlier releases.

# Console 6.44 — Per-channel modes

Each track persists its own active mode. The mode switch stages the selected
managed effect family, bypasses other managed families and preserves their settings.
Unrelated effects are preserved. A top-button selection applies the mode to every
track and the master. Channel menus affect only the clicked track.

Mode 80 now includes active DSP; see the repair notes below. The 4000 Jensen input stage defaults off.

## Historical processing notes

# Console 6.41 - Classic channel and bus strips

Double-click a knob or fader to restore its default. Double-click its value to type a setting, then press Enter to apply or Escape to cancel.

Stop transport and choose 610, 2448, A-Range or ISA from Console's Mode menu. Each input controls its family's EQ. A track designated Bus also gets the matching compressor above the EQ controls. Use A/B on the 2448 EQ to select three or four bands. Mode changes keep the inactive processors and their settings for recall. New tracks acquire the current family while transport is stopped and Console is open.

# Console 6.7 - Regular Channel Order

UI-only: Trim/Color below input Gain, EQ and HP shifted down. No changes
to parameter mappings or audio processors. The fixed Sub-Master/folder
bank now applies in both 80 and 4000, preserving REAPER track order.

# Console 6.6 - 80 Alignment

UI-only correction: smaller compressor knobs and shared utility-row
positions. Native alignment checks pass at 1280x800, 1920x1080 and
2560x1440; visual inspection confirms label clearance. DSP unchanged.

# Console 6.5 - 80 Placement Update

UI-only: record controls below channel peak meters, full-width Sub-Master
GR meter, separate Gain/Trim row, and Master Routing above Plugins/Sends.
Native checks cover button bounds, trim clearance and routing order at
three sizes. All audio processor files are unchanged.

# Console 6.4 - 80 Controls And Layout

Exposes the existing Sub-Master input-gain parameter, rearranges EQ into
a two-column grid, and replaces its level knob with a normal track fader.
Knob reset and inline value editing use existing control/undo handling.
Typed physical values map to the nearest available stepped setting.
Native checks cover numeric entry, frequency/ratio/recovery parsing,
matching fader travel, EQ grid alignment, and controls at three sizes.
4000 rendering and DSP files remain unchanged.

# Console 6.3 - Layout Update

UI only. 80 gains matching bottom names, larger fader caps and a fixed
Sub-Master/folder bank. Both modes share window controls including Close.
4000 strip rendering and all DSP files remain identical to 6.2.

# Console 6.2 — Scaling And Readability

UI-only update: dynamic strip/fader height, cached 4x knob rendering,
readable EQ values, Pan clearance, and an upper-right close button in 80.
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
Native control bounds/mode-switch tests passed; the revised 80 layout was
visually inspected in REAPER. Mode 80 DSP remains deferred.

80 has textured panels, three-dimensional controls, explicit frequency-ring
pointers, a record button clear of the panel boundary, 24% longer fader throw,
and one analog meter design shared by GR and LUFS. Static panel texture is
cached to avoid regenerating noise every frame.

# Console 6.0 — Processing Status

Mode 80 is an interface and mode-management release. Its JSFX provide stable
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
host oversampling Off for the new low-CPU path. The existing Set Recommended
Processing Quality command can apply those settings explicitly, with Undo.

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
Higher project rates need fewer stages. Use 8x on an ordinary EQ for the closest
high-frequency match; 1x/2x trade accuracy for lower CPU.

The processors use internal linear-phase FIR resampling. Leave REAPER's separate
per-instance oversampling Off for the intended response. New instances are set
this way. Existing manual choices are preserved. **Set Recommended Processing
Quality** in the mixer context menu sets managed effects to internal Auto and
host Off in one undoable operation; legacy effects are left alone.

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
