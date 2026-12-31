# Trident A-Range low-frequency follow-up

This supersedes the LF portion of [the initial audit](Custom-Hardware-References.md). Only Console Custom’s A-Range filter and EQ JSFX changed. Gain, compressors, high bands, control positions and automation IDs are unchanged.

![Measured response compared with two JSFX versions](Trident-Low-Band.svg)

## Evidence

* The [archived A-Range channel schematic](http://www.waltzingbear.com/Schematics/Trident/Trident_A_Range_Channel.pdf) shows three capacitors and a switched resistor network in the high-pass section. The scan does not support a reliable component-by-component reconstruction.
* [Barry Rudolph’s rack hardware review](https://barryrudolph.com/mix/trident_audio_a-range_mic_eq.html) describes a second-order filter. [Softube’s documentation](https://www.softube.com/user-manuals/trident-a-range?ChannelSwitch=true) describes a nonuniform slope around 12 dB/octave. [UA’s plugin manual](https://help.uaudio.com/hc/en-us/articles/33542671805972-Trident-A-Range-EQ-Manual) gives 18 dB/octave. These sources cover different implementations. No single slope was assumed to describe the entire transition band.
* Additional recorded demonstrations include [Vintage King’s hardware walkthrough](https://vintageking.com/blog/trident-arange-500-eq/) with descriptions of combined switch settings and [Recording Gear’s A-Range 500 video](https://www.youtube.com/watch?v=Vmi2jIq4_u0). Neither supplied an isolated, level-calibrated sweep for this analysis.
* The measurable references remain [AMAZONA’s six hardware WAVs](https://www.amazona.de/test-trident-a-range-api500-equalizer/), using their A-Range vocal, not the IGS alternative. The [500-series module](https://tridentaudiodevelopments.com/product/a-range-500/) is a proxy for an original console. No new independent paired WAV set or factory sweep was located.

## Design choices

A single third-order Butterworth shape scaled by switch label could not reproduce both measured transitions. The new response uses a real pole and a damped pair. These effective frequencies describe the fit, not individual measured components. Each stage is prewarped separately. The LF shelf midpoint moves from 1.8 to 2.75 times the marked frequency while the requested gain remains unchanged. The kick and vocal settings inform this scaling. Its use at 80 and 150 Hz and for cuts is extrapolated.

| HP switch | Real pole Hz | Pair Hz | Q | Measured JSFX gain at 50 Hz | At 100 Hz |
|---|---:|---:|---:|---:|---:|
| 25 | 25 | 22.5 | 0.90 | −0.44 dB | −0.10 dB |
| 50 | 67 | 28 | 1.00 | −3.41 dB | −1.29 dB |
| 100 | 180 | 34 | 1.10 | −9.72 dB | −5.71 dB |
| All | | | | −13.56 dB | −7.09 dB |

The 50 Hz position interpolates the 25 and 100 Hz pole frequencies geometrically with rounding. Combined switches retain the existing cascade approximation. Neither behavior has an isolated hardware measurement. The 100 Hz position now passes more sub-bass and attenuates more upper bass than the prior filter. Saved mixes using that switch may need review.

## Verification

[Analysis script](../research/trident_low_band.py). Use the original 44.1 kHz stereo files in kick, snare and vocal order, dry then wet. The first channel is analyzed via 32,768-sample Hann windows with half overlap. Estimate the complex response from cross-power divided by input power. Retain bins with magnitude-squared coherence above 0.93 and dry power within 70 dB of the maximum. Average in 70 log-spaced neighborhoods over 18–1,100 Hz. No time-domain peak alignment is needed for these equal-length pairs. The metric below is RMS magnitude error in dB after removing the mean level difference within the comparison band. These are in-sample comparisons against music with several controls engaged. They do not independently validate isolated filter or shelf settings.

| Pair | Accepted centers through 200 Hz | Lowest center | Previous error | New error | Previous → new through 600 Hz |
|---|---:|---:|---:|---:|---:|
| Kick | 41 | 17.5 Hz | 0.827 | 0.316 | 1.734 → 1.418 |
| Snare | 14 | 89.5 Hz | 0.432 | 0.264 | 1.112 → 0.556 |
| Vocal | 36 | 24.2 Hz | 7.171 | 0.377 | 6.305 → 0.334 |

For each version render a 48 kHz stereo impulse at frame 12,000 of a one-second file, amplitude 0.09 left and 0.009 right, via REAPER batch conversion to 24-bit WAV. Render each JSFX separately. Use hp25.wav, hp50.wav, hp100.wav, hpAll.wav and hpOff.wav for the high-pass positions with LP off. Use the following four-band EQ files, with settings given in Hz and dB from low to high.

* eqBD.wav — 50/+9, 250/−5, 3000/+4, 10000/+13. Combine with hp25.
* eqSD.wav — 50/0, 250/+8, 3000/+4, 10000/+11. Combine with hp100.
* eqVO.wav — 100/+4.5, 250/0, 3000/+5, 12000/+6. Combine with hp100. The LF gain is the midpoint of the published range.

The script multiplies the two impulse responses in the frequency domain. The most useful next evidence would be calibrated 25, 50 and 100 Hz switch sweeps, all switch combinations and separate shelf boosts and cuts from the exact console revision.
