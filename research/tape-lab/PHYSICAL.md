# Tape Lab • Physical Mode

Start with **Tape Lab.html**. Press **Play Loop**, then switch between **Dry**, **Studio**, and **Physical**. The graph and THD readouts describe Studio. Each preview is separately RMS matched. Physical adds magnetic memory, noise, adjacent-channel coupling on multichannel renders, speed modulation and selected noise reduction. These are experimental behavioral models. All 12 machines and 18 configurations have both paths. No installed Console files were changed.

## Where matched material exists

| Machine | Reference and usefulness |
|---|---|
| Studer A800 | [RAK Studios](https://producelikeapro.com/blog/tape-vs-digital-at-rak-studios-man-woman-chainsaw-live/) describes simultaneous digital and 24-track Mk III, 15 ips, two-inch SM900 recording. This is the nearest documented A800 setup. [Sound On Sound](https://www.soundonsound.com/reviews/universal-audio-studer-a800-media) lists downloadable comparison mixes. [The session](https://www.soundonsound.com/reviews/universal-audio-studer-a800) used a 16-track Mk I with different electronics. |
| Ampex MM-1200 | [AES Pacific Northwest](https://pnw.aessections.org/2025/04/19/is-it-memorex-or-is-it-emulation/) describes a 24/96 session with several real machine levels and advertises WAVs. A800 and ATR-102 in this session are software. Availability of the linked files today is unconfirmed. |
| Ampex ATR-102 | [Hardware comparison](https://gearspace.com/threads/ampex-atr-102-anamod-ats-1-uad-waves-processed-files.654876/) includes a real half-inch two-track. [Level series](https://gearspace.com/threads/how-hot-to-tape-1-2-listening-test.1462052/) requires gain matching. Neither establishes the exact extended-LF heads in the response plot. |
| Studer J37 | [Digital and tape comparison](https://magicvinyldigital.net/2025/01/05/studer-j37-a-legendary-tape-recorder-how-pink-floyd-dire-straits-daft-punk-taylor-swift-norah-jones-sound-on-this-j37-recorder/) includes test graphs. Unknown flux and conversion paths limit fitting. |
| Tascam 388 and 424 | [Drum comparison](https://www.youtube.com/watch?v=Jp0w5Y9gGHQ) and [424 digital comparison](https://www.youtube.com/watch?v=V3EgXtyAvQs) provide listening leads. Mixer changes, tape stock and 424 revision need verification. |
| Tascam 244 | [Calibration demonstration](https://www.youtube.com/watch?v=vNCSR447M5o) helps identify alignment variables. No confirmed dry/return stems. |
| Studer A820 and Revox B77 | The search turned up other widths, speeds and demonstrations. No confirmed pair matching the half-inch 30 ips A820 or B77 HS. |
| Nakamichi Dragon, Revox B215 and Sony WM-D6C | Bench tables remain the useful anchors. No verified unedited dry and tape files with matching tape grade, direction and NR. |

These are source-page findings. No third-party music was fetched or analyzed. The public comparisons have not been verified for sample alignment or level equivalence. None of these 12 profiles has been fitted against a matched hardware waveform. A controlled test at matched level is still the priority, particularly for the 244, 424, Sony and A820.

## Measured timing experiment

The [Mikkonen, Wright, Moliner and Välimäki dataset](https://zenodo.org/records/8085482) contains paired recordings and timing metadata. Only the initial metadata range was read. The identified file was trajectory_3_.npy in MiniPulse100, Akai 4000D, Maxell, 7.5 ips, Test. The reader extracts the two integer arrays without executing pickle data. It checks the dataset layout and pulse intervals. No waveform or raw dataset is bundled.

There are 89,984 matched 100 Hz pulses, approximately 900 seconds. After differentiating the delay with a nine-point, cubic Savitzky–Golay filter and estimating spectra with Welch windows, apparent speed variation was approximately 0.123% standard deviation across thirds. A peak moved from 2.563 to 2.612 Hz while another moved from 7.764 to 7.739 Hz. Pulse quantization, reconstruction, filtering and the lack of standard weighting limit comparisons to published flutter ratings. No particular wheel is identified by these peaks. No Akai parameters were fitted to the 12.

An optional replay path inverts the timestamp map. A 30-second time ramp checked at 2,979 measured markers recovered the timeline within 0.0017 sample maximum error at 48 kHz. This tests numerical interpolation against the same timing points. It does not measure machine accuracy.

## Model changes

**Magnetic memory.** The nonlinear path now supports four [play operators](https://pmc.ncbi.nlm.nih.gov/articles/PMC10051722/) with different switching thresholds. Each follows the bounded magnetic response with a dead band and retains its state after reversal. Magnetic state is independent per track and preserved across overlapping oversampled blocks. The strength and thresholds are estimates. The B77 initially reached 0.158% nominal THD. Reducing its memory contribution brought that to 0.073% against the 0.07% review point. This is a rate-independent approximation. It does not solve the bias field, coercivity in physical units or tape-particle dynamics.

**Noise reduction.** A feedback compressor and complementary expander use the same encoded-domain RMS history, with shelving emphasis and different detector passbands for open reel and cassette. [The 388](https://en.audiofanzine.com/analog-multitrack-studio/tascam/388/) uses the Type I approximation. The 424 uses a [Type II topology](https://www.steampoweredradio.com/pdf/dbx/manuals/DBX%20Model%20140X%20Type%20II%20Noise%20Reduction%20Unit%20Manual.pdf#page=13). The 244 uses the cassette version as an assumption. For compatible stereo decks, B and C approximations implement one and two [sliding-band stages](https://www.richardhess.com/manuals/Dolby/Dolby__422.pdf#page=82). Detector time constants, shelf, thresholds and component values are provisional. Full Dolby spectral skewing, anti-saturation circuitry, IC tolerances and channel trims remain unresolved.

The new encode and decode blocks surround the tape, with hiss added before decoding. The 388 starts from its raw configuration instead of stacking a codec on its Studio dbx response. The B215 uses the published no-NR bandwidth before encoding and decoding, with an effective knee fitted to Dolby C data. A separate raw 244 distortion sweep is still missing. Changing NR can therefore change calibration quality.

**Mechanics.** Fill and thickness determine pack radii. Tape speed and estimated diameters determine rotation rates. Separate reel, capstan, pinch and filtered random terms produce a shared time map across tracks. The [ATR-100 transport](https://reeltoreeltech.com/ampex-atr-100-series-summary/) omits the pinch roller. The Dragon and B215 use two shaft components. [Transport spectrum background](https://medialibrary.dev/approfondimenti/bobine/aes-bobine-04-wow-flutter-velocita-en.pdf#page=7) motivates separate terms. Dimensions, wear and spectral weights are synthetic. Motion is normalized to an approximate unweighted scale, with estimated hiss and delayed neighbor leakage. Separate record and replay servos, motor starts, tape-end stops, azimuth correction and dropouts are not implemented. Pack fill clamps at its endpoint.

## Bench checks

See physical-results.json. The following are implementation checks and calibration targets. They do not establish a perceptual match.

- All 18 configurations produced finite output. All preserved a common stereo time map. Correlation of speed inferred from a 3150 Hz carrier with requested motion exceeded 0.98.
- The four codec paths recovered their inputs within 7 × 10⁻¹⁶ peak error when the tape stage was removed. The dbx compressor measured 2:1 over a 40 dB input range.
- An isolated decoder test with quiet white noise gave roughly 34.6 dB reduction for dbx, 8.7 dB for B and 18.2 dB for C. This is an unweighted simulation. The first dbx run gave 45.2 dB and the gain floor was adjusted to approximate the 424 manual's unweighted improvement.
- With motion and hiss disabled, 388 dbx THD reached 0.500% at 0 VU and 3.000% at +15 VU, both fitted. B215 H3 measured 0.138%, 1.144% and 2.924% near −10, 0 and +4.2 dB output, against 0.14%, 1.1% and 3%.
- Studio regression tests still pass. Physical tests use 48 kHz plus multi-rate smoke tests in verify.py.

## Reproduction

Run in the extracted lab directory. Python, NumPy 2+, SciPy and Numba are recommended. The timing script optionally reads a 512 KiB metadata range from Zenodo. Use new filenames for outputs.

```powershell
python tape.py 388_dbx in.wav studio8.wav --physical
python tape.py 424 in.wav four.wav --physical --nr dbx
python tape.py dragon in.wav metal.wav --physical --nr c
python tape.py b77 in.wav hs.wav --physical --steady --no-hiss
python tape.py mm1200 in.wav reel.wav --physical --wear 0.5 --position 0.7
python physical_tests.py
python timing.py --save timing.csv
python physical_tests.py timing.csv
python tape.py b77 in.wav external.wav --physical --timing timing.csv
python pairs.py original.wav tape-return.wav comparison.csv --channel 1
```

The external timing example deliberately substitutes Akai timing for the simulated transport. It is only for stress testing. Physical defaults to NR off except the 244, 388_dbx and B215. Use --nr off to bypass, --memory 0 to disable memory, --steady to bypass motion and --no-hiss to omit noise. Memory is a blend from 0 to 0.3. Wear ranges from 0 to 3. Position is initial take-up fill from 0 to 1. Use identical seeds, lengths and sample rates for repeatable transport.

For matched local recordings, pairs.py measures time offset, signed correlation, RMS gain and octave-band differences over 250 ms windows. It searches up to ±2 seconds initially and tracks within ±25 ms while locked. It ignores silent or weakly correlated windows. A synthetic 25 ms delay, inverted polarity and −6.02 dB gain were recovered across all 20 windows. Repeated tones and heavily processed mixes can cause ambiguous alignment. These descriptive measurements never overwrite the profiles.
