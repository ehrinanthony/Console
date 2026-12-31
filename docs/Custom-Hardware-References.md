# Console Custom • Hardware reference audit

The [Trident low-frequency follow-up](Trident-Low-Band.md) supersedes the original A-Range bass shelf and high-pass results below.

This pass covers 38 independent effects in 6.48. The nine mastering compressors share a separate UI change. Model filenames, IDs, control order and host delays are unchanged. The source transformations live in [custom_calibration.py](../tools/custom_calibration.py). See also [classic console drawings](../research/classic-consoles/README.md), [dynamics circuit sources](../tools/custom_sources/README.md) and [SSL circuit and test references](../Package/Processing%20Notes.md).

## What the recordings support

The [pair analysis script](../research/custom_reference_pair.py) accepts local files. Add `--shelf` to repeat the vocal high-shelf fit. The comparisons use public examples from the linked reviews. Audio is excluded from the distribution. For EQ estimates, align the first channel by absolute cross-correlation over up to eight seconds, trim to overlap, estimate Welch spectra in 16,384-sample windows and take median power ratios in 60 log-spaced bands from 26 Hz to 16 kHz (± about 5.5%, rejecting dry bins below −70 dB relative to the peak). Allow an independent overall level offset per pair. Music cannot establish absolute headroom, control calibration or unit-to-unit variation.

* [Bonedo API 550A/B](https://www.bonedo.de/artikel/api-550a-und-550b/) provided vocal, drum and bass drum WAVs. The vocal original and two processed takes fit first-order high shelves with midpoints near 1.97 and 2.05 kHz and full gains of 9.05 and 9.40 dB. The A is labeled +9 dB at 7 kHz. Its existing [Tokyo Dawn fit](https://docs.tokyodawn.net/slickeq-custom-models-guide/) already agrees. The B comparison is assumed to use the equivalent setting. The 0.293 frequency multiplier extrapolates that midpoint to other B shelf positions. The marked gains are retained. Verify other settings against a swept unit before treating this as a universal law. [API controls and curves](https://www.barryrudolph.com/recall/manuals/api550b.pdf).
* [Amazona Trident A-Range 500](https://www.amazona.de/test-trident-a-range-api500-equalizer/) supplies bass drum, snare and vocal WAV pairs and control values. The 500-series hardware is a proxy for the console. Fitting all bands independently pushed some estimates against their bounds. The implemented compromise uses 1.8× LF and 0.4× HF shelf midpoints and high-mid Q 0.65. Keeping the original HP slope, the standard deviation of level-adjusted spectral residuals in the analog approximation fell from 2.84/6.36/4.72 to 1.69/6.17/5.00 dB respectively. The full-band vocal fit worsens slightly. Restricting the analysis to frequencies at or above each selected HP corner gives 2.84/3.97/1.86 before and 1.69/2.26/1.44 dB after. The vocal LF setting was estimated at 4.5 dB within the reviewer’s range. The low-frequency snare mismatch remains large. The apparent HP order conflicts with the [documented vintage response](https://help.uaudio.com/hc/en-us/articles/33542671805972-Trident-A-Range-EQ-Manual), so the original 18 dB/octave HP remains.
* [Bonedo hardware comparison](https://www.bonedo.de/artikel/kompressoren-erkennt-ihr-den-unterschied-zwischen-dem-original-und-einem-clone/) supplied a common dry vocal and LA-2A A, 1176 A, SSL A and SSL B WAVs. Lags at 44.1 kHz were −3346, −4246, −5281 and −9758 samples. Normalized correlations were 0.9985, 0.9986, 0.9986 and 0.9985. The 1176 is a different revision. All four transfers are roughly 0.5 dB down at 30 Hz relative to 1 kHz. Shared conversion or routing may explain this. No common bass roll-off was imposed. Unknown detector drive and makeup prevent absolute threshold fitting.
* [Amazona EL8 XXX](https://www.amazona.de/test-empirical-labs-distressor-el8-xxx-anniversary-edition-kompressor/) supplied MP3 pairs. Dry-to-processed correlation was 0.923 on Rhodes, 0.887 on percussion, 0.947 on 6:1 vocal and 0.927 on Nuke vocal. These support qualitative comparison only. Audio HP was fitted to the [EL8-X manual, page 6](https://www.allfordj.ru/upload/iblock/1f9/rukovodstvo_polzovatelya_empirical_labs_el8x_distressor.pdf#page=6).
* [1073SPX bass](https://www.bonedo.de/artikel/ams-neve-1073spx-mono-preamp-eq-test/) EQ and drive takes gave correlations of −0.177 and 0.049 with the no-EQ take. Excluded from fitting. [Revival 4000](https://www.bonedo.de/artikel/ssl-revival-4000-test-best-of-a-legend/) cable and line examples gave 0.911, with uncertain path and EQ settings. [API 2500](https://www.amazona.de/test-api-audio-2500-bus-kompressor/) examples include a limiting demo without a separate matched dry file identified. [Toft ATB](https://www.amazona.de/test-toft-audio-atb-24-eine-klassische-2482-studiokonsole/3/) yielded no usable direct pair. Plugin demonstrations, reissues and unrelated units were excluded from direct calibration.

## What changed by model

| Compressor | Reference and change |
|---|---|
| 130 | [ISA 130](https://downloads.focusrite.com/focusrite/isa-legacy/isa-130-compressorlimiter-module). Integrate RMS independently before linking for a stable response to phase-offset stereo. |
| 160 | [dbx 160](https://www.technicalaudio.com/pdf/dbx/dbx_160.pdf). Apply charge-current scaling inside the detector exponential. |
| 176 | [UA drawings](https://www.sowter.co.uk/schematics/UA17567Litcomp.pdf#page=16). Integrate the closed-loop attack pole through the knee. |
| 2254 | [Neve 2254/R](https://www.allfordj.ru/upload/iblock/212/rukovodstvo_polzovatelya_ams_neve_2254r.pdf). Same feedback correction with the existing 5 ms model and switched recovery. Revision differences remain. |
| 2500 | [API manual](https://www.philstudios.com/wp-content/uploads/2024/08/API-2500_Manual.pdf). Separate weighted RMS states before common gain control in both paths. |
| 4000 | [611 alignment](https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/SSL/611-I_O-Module-Calibration.pdf). Estimate intersample peaks from three samples for dynamics and gate. |
| 9146 | [CB9146 discussion](https://groupdiy.com/threads/t-r-i-d-e-n-t-cb-9146-compressor.812/). Use ratio-dependent attack integration in place of a hard numerical speed cap. Limited circuit evidence. |
| 1176 | [Rev D schematic](https://www.sowter.co.uk/schematics/1176manual.pdf#page=52). Exponential R54/R55/C27 bridge solution under constant current within a step. |
| LA-2A | [Teletronix manual](https://tile.loc.gov/storage-services/master/mbrs/recording_preservation/manuals/Teletronix%20Model%20LA-2A%20Leveling%20Amplifier.pdf). Integrate partial recovery of both optical states exponentially. Cell aging remains unknown. |
| Abbey | [TG12345 drawings](https://www.atomheartstudio.com/Download/schematics/EMI/EMI%20TG12345%20console.pdf). Round the hold interval to samples and apply midpoint control voltage. |
| G-Bus | [G384 control voltage data](https://huggingface.co/datasets/bthomp23/SSL_bus_compressor_control_voltage_dataset). Retain the previous fit, tighten diode-current solve tolerance. No new G384 fit. |
| Stressor | EL8-X audio high-pass damping and pole product fitted to both published points. Detector HP is separate. |

| Gain, filter or EQ | Reference and change |
|---|---|
| 1073 gain, 80 filter, 1073 EQ | [Drawings](https://www.technicalaudio.com/neve/neve_pdf/1073-fullpak.pdf). Refine winding-loss integration, avoid restarting identical HP selections and rematch the upper shelf. |
| 610 gain, 610-A EQ | [UA notes](https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/Universal-Audio-610-Notes.pdf). Refine flux integration and 10 kHz shelf mapping. |
| 2448 gain, 550A/B EQ | [API console](https://apiaudio.com/wp-content/uploads/2024/09/1608-II-and-2448_user_2023-09-25.pdf). Refine transformer integration. Both EQs retain FIR history across switches. B high shelf uses the vocal estimate above. |
| A-Range gain, filter and EQ | [Trident guide](https://tridentaudiodevelopments.com/wp-content/uploads/2021/02/a_range_user_guide_4.pdf). Refine transformer integration, match the analog LP skirt and update shelf and midrange shapes. |
| ISA gain, filter and ISA 110 EQ | [Focusrite manual](https://www.barryrudolph.com/recall/manuals/focusrite110.pdf). Use the ISA loss law at the flux midpoint, analog LP skirt and two-frequency shelf fit. |
| Abbey gain and EQ | TG12345 reference above. Fit upper input poles at two frequencies. Preserve finite analog treble attenuation at Nyquist. |
| Jensen gain | [JE-115K-E sheet](https://www.technicalaudio.com/pdf/Jensen_Transformers/JE_RE_JT_Mic_Input_Transformers/Jensen_JE-115K-E_mic_input_xfmr.pdf). Extend the nonlinear fallback solve and normalize the DC blocker. |
| Black, Brown, Pink EQ and filters | [82E242](https://www.ka-electronics.com/images/SSL/ssl_82E242.pdf), [82E02](https://www.ka-electronics.com/images/SSL/ssl_82E02.pdf), [G service manual](https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/SSL-4000G-Console-Service-Manual-v1_1.pdf). Normalize small correction FIR DC errors, prewarp filters at the actual limited RC values and smooth switched transitions. |
| Gate/Exp | Black filter changes plus 4000 peak interpolation. |
| ATB EQ | [Toft manual](https://recording.rrfedu.com/images/VCProductions/atb_manual_web.pdf). Smooth the endpoints of band transitions. Preserve static full-strip equivalence. |
| Pul-Q EQ | [EQP-1A manual](https://www.thehistoryofrecording.com/Manuals/Pultec/Pultec_EQP-1A_Manual.pdf). Center the AC-coupling update to remove passband loss. |

Transformer midpoint integration applies in Reference mode. Numerical changes, including smoother switching, are engineering refinements. No matched recordings or new independent hardware measurements were established for the remaining circuits. None of the models is certified as an exact replica.


## Native REAPER verification

All 38 slots were rendered individually before and after installation at 48 kHz. The one-second stereo test used 997, 73 and 12,000 Hz tones with a 20 dB channel offset, an initial quiet segment and a quiet tail. Controls were selected to exercise each slot. No render returned silence or nonfinite audio. The largest RMS change across frames 13,000–25,999 was +0.161 dB in A-Range EQ. The other 37 were within 0.022 dB at these particular settings. These are regression checks, not a measurement of hardware error.

Separate 48 kHz impulse renders used a 0.09 peak at frame 12,000 with 24-bit output. Values below are in dB.

| Setting | Frequency | Before | After |
|---|---:|---:|---:|
| Stressor 1:1, audio HP | 30 Hz | −12.00 | −12.00 |
| Stressor 1:1, audio HP | 65 Hz | −2.53 | −3.00 |
| 550A +9 dB, 7 kHz shelf | 7 kHz | +8.25 | +8.25 |
| 550B +9 dB, 7 kHz shelf | 7 kHz | +4.50 | +8.18 |
| 1073 +10 dB high shelf | 18 kHz | +7.07 | +6.75 |
| 610-A +3 dB high shelf | 18 kHz | +2.38 | +2.28 |
| Abbey −10 dB treble | 18 kHz | −8.93 | −7.76 |
| ISA 8.2 kHz LP | 8.2 kHz | −3.01 | −3.01 |
| ISA 8.2 kHz LP | 18 kHz | −36.50 | −22.06 |
| 80 80 Hz HP | 80 Hz | −3.01 | −3.01 |
| A-Range 25 Hz HP | 25 Hz | −3.01 | −3.01 |

The ideal third-order Butterworth low-pass magnitude at 18 kHz with an 8.2 kHz cutoff is about −20.5 dB. This is a circuit-model comparison. No new analog ISA sweep was available.

