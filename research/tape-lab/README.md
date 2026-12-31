# Console Tape Lab

See [Physical Mode and paired recording research](PHYSICAL.md) for the second research pass, experimental DSP, source qualifications and reproducible tests. Studio remains the default. The measurements below refer to Studio unless indicated.

Open **Tape Lab.html** in Edge. The page is self-contained except for external research links. It starts with the Ampex MM-1200. Switch the speed while the 35 Hz signal loops, then compare the Dragon tape grades on the two-tone test. The dry and processed signals have matched overall RMS, so changes in the rest of the loop can affect the apparent level of an individual segment. Lower monitor gain before playing.

This is a standalone offline research implementation. The installed mixer, audio routing, factory presets and REAPER configuration are untouched. These are testable hypotheses about particular alignments. No machine has passed a direct comparison against matching dry and recorded hardware stems. The listening signals are generated test tones, decays and noise. Reference music has not been downloaded or used for training. The library contains 112 link entries pointing to 107 distinct URLs after ignoring page anchors, including 30 distinct YouTube links. Some are mirrors, related models, discussions or software comparisons. The links are discovery leads and can change. The measured evidence used in the code is identified below.

## What changed during research

1. The first pass used published frequency bands and distortion specifications. A tolerance interval does not define the actual shape within it. The estimated curves put the edges inside the specified ranges, with a provisional broad low-frequency rise on selected machines.
2. [Jack Endino's plots](https://www.thehistoryofrecording.com/Papers/Jay_McKnight/Response_Curves_of_Analog_Recorders.pdf) supplied four full response traces. Calibration came from the chart grid. The sample at each x is the median center of the red or blue trace. The fit uses alternate columns. The remaining columns show 0.013–0.027 dB RMS reconstruction error, up to 0.20 dB locally. This quantifies interpolation of those plots only. The original test, pixel scale, head alignment and machine-to-machine variation contribute additional uncertainty. Endino generally used 499 and sometimes 456. A formula cannot be assigned to every trace. Below the visible part of the MM-1200 30 ips trace, the low end is extrapolated.
3. [The Dragon reprint](https://www.worldradiohistory.com/Archive-All-Audio/Archive-HiFI-Stereo/SPECIALS/HiFi-Stereo-Review-1984-Tape-Recording-Guide.pdf#page=44) identified the actual 315 Hz distortion test. Fitting nominal and 3% points for each stock replaced a single assumed 400 Hz curve. At nominal the fitted H3 values are 0.35%, 0.88% and 0.40% for EX-II, SX and ZX. At the separate 400 Hz service check, the modeled ZX gives 0.399% THD, inside the 0.8% ceiling.
4. [The B215 lab tables](https://www.worldradiohistory.com/Archive-All-Audio/Archive-Audio/80s/Audio-Best-Of-Vol-I.pdf#page=92) allowed level and frequency to be separated. Table III was fitted at −10, −4, 0 and +4.2 dB output. The model gives 0.206% and 2.749% H3 at the withheld −8 and +4 dB points versus 0.22% and 2.7%. At +4.2 dB the fit still undershoots 3% at 2.873%. The response edges use the matching Dolby C column. Table IV then revealed a nonmonotonic distortion curve. Complementary filters on the nonlinear path improved the −10 dB behavior. The unadjusted 100 Hz comparison point is interpolation in a known table, not an independent machine test.

| Hz | Published H3 % | Before % | Revised % |
|---:|---:|---:|---:|
|50|0.24|0.158|0.240|
|100|0.17|0.140|0.170|
|400|0.14|0.135|0.135|
|1000|0.16|0.134|0.160|
|2000|0.08|0.134|0.080|
|4000|0.10|0.134|0.100|
|6000|0.24|0.126|0.239|

5. [The J37 test](https://magicvinyldigital.net/2025/01/05/studer-j37-a-legendary-tape-recorder-how-pink-floyd-dire-straits-daft-punk-taylor-swift-norah-jones-sound-on-this-j37-recorder/) changed the assumed valve symmetry and passband. Reading the bandpass chart against its labeled ticks gave approximately −2 dB at 30 Hz and −3.5 dB at 20 kHz relative to 1 kHz. The 1 kHz plot suggests H2 roughly 31 dB below H3. At an exploratory +2.5 dB drive the render gives 0.083% H2 and 3.014% H3, a 31.2 dB difference. The mapping to recorded flux remains unknown.
6. The [B77 HS test](https://rcaudio.rclabs.com.br/library/docs/Schematics%2C%20Service%20Manuals%20and%20Catalogs/Revox/Revox-B-77-Review.pdf#page=3) yielded 2.999% rendered H3 at +12.7 dB output, 333 Hz. The 16 kHz response at +8 dB is −0.99 dB against a −1 dB target. These are calibration checks. [The 388 specifications](https://reel2reeltexas.com/Tascam388Manual.pdf#page=45) supported a separate net dbx curve at nominal and +15 dB. Neither that curve nor the B215 response implements the noise reduction circuit.

## How to interpret the sound

At moderate levels the measured 16-track MM-1200 at 15 ips has a pronounced sub-bass lift. At 30 ips the same plot suggests much less deep bass and a distinct dip around 140 Hz. The stereo A820 shows a narrower lift near 45 Hz. The ATR-102 example has extended LF heads and a shallower contour. The B77 HS has unusually generous headroom in the reviewed setup. The cassette decks cannot be ranked by a single percentage because tape stock, noise reduction and test level differ.

The A800 and ½-inch A820 knees are the least supported professional estimates. The 244, 424, 388 and WM-D6C need more level sweeps before subtle differences can be attributed to their electronics. For the 244, prioritize the compression and recovery of its dbx path. For the 424, compare identical cassettes at both speeds. For the 388, separate mixer overload from tape saturation and repeat with dbx enabled. For the Sony, separate line and microphone paths. The 388 and 424 have the same nominal 1% target and share the same approximate knee. Their actual individual responses remain unresolved.

High-value listening leads include the [AES Pacific Northwest comparison](https://pnw.aessections.org/2025/04/19/is-it-memorex-or-is-it-emulation/), [ATR-102 level comparison](https://gearspace.com/threads/how-hot-to-tape-1-2-listening-test.1462052/), [388 noise-test discussion](https://homerecording.com/bbs/threads/white-noise-tests-on-tascam-38-388-teac-a2300.295904/) and [244 studio review](https://www.muzines.co.uk/articles/tascam-244-portastudio/2770). Check gain matching, tape stock, converter path and noise reduction before drawing conclusions. The A820 1-inch video and ATR-104 comparison do not validate the modeled half-inch configurations. The [Aalto dataset](https://zenodo.org/records/8085482) includes Akai and simulated data. No other machine's response was transferred from it.

## Render and reproduce

Python with NumPy and SciPy runs the DSP. Numba accelerates Physical mode and is strongly recommended. PyMuPDF is used only for optional trace extraction. Playwright, Edge and Pillow are used only by the page test. Use new destination names. The CLI refuses to overwrite an existing WAV.

```powershell
python tape.py mm1200 input.wav output.wav --drive 6
python tape.py dragon_II input.wav physical.wav --physical --seed 7
python verify.py
python listen.py
python check_page.py
```

Use tape.py --help for all 18 identifiers. Drive is in dB, with inverse gain at output. Nominal is a sine at −18 dBFS peak, a digital convention. Different machines have different operating flux and level references. A reference sine has RMS 3.01 dB below its peak. The offline renderer reads a whole WAV and writes float32, preserves length and sample rate, and does not limit peaks. Use headroom and pad tails. The reproducibility checks cover 44.1, 48 and 96 kHz. The program accepts 32–192 kHz. Content beyond Nyquist is unavailable.

The Studio model uses a 4× oversampled smooth compression curve, fitted from sine harmonics, with a complementary record/replay emphasis pair and minimum-phase response derived from magnitude. B215 has an additional offline zero-phase filter pair and B77 HS and B215 crossfade between spectral responses using a 100 ms energy estimate. Compression is instantaneous apart from filters and envelope tracking. This omits magnetic hysteresis, bias oscillator dynamics, head wear, phase measurements, full transport mechanics, Dolby/dbx encode and decode, automatic azimuth, print-through and mixer circuit behavior. [Chowdhury's physical approach](https://www.dafx.de/paper-archive/2019/DAFx2019_paper_3.pdf) is a useful comparison for future memory tests.

Physical mode adds magnetic memory, a modeled tape path and optional companders. Consult [the Physical Mode report](PHYSICAL.md) before interpreting its estimates. The B215 reverses polarity in Physical mode. Avoid parallel dry mixing without checking phase. No live Console routing is implemented.

The files profiles.json and sources.json follow the same machine order, with shared reading last in sources.json. The fields pct, hz and level specify the calibration objective, not necessarily a measured fact. The notes explain provenance. Additional variant overrides and multi-point objectives are in tape.py. The THD meter includes harmonics 2–9 below Nyquist. H3 is third harmonic relative to the fundamental. See verification.json for every result. To regenerate traces.json, run digitize.py with the archived eight-page Endino PDF linked above. The extractor uses that document's image object numbers.

## Getting beyond the published curves

Calibration.wav is a 59-second mono, 48 kHz diagnostic recording with two alignment chirps, 18 low-level response tones and 36 stepped-level tones. Keep monitor and headphone levels down or mute them. Route it at unity to the recorder. Set the actual operating level with a −18 dBFS peak reference and document the tape, alignment, track, speed, head configuration, record EQ, bias, noise reduction and converters. Preserve both tags, leave any automatic gain controls off and capture the playback plus a converter loopback separately. Use a fresh section of tape for each pass. Retain a second independent pass for validation.

```powershell
python capture.py comparison.csv --recording return.wav --machine mm1200
```

The analyzer uses the first channel and estimates start delay and mean speed from the chirps. It searches local spectral peaks and normalizes the gain difference at 1 kHz, −20 dB. H2 and H3 are estimates and can include nearby noise or modulation. Blank harmonics exceed the capture band. A delayed synthetic loopback at 1.001× duration was recovered with 0.074 dB worst level error. A model-to-itself run checked the CSV path. This does not test real flutter or dropouts. A matching capture is still required to validate the sound. For further refinement, add 3150 Hz speed runs, quiet leader, adjacent-track isolation, multitone intermodulation and short burst recovery tests, then reserve independent performances for blind, gain-matched listening.

