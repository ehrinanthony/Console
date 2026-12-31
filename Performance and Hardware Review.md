# Console 6.48 performance and hardware review

## Original performance pass

The package retains all 74 effect paths, every slider declaration, the 37 Custom slot choices and the existing quality settings. The standalone and legacy processors remain available for project recall. Custom bus ReaEQ is a separate Cockos processor.

- Mixer drawing shares FX identity and selected control reads within one frame. Edits always resolve against the live chain. Horizontal scrolling searches the stored strip positions and visits only the visible range plus the pinned bank and master. The selection scan runs when selection or layout changes.
- The two artwork caches use direct track lookup and bounded eviction. ATB reuses the upper panel while its needle, sends and bus controls remain live. Custom compares candidate artwork using one snapshot of the controls. Its ReaEQ graph retains the 153 response points until a band changes. The ATB 1176 shows nominal timing and ratio in tooltips. The 4000 Pink midrange tooltip includes the switched frequency.
- Custom Brown, Black and Pink EQ bypass the unrelated dynamics code and detector file. The G-Bus runs its detector and resampler with the original 24-sample dry EQ delay, omitting the EQ solve and correction convolution. Abbey slots and the ATB EQ omit unrelated signal stages. Fixed API modules no longer issue repeated visibility commands.
- The classic compressors keep the detector history required by their actual modes. Feedback limits move to control changes. The 1176 and LA-2A reuse circuit constants. The 160 skips the overload calculation in its linear range. The EQP-1A skips the initial 60 ms of identical coefficient calculations while retaining subsequent ramps.

## Verification

REAPER 7.86 rendered one synthetic project with 74 staggered stereo tracks before and after the edits. Each effect received a 220 ms two-level stereo tone and seeded noise, with visible controls set near 68% of their raw span, rounded to available steps. Track attenuation of 40 dB after FX prevented clipping at the 24-bit export. The first unattenuated trial clipped and was excluded. Comparison covers the master render at each rate. It cannot reveal differences below the quantization floor or prove parity for every possible chain or setting.

| Sample rate | Stereo frames compared | Different PCM samples |
|---|---:|---:|
| 44.1 kHz | 1,297,422 | 0 |
| 48 kHz | 1,412,160 | 0 |
| 96 kHz | 2,824,320 | 0 |

The separate [automation comparison](tests/slot_automation_audio.py) translates the JSFX math into native code. Sixteen processors ran 240 blocks each per rate with parameter changes every third block, alternating silence and three noise levels at 32, 127, 256 and 1024 samples. All 48 comparisons had zero maximum absolute sample error. This host does not simulate REAPER scheduling. The split-stage test also passed 12 channel and three bus-order comparisons.

| Mock display, 12 tracks | FX metadata reads before → after | Parameter reads before → after |
|---|---:|---:|
| 4000 | 336 → 168 | 336 → 336 |
| 1073 | 348 → 108 | 240 → 120 |
| 2448 | 360 → 168 | 300 → 300 |
| Custom | 96 → 96 | 108 → 108 |

The [168-track mock](tests/ehrin_load_check.py) exercises idle frames, wheel input, drags, external track changes and 4K drawing. These call counts measure the test workloads. Playback still refreshes meters and polls for automation. Stopped inputs, routing, scrolling, selection changes and overlays can require new frames.

## Hardware checks by view and module

Published settings establish nominal positions. A control match cannot establish the sound of a particular unit. No physical unit was captured during this review. The [processing notes](Package/Processing%20Notes.md), [classic circuit references](research/classic-consoles/README.md) and [Custom circuit notes](tools/custom_sources/README.md) distinguish circuit calculations, previous measurements and estimated parameters.

| View | Controls and Custom modules checked | Limits |
|---|---|---|
| Custom | Seven gain, six filter, twelve compressor and twelve EQ choices. ReaEQ replaces gain and filters on a bus. The native output strip retains loudness controls. | ReaEQ preview uses an analog magnitude approximation. The gain controls use drive compensation. |
| 610 | 610 gain, [610-A](https://help.uaudio.com/hc/en-us/articles/17475989779860-UA-610-Tube-Preamp-EQ-Collection-Manual) 100 Hz and 10 kHz switches, [176](https://help.uaudio.com/hc/en-us/articles/15707665525780-UA-175-B-176-Tube-Compressor-Collection-Manual) ratios of 2, 4, 8 and 12. | Tube operating points and gain-cell distortion remain estimates. |
| 737 | Track controls, meters and bypass recall. The [Avalon manual](https://www.avalondesign.com/manuals/Vt737sp_Manual_2016.pdf) describes physical processing sections. | The upper sections are artwork. Adding a processor here would change the established bypass behavior. |
| 1073 | Gain, filter and EQ match the [1073](https://www.ams-neve.com/wp-content/uploads/2021/08/1073_1084_user_manual_issue_5_1-1-.pdf) switch sets. [2254](https://www.ams-neve.com/outboard/limiter-compressors/2254-r-mono-limiter-compressor/) ratios and four recovery choices agree. | Nominal presence network and reduced feedback model. No standalone limiter section. |
| 2448 | 2448 drive, [15-point 550A](https://apiaudio.com/product/550a-50th-anniversary-edition/), independent band-pass, [550B](https://apiaudio.com/docs/files/AXS_user_2020-01-09.pdf#page=26) frequency sets and [2500](https://apiaudio.com/docs/manuals/2500_user_18-06-18.pdf) attack, release and detection controls. | The 550A follows the five-position revision. The 550B bandwidth and 2500 weighting need measured curves. |
| 4000 | Jensen gain, Brown, Black and Pink filters and EQ, [channel dynamics](https://www.solidstatelogic.com/assets/uploads/downloads/Revival%204000%20User%20Guide%20V1.1.pdf#page=22) and [G-Bus](https://support.download.solidstatelogic.com/G-Series%20Bus%20Comp/G-Series%20Bus%20Compressor%20User%20Guide.pdf). The [82E242 engineering change](https://www.ka-electronics.com/images/SSL/ssl_82E242_eco.pdf) supports Black Q up to 4.5 and ±15 dB shelves. | The [later X-Rack](https://www.solidstatelogic.com/assets/uploads/downloads/mynx/XLogic_X-Rack_E_Series_EQ_Module.pdf#page=6) differs. Original console markings were retained. Detector linking and individual transformer loading remain uncertain. |
| A-Range | Gain, four EQ bands and six [stackable filters](https://tridentaudiodevelopments.com/wp-content/uploads/2022/02/A-Range-500-User-Manual.pdf). The [period CB9146 listing](https://www.worldradiohistory.com/Archive-All-Audio/Archive-Studio-Sound/80s/Studio-Sound-1981-03.pdf#page=52) agrees on 20 µs–200 ms attack, 25–500 ms release and 1–20 ratio. | Band interaction and FET distortion need hardware sweeps. |
| Abbey | Gain, compressor and EQ. The [TG12345](https://www.abbeyroad.com/news/redd-emi-tg12345-console-plugins-compared-waves-audio-x-abbey-road-studios-2573) uses two dynamics slopes and six recovery settings. Tested all six recovery positions. | Mk I EQ and later amplifier drawing are combined. Treble Q, loading and trims are estimates. |
| ATB | Series 80 LRAB preamp, EQ and separate bus 1176. The [80B guide](https://tridentaudiodevelopments.com/wp-content/uploads/2021/11/80b-Manual.pdf#page=7) corroborates the 100–1500 Hz and 1–15 kHz mid bands. | Both ATB and Custom use the 80 Hz high-pass shown on the Toft input strip. Custom ATB is EQ only. |
| ISA | Gain, filters, ISA 110 switched shelves, multiplied mids and 130 ratio, attack and release. Compared against the [Focusrite control guide](https://fael-downloads-prod.focusrite.com/customer/prod/s3fs-public/downloads/fortesuiteuserguide0.pdf). | The guide describes software controls. Transformer loading and compressor timing need independent measurements. |

### Other Custom choices

- [1176](https://media.uaudio.com/assetlibrary/1/1/1176ln_manual.pdf) timing spans 20–800 µs attack and 50–1100 ms release. The tests check slopes, timing direction and All mode. FET calibration and bias remain estimates.
- [LA-2A](https://help.uaudio.com/hc/en-us/articles/215779663-A-History-of-the-Teletronix-LA-2A-Leveling-Amplifier) retained 45.9% of settled reduction after 60 ms in the test. The longer exposure released more slowly. Optocell tolerances remain unmeasured.
- [160](https://adn.harmanpro.com/product_documents/documents/604_1324058562/160-161%20Owners%20Manual_original.pdf) measured 14.94, 5.02 and 2.98 ms at 48 kHz for 10, 20 and 30 dB steps. The test uses 63% of settled reduction. The detector and VCA use reduced equations.
- [EQP-1A](https://pulsetechniques.com/products/eqp-1a) retains all three switch banks and interacting boost and cut. At 48 kHz, equal low boost and attenuation settings of five at 60 Hz produced +4.19 dB at 60 Hz and −2.51 dB at 1 kHz. Makeup-stage behavior remains approximate.
- A later [Stressor revision](tools/custom_sources/README.md#stressor) changes the compressor response and adds two controls. New Custom strips now start empty, including the optional Bus EQ. The original benchmarks predate those changes.

## Offline timing

Median milliseconds for one second of 48 kHz stereo noise, 24 alternating measured runs per version after warmup. These are translated arithmetic timings at one control state. Differences near zero are inconclusive. ASIO playback CPU, plug-in loading and dropouts were not measured.

| Processor | Before, ms | After, ms |
|---|---:|---:|
| custom_comp_130 | 2.974 | 2.081 |
| custom_comp_176 | 1.754 | 1.604 |
| custom_comp_2254 | 2.871 | 2.734 |
| custom_comp_2500 | 3.591 | 3.592 |
| custom_comp_9146 | 2.582 | 2.452 |
| custom_comp_Abbey | 2.348 | 1.910 |
| custom_comp_1176 | 22.549 | 21.959 |
| custom_comp_LA-2A | 6.606 | 6.617 |
| custom_comp_160 | 7.096 | 5.988 |
| custom_eq_EQP-1A | 2.845 | 2.793 |
| custom_eq_Abbey | 1.131 | 0.975 |
| custom_gain_Abbey | 3.911 | 3.632 |
| custom_eq_ATB | 2.642 | 2.665 |
| custom_eq_550A | 3.787 | 3.673 |
| custom_eq_550B | 3.092 | 2.809 |
| console80_sub | 8.756 | 8.642 |
