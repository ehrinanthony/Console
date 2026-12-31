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
