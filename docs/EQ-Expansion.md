# Console EQ additions

Choose BAX, 560, UV or Envelope from the Custom EQ selector. Each uses the existing EQ In switch. All four use shared settings for left and right. The floating FX windows use Console's panel and automation system. Shift gives fine control and double-click resets a dial or fader.

## BAX

The [Dangerous Music manual](https://www.dangerousmusic.com/s/BAX-EQ-Manual-v6.pdf) shows the shelf families on printed pages 5 and 7. The 74 Hz mark sits near the low-frequency shoulder. The model uses a midpoint around 163 Hz there, with a maximum asymptote near 6.1 dB. High shelf markings sit near the midpoint. The knobs have half-decibel steps up to ±5. Both cuts have an Out position. The high cut approximates the ultrasonic settings by matching the analog response at DC, one quarter of the sampling rate and Nyquist. Left and right level pots are ganged in Console.

## 560

The [API 560](https://apiaudio.com/product/560-graphic-eq/) and [front panel guide](https://www.barryrudolph.com/recall/manuals/api560.pdf) specify octave centers, ±12 dB and extra resolution near the detent. The center half of the travel covers ±4 dB. The model cascades ten reciprocal peaking filters. Q increases from 0.55 to 1.81 with gain magnitude. This is an estimate of the proportional-Q law. Adjacent bands overlap, and settings accumulate in dB. Allow headroom when boosting several bands.

## UV

The [SSL hardware guide](https://solidstatelogic.com/assets/uploads/downloads/500_UltraViolet_User_Guide.pdf) labels HMF from 600 Hz to 9 kHz in both its panel diagram and operating instructions. The [product page](https://www.solidstatelogic.com/products/uv-eq) lists 400 Hz at the low end. Console follows the guide. Focus doubles the indicated mid gain to ±18 dB and narrows the filter. Automation retains the original ±9 dB pot values. The 0.5–2.5 Q range, fourfold Focus multiplier and shelf shapes are estimates. The 18 dB/octave HPF uses a third-order Butterworth response.

## Envelope (elysia nvelope)

The [elysia description](https://www.elysia.com/nvelope/) and [operating manual](https://www.zenproaudio.com/content/manuals/elysia-nvelope.pdf) describe the three modes. Click Mode to cycle through them.

- Full Range applies attack and sustain to the whole signal. Freq A attenuates bass in the attack detector. Auto Gain reduces level as positive Attack increases. Freq S has no effect.
- Dual Band applies attack above Freq A and sustain below Freq S. The two regions can overlap or leave a gap. Auto Gain has no effect.
- EQ turns Attack and Freq A into a high shelf, and Sustain and Freq S into a low shelf. Auto Gain has no effect.

The detector compares fast, medium and slow envelopes. Timing, crossover shapes and Auto Gain compensation are design estimates. Both channels share a detector to preserve stereo balance.

## Validation and limits

These are original digital approximations based on published specifications and response plots. No paired hardware captures or complete production schematics were available for calibration. The models omit transformer saturation, amplifier clipping, noise and component variation. The panels reuse Console artwork conventions and compact the physical controls. The printed reference scales are approximate.

Run `python tools/panels/bake.py --eq-expansion` then `python tools/custom_modules.py` after changing the artwork or controls. With NumPy and Zig available, `python tests/eq_expansion_audio.py` exercises the shipped DSP through the numeric test host at 44.1, 48, 96 and 192 kHz. Set CONSOLE_ZIG to the compiler path when needed. These tests check implementation behavior. A hardware comparison still requires calibrated sweeps and level-matched recordings.
