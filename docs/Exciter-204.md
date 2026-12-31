# Console 204 Exciter + Big Bottom

With playback stopped, right-click **EQ** on a Custom channel or bus and select **Exciter**. The six controls use the standard EQ panel. The In button bypasses both banks. The same processor is available as **JS: Console EQ - Exciter** in REAPER.

The [Aphex Model 204 manual](https://cf3.zzounds.com/media/Aphex_204_user_man-5a79a13d66397ca7267da7268c9c4c1b.pdf) describes two parallel returns in sections 2 and 4. Console uses shared stereo controls with independent left and right detector histories. The dry path stays at unity. Start with headroom because either return can increase peak level. Process Out fades both returns to zero.

| Control | Initial | Function |
|---|---:|---|
| Big Bottom Drive | 50% | Sets the low band's drive into a soft gain envelope |
| Big Bottom Tune | 110 Hz | Selects the 50–190 Hz low-pass corner |
| Big Bottom Mix | 12% | Adds the phase-shaped bass return |
| Exciter Tune | 3 kHz | Selects the 800 Hz–6 kHz high-pass corner |
| Exciter Harmonics | 20% | Sets nonlinear detail, with a small contribution even at minimum |
| Exciter Mix | 20% | Adds the high-frequency return |

The bass approximation combines low-pass and band-pass signals with 6 ms attack and 145 ms recovery. A pair of fast and slow followers emphasizes transient harmonics on the treble return. Its asymmetric nonlinearity uses first-order antiderivative averaging. Filter damping, phase, drive law, timing, harmonic balance and pot tapers are estimates. This is an independent behavioral model with no measured optical cell curve or component-level reconstruction.

## Recording comparison

[AMAZONA's Model 204 review](https://www.amazona.de/test-aphex-aural-exciter-204/) supplies three original and processed MP3 pairs. For each pair, downmix to mono, offset by the strongest absolute cross-correlation, trim to common duration and integrate Welch spectra over ten bands. Subtract the 500–1500 Hz change to reduce level bias. Values below are changes in dB for reference / model. These are tuning examples, with unknown hardware settings, lossy encoding and imperfect alignment. They cannot establish waveform accuracy or an independent validation score.

| Pair | 55–90 Hz | 90–140 Hz | 3–6 kHz | 6–10 kHz |
|---|---:|---:|---:|---:|
| Drums | 7.45 / 6.27 | 4.84 / 4.46 | 1.71 / 1.66 | 3.37 / 3.14 |
| Funk loop | 7.42 / 6.99 | 4.97 / 4.86 | 2.24 / 1.84 | 3.43 / 3.27 |
| Processed loop | 13.46 / 13.19 | 7.99 / 8.49 | 1.75 / 1.18 | 3.27 / 2.86 |

The first two use 50% Drive, 75 Hz Tune and 75% bass Mix. The third uses 85%, 57 Hz and 100%. All use 4.3 kHz Tune, 20% Harmonics and 65% treble Mix. These deliberately strong settings are for comparison. The separate original drum audition uses 50%, 75 Hz, 55%, 4.3 kHz, 45%, 65% and is RMS matched after rendering.

Run `python -X utf8 tests/exciter204_audio.py` with Console's Zig numeric host. An optional directory argument containing the six numbered MP3s enables the recording comparison with SciPy and SoundFile. Reference audio is excluded from releases.
