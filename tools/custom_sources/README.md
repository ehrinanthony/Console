# Custom circuit studies

Edit these JSFX sources, then run `python tools/custom_modules.py`. Keep the existing slider numbers and ranges for project recall. Both compressors link the two channels at the detector while keeping separate audio state. The circuits use reduced networks and estimated device parameters. No individual unit has been measured.

## 1176 Rev D

The [UREI service manual, page 52](https://www.sowter.co.uk/schematics/1176manual.pdf#page=52) shows the July 1970 revision D, serials 1239 through 2331. The [1176LN manual](https://media.uaudio.com/assetlibrary/1/1/1176ln_manual.pdf) describes LN compensation, feedback and nominal timings.

The signal path solves the Q1 shunt current through R5 with R10, C28 and a reduced source return. The equal R6/R7 and C3/C6 branches supply midpoint compensation. The Q1 coefficient, trim and voltage calibration are estimated. C1 sees an estimated equivalent load. The Q2 junction solve uses emitter degeneration. R55, R54, C27, C22 and the variable R56 path govern charge and discharge using an equivalent rectifier source. Timing controls are calibrated to the published endpoints. The remaining sidechain transistors, switch taps, All bias shift, transformer loading and line amplifier use equivalents. The ratio thresholds are estimates. No added hiss or hum.

## LA-2A

The [Teletronix drawing revised March 1966, page 11](https://www.steampoweredradio.com/pdf/teletronix/Teletronix%20LA-2A%20Leveling%20Amplifier%20Circa%201966.pdf#page=11) supplies the R6/R7 network, gain and detector pots, and amplifier component values. The [operating manual](https://media.uaudio.com/assetlibrary/l/a/la-2a_manual.pdf) describes the T4 optical memory.

The model solves the loaded divider at both taps for changing CdS conductance. Two adaptation states and illumination history estimate the T4 curve. V3 and V4 use effective loaded gains. Compress and Limit are estimated drive curves. Two nonlinear V1 triode sections share R11 feedback with a reduced V2 follower. At initialization Newton iteration solves this static transfer outward from quiescence toward each rail. Audio samples interpolate the result. C1, C2 and C3 time constants are referred to the output to avoid introducing an unverified low-frequency feedback loop. C5 sees an estimated reflected load. Pot tapers, transformer behavior, optocell matching, actual tube curves and power supply variation require measurements. Gain and Peak Reduction use unitless scales.

## Testing

Run `python tests/custom_dynamics_audio.py` with Zig on PATH or CONSOLE_ZIG set. The offline numeric host checks stereo tone response, gain slopes, memory, attack and release direction, overload recovery and ATB EQ parity. These tests do not measure agreement with hardware or emulate REAPER scheduling.

## EQP-1A program equalizer

The [Pulse Techniques specifications](https://pulsetechniques.com/products/eqp-1a) and [original manual and curves](https://civade.com/AudioPro/PultecEQP.pdf) establish the switch positions and gain limits. The passive network follows [Chris Preston, figure 14](https://medias.audiofanzine.com/files/pultec-eqp-1a3-diy-473852.pdf#page=10). The code solves a reduced circuit with trapezoidal capacitor and inductor equivalents. Each channel has separate history. The high boost LC branch shunts part of a 10 kOhm pot. The two cut paths sit in parallel, feeding the bass boost return. Output comes from the junction above the 10 kOhm return resistor in the bass cut path. These shared impedances produce the combined bass curve.

The loaded source resistance (495 ohms), effective pot travel (4.751, 77.42 and 0.9324 kOhm for bass boost, bass cut and treble cut), 25 ohm winding loss and exponential tapers are estimates chosen to approach the published limits. The switched inductances set resonator impedance. Effective C is tuned to the labeled frequency and prewarped for the host rate. Upper treble shapes vary near Nyquist. Moving controls smooth over 4 ms.

A unity-calibrated makeup stage uses a 3 Hz coupling pole and gentle symmetric compression. This approximates headroom without modeling individual tubes, transformer hysteresis, hum or noise. Custom's In switch bypasses the entire JSFX. To audition the amplifier with flat EQ, leave In active and turn both boost and both attenuation controls to zero.

Run python tests/custom_eqp_audio.py with Zig on PATH or CONSOLE_ZIG set. The offline tests cover 44.1, 48 and 96 kHz. They verify response, stereo isolation, parameter changes and overload recovery. They do not establish agreement with an individual hardware unit.

## 160

The [original Model 160 specifications and schematic](https://adn.harmanpro.com/product_documents/documents/604_1324058562/160-161%20Owners%20Manual_original.pdf) identify the 208 RMS detector and 200 VCA. [Mix describes the 200 control port](https://www.mixonline.com/technology/birth-of-a-classic-the-dbx-160-compressor). Use the 160 column for level and distortion figures. A sine peaking at −18 dBFS represents +4 dBu. Threshold is in RMS millivolts. The 120 to 1 endpoint displays as infinity.

Mean stereo power feeds an exponential RMS detector. Identical or polarity-inverted pairs give the mono calibration. One active channel measures 3.01 dB lower. The 36.19 ms power constant gives 120 dB/s decay into silence. A 406 µs auxiliary power estimate drives a smooth charge-current fit for large rises. The rate depends on the ratio of fast to stored power. With a steady sinusoid the ordinary RMS ripple modulates gain and generates a third harmonic that decreases with frequency. No second attack filter or lookahead is used.

The hard-knee gain computer drives a 6 mV/dB exponential cell. A reduced class AB current split models mismatch using the sum of the two branch currents with a 20 mV equivalent bias term. A 2 Hz servo removes only the mismatch DC. The residual targets 0.075% second harmonic at +4 dBu in limiting. The amplifier overload curves use the +21 and +26 dBu ratings as references. The charge law, bias, mismatch, headroom curves, meter damping and stereo linking are estimates. The Change meter reports compression before makeup gain. No individual unit was measured.

Run tests/custom_160_audio.py with CONSOLE_ZIG set to the Zig executable. The step test measures 63% of the settled dB reduction for constant-power steps starting at threshold. It also checks release, ratio, calibration, phase-inverted stereo, isolation, overload and harmonics at 44.1, 48 and 96 kHz.

## Stressor

The [EL8 manual](https://s3.amazonaws.com/sonicc/uploads/Empirical-Labs-EL8-Distressor-Owner-Manual.pdf#page=4) describes the special detectors, knee shapes, Opto settings and Nuke recovery. The [EL8-X manual](https://umlsrt.com/StudioDocuments/EmpericalLabs_DistressorEL8X_Dynamics.pdf) describes timing limits and distortion behavior. The [UA EL8 guide](https://help.uaudio.com/hc/en-us/articles/18741515014676-Empirical-Labs-EL8-Distressor-Manual) is a secondary reference for detector filters, fast attack and indicators.

This is a stereo linked model of the original EL8. No physical unit was captured. The dBFS alignment, threshold intersections, exact knee spans, time laws, optical memory, detector emphasis bandwidth and gain, stereo linking, overload curves and harmonic coefficients are engineering estimates. The lamps estimate sine distortion from drive level. They cannot measure THD on music. Earlier settings will sound different. The original eleven parameter positions and legacy combined color remain readable. The earlier standalone Drums compressor is unchanged.

| Ratio | Intersection in peak dBFS | Knee in dB | Behavior |
|---|---:|---:|---|
| 1 | n/a | n/a | Amplifier and optional audio processing only |
| 2 | -14 | 15 to 30 | Combined power and peak sensing, control-dependent knee |
| 3 | -15.5 | 14 | Broad quadratic transition |
| 4 | -17 | 10 | Steeper transition |
| 6 | -18 | 6 | Short knee |
| 10 Opto | -19 | 4 | Power sensing, sustained signals charge a slow recovery stage |
| 20 | -20 | 1.5 | Near limiting |
| Nuke | -22 | 0.6 | Flat final transfer slope, fast initial recovery with slower tail |

Try Opto at 30 ms attack, 50 ms release and DHP on. DHP is a first-order 100 Hz detector high-pass. The 6k detector bell adds 6 dB at 6 kHz. HP is a separate third-order audio Bessel high-pass. D2 favors second harmonic. D3 produces third alongside second. Only the color residue uses 2x oversampling. The fixed delay is 19 samples in all settings, about 0.40 ms at 48 kHz. REAPER compensates this on playback. There is no lookahead.

### Verification

Run python tests/stressor_audio.py --bench with CONSOLE_ZIG set and the research Python dependencies on PYTHONPATH. The translated kernels passed ratio, filter, stereo, timing, automation, silence, indicator and harmonic checks at 44.1, 48 and 96 kHz. In separate REAPER renders, 15 configurations per rate produced distinct responses and the compensated dry path matched within one 24-bit step.

At 48 kHz the audio HP measured -3.01 dB at 60 Hz and -12.00 dB at 30 Hz. A 4:1 step reached 63.2% of steady reduction in 29.96 ms at maximum attack and fell to 36.8% in 51.25 ms at minimum release. With the Opto settings above but DHP off, a 0.7 amplitude step lasting 150 ms or 3 s left 0.58 or 6.45 dB of reduction respectively after 300 ms. A separate maximum-release test measured a 19.59 s late time constant. At 1 kHz and 0.42 peak in 1:1, D2 produced 2.65% H2 and 0.003% H3. D3 produced 0.87% H2 and 3.38% H3. A 15 kHz D3 test at 0.55 peak measured the 3 kHz alias at -87.7 dBc.

Before the CPU optimization below, median milliseconds per second of identical left and right audio at 48 kHz on this PC, using 21 timed offline kernel passes after warmup. These measure relative processing work, not REAPER CPU usage. The legacy Drums kernel matched the prior Custom DSP. Active playback costs more, particularly with oversampling. Clean skips the convolution. Settled silence skips the audio path while active gain memory continues to decay.

| Setting | Previous | Updated |
|---|---:|---:|
| Clean 4:1 | 2.24 | 3.64 |
| Nuke | 2.28 | 3.96 |
| D2 | 2.25 | 8.62 |
| D3 | 2.73 | 9.01 |
| Opto | 2.16 | 4.99 |
| Idle | 0.71 | 0.18 |


### Stressor CPU optimization

The optimized version uses a single signal path while left and right inputs are identical. On the first different sample, it transfers the filter, delay and bias histories before processing both channels independently. Stereo processing stays active until the existing silence reset or reinitialization. Even a small stereo difference prevents sharing. A preamp or other effect upstream can cause that difference on an otherwise mono track.

Both channels use contiguous 128-frame buffers with a 19-sample overlap. The two phases of the color stage now share mode checks. With detector filters off, the high-pass history still follows the input so automation can switch it on smoothly. The distortion equations, 39-tap filter, 2x oversampling, compression curves, meter thresholds and 19-sample latency are unchanged.

| Mode | Dual mono time saved | Stereo time saved |
|---|---:|---:|
| Clean | 21.6% | 12.8% |
| Dist 2 | 34.8% | 7.8% |
| Dist 3 | 34.4% | 8.3% |

These figures compare with the immediately preceding Stressor revision on this PC. REAPER ran instrumented copies of the JSFX sample code in timed batches of 8,192 synthetic frames at 48 kHz. The table shows the median percentage reduction across four runs, reversing the order on alternate runs. Actual project CPU usage also depends on routing, block size, other effects and host overhead.

Separate 24-bit REAPER renders used identical timelines with 47 cases per rate at 44.1, 48 and 96 kHz. Every PCM sample matched the previous revision. For the offline regression, pass --reference followed by the previous custom_comp_Stressor.jsfx path to tests/stressor_audio.py. The optional --bench flag times translated kernels separately from REAPER. Automated transitions, stereo splits around buffer boundaries, silence, gain reduction and meter readouts matched exactly in the offline test.
