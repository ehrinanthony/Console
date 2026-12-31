# The Mic

The Mic is a two-head portable cassette model. In Console choose **Tape → Cassette → The Mic**, then choose a profile. Click either side of the speed and stock display to switch profiles. The artwork and its meters are decorative. The channel VU, time display and controls below the deck are live.

| Profile | Stock | Source | Dolby B record | Dolby B playback |
|---|---|---|---|---|
| Normal | Ferric | Line | Off | Off |
| Chrome | Chromium dioxide | Line | Off | Off |
| Concert Master | Chromium dioxide | Mic | On | On |
| Concert Copy | Chromium dioxide | Mic | On | Off |

On the **Deck** page change Mic/Line, Limiter and Blend Mic. Battery appears in Physical mode. The master has Encode and Decode on Deck. Independent channels have these on Mix. Use the master for Follow Master channels. Switching profiles restores their source and codec defaults, turns the limiter off, resets Blend Mic to zero and restores a full battery.

**Blend Mic** takes a mono feed from channel 3 of the track carrying the effect. Route a mono send to that destination before increasing Blend Mic. The control opens four track channels where needed, leaves wider buses intact and adds the signal equally to both sides before limiting. It does not create sends. On shared machines, each strip reads its own channel 3 and uses the shared blend setting. Avoid feeding the same mic twice when summing separate strips.

## Evidence and limits

- The [service manual](https://archive.org/download/manual_550_SM_NAKAMICHI_EN/550_SM_NAKAMICHI_EN.pdf) covers the regulated drive on pages 3–4, electrical calibration on pages 8–9 and signal path and schematics on pages 31–32. The third mic preamp feeds the mix before Dolby processing. The peak limiter is per channel. Its alignment target is a 1 dB reduction on a 1 kHz +4 dB signal. The EEL probe measured 0.95–0.96 dB reduction at that point. Detector rates approximate the shunt circuit. The input model normalizes nominal line and microphone levels so switching sources is practical in a DAW.
- The [owner’s manual](https://www.opweb.de/pdf/nakamichi--550--user--ID14744.pdf) describes the switchable bias/EQ, blend input and battery operation. The 105 kHz bias oscillator is represented by the existing baseband bias model. No ultrasonic carrier is injected.
- [Hi-Fi Choice, issue 1, pages 74–75](https://www.worldradiohistory.com/UK/Hi-Fi-Choice/1975-1982/Hi-Fi%20Choice%20Iss.%20001%20Cassette%20Decks%201975.pdf#page=74) reports results for one sample. The two saturation curves are fitted to its ferric and chrome distortion points. At 48 kHz, synthetic 1 kHz tones at −18 dBFS peak and +4 dB relative to that yielded 0.949% and 2.997% THD for Normal, 1.499% and 3.397% for Chrome. At −20 dB relative input, 10 kHz gain measured −2.98 and −1.75 dB respectively. Weighted noise and wow/flutter specifications inform estimates. They have not been verified with matching weighting instruments.
- [JEMS transfer notes for Volume 18](https://www.queenconcerts.com/queenzone/1585976.html) document a chrome cassette recorded with Dolby enabled and transferred with it off. Concert Copy models that encode/playback mismatch in one pass. Neither concert preset simulates room acoustics, microphones, an additional copying deck or mastering. No concert audio was used.
- The mic stage, limiter timing, Dolby B response and low-battery effects are engineering approximations. Battery is a static condition control that adds drift, raises hiss when noise is enabled and reduces headroom near exhaustion. No matched dry and hardware captures were available to validate the complete signal path.

Run tests/the_mic_dsp_check.py with the local WDL test library to reproduce the synthetic tone tests. Console’s parameter indices 18–21 (zero-based machine selector) are the four portable presets. The existing profiles retain their original values.
