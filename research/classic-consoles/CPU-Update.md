# Classic Console CPU Update for REAPER on Windows

## Install on this PC

1. Save your session and close REAPER.
2. Double-click **Install Console CPU Update.cmd** in this extracted folder. The installer verifies the five installed JSFX files byte for byte. For a portable REAPER install, copy the five JSFX files into the corresponding Effects/Ehrin Classics folder in its resource directory.
3. Reopen the same benchmark project or mix. The effect names and parameter numbers are the same. Your recorded automation and the selected API module use those existing parameters.

## Compare on the same session

Use the same playback range, quality mode, interface and buffer size as your original test. Monitor the same CPU field where you saw 78–90%, along with RT longest block. At 48 kHz and 1,024 samples, one block lasts 21.33 ms. Use the updated Benchmark Classic Consoles.lua beside benchmark-stereo.wav if you also want to compare the time required to create a new session. Choice 3 loads the API 2448 with a four-band 550B on each strip.

## Changes

All five EQs run their first four active filter sections using scalar coefficients and stereo state. Coefficient changes still use both filter banks during the short crossfade. The transformer solver stores the previous integration terms together, reuses the stiffness threshold, and stops Newton iteration when the correction has converged. Stable gain, trim and transformer mix settings skip the per-sample ramp calculations. Both Reference and Economy retain their previous controls.

The API uses a compact form of the same correction matrix and initializes it on first use. The flat EQ uses the original eight-sample delay. The benchmark script configures one strip and copies its settings to the other 167 instances. Each has independent filter state.

The CPU comparison includes 160 stereo inputs, eight submaster EQs and eight compressors, with 1,024-sample blocks at 48 kHz. The previous and optimized builds run on the same PC in alternating order. The audio comparison also exercises Reference and Economy, control automation, filter changes, both API modules and three sample rates. Results are in cpu-comparison.json. Offline CPU time measures the translated DSP and test harness. The REAPER Performance Meter is the final measure of available headroom.
