# Classic console DSP audition

This engineering preview contains five stereo channel effects and five companion stereo submaster compressors. The effects expose native REAPER parameter panels. The photographic guide in this package documents the panel layouts for subsequent mixer artwork.

## Audition in REAPER

1. In REAPER, choose Options > Show REAPER resource path in explorer/finder. Copy the entire Ehrin Classics directory from the archive's Effects folder into the resource folder's Effects directory. Refresh the FX browser.
2. Add a channel EQ from Console Lab to a stereo track. On its submaster add the matching EQ followed by the matching Bus effect. Alternatively, in the Actions list use New action > Load ReaScript to load and run Audition Classic Consoles.lua. It creates a new project tab with five empty input tracks routed to five submasters. Place a recording on one input for listening.
3. On the API strip use Module to switch between 550A and 550B. Each module has its own frequency, gain and shape controls. The 550A has a separate bandpass switch. The strip reports eight samples of latency in both modes.
4. Choose Reference or Economy on each channel and bus EQ using Transformer solver. On the API this also selects the correction-filter length. Use output trim to level-match when increasing input drive. For comparing EQ curves alone, turn Input transformer off. Use the same recording and comparable output levels when auditioning compressors.

## Sources and confidence

| Desk | What sets the DSP target | Open accuracy questions |
|---|---|---|
| Neve 8024 | 1073 input family and the D/10048 B211 presence network. Thirty switch/gain combinations compared with an independent ngspice AC circuit solve. Companion 2254 uses linked compression. | B211 uses nominal coil loss and an ideal amplifier. Shelves, transformer drive and diode bridge dynamics still need vintage-unit measurements. The channel is not a solved 1073 amplifier. |
| UA 610-A | Original Green Board shelf switches and a 176-style input-driven compressor. The archived 610 drawing identifies the transformers and tube stages. | The tube operating points, loaded shelf curves, interstage distortion and 176 gain cell are outstanding. |
| API 2448 | 648C channel context. Classic five-frequency-per-band 550A and four-band 550B. The A uses Tokyo Dawn's published 550A measurement fit for its bell widths and shelf turnover. The 2500 includes feedback/feedforward selection and sidechain weighting. | The 550B bandwidth and shelves use a nominal model. Independent multi-band hardware sweeps, bandpass slopes, transformer coloration and 2500 detector transients need verification. |
| Trident A-Range | Four EQ bands, independent filters, period CB9146 timing ranges and stereo linking. | Interaction between simultaneously boosted EQ bands, input saturation and FET gain reduction still need calibration. |
| Focusrite Studio Console | ISA110 ranges and filters, ISA130-style bus controls. Two published 50 Hz LL1538 distortion values set the transformer model's nonlinearity. | Those two points are calibration data. Winding configuration, loading, frequency-dependent distortion and the ISA130 dynamics need independent confirmation. |

### Source index

- Neve [console history](https://www.ams-neve.com/consoles/history-of-1073/), [1073 drawings including the B211](https://www.technicalaudio.com/neve/neve_pdf/1073-fullpak.pdf#page=11), [10468 replacement specifications](https://www.sowter.co.uk/specs/9145.php), [2254 schematic scan](https://www.scribd.com/document/372851812/2254-Sch), [2254R manual, later revision](https://www.ams-neve.com/wp-content/uploads/2023/01/2254R_User_Manual_Iss2_4-1.pdf).
- Universal Audio [610-A circuit drawing](https://pt.scribd.com/doc/212417633/Universal-Audio-610-A), [technical notes](https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/Universal-Audio-610-Notes.pdf), [610-A and B controls](https://help.uaudio.com/hc/en-us/articles/17475989779860-UA-610-Tube-Preamp-EQ-Collection-Manual), [175/176 documentation and schematics](https://www.sowter.co.uk/schematics/UA17567Litcomp.pdf#page=16).
- API [2448 manual](https://apiaudio.com/wp-content/uploads/2024/09/1608-II-and-2448_user_2023-09-25.pdf), [212L input](https://apiaudio.com/product/212l-mic-pre/), [550 revision archive](https://retrorecordingsxr.com/wp-content/uploads/manuals/api/API_550_Equalizer_Versions.pdf), [earlier 550 schematic and sales literature](https://retrorecordingsxr.com/wp-content/uploads/manuals/api/API_550_orig_sales_lit_w_schem.pdf), [Tokyo Dawn 550A measurement fit](https://docs.tokyodawn.net/slickeq-custom-models-guide/), [550B curves](https://www.barryrudolph.com/recall/manuals/api550b.pdf#page=2), [2500 manual](https://www.manualslib.com/manual/1657902/Api-2500.html).
- Trident [A-Range manual](https://tridentaudiodevelopments.com/wp-content/uploads/2022/02/ARANGE-Manual.pdf), [A-Range filter controls](https://help.uaudio.com/hc/en-us/articles/33542671805972-Trident-A-Range-EQ-Manual), [replacement input transformer](https://www.sowter.co.uk/specs/1478.htm), [vintage rack compressor photographs and identification](https://www.bn1studio.co.uk/shop/compressors/stereo/trident-stereo-limiter-compressor/).
- Focusrite [ISA110 manual](https://www.barryrudolph.com/recall/manuals/focusrite110.pdf), [Forte Suite dynamics reference](https://fael-downloads-prod.focusrite.com/customer/prod/s3fs-public/downloads/fortesuiteuserguide0.pdf), [Lundahl input transformer data](https://www.canford.fr/ProductResources/resources/L/Lundahl/LundahlCatalogue_20200514.pdf#page=16).

## Reading the test results

The earlier SSL Black/Warmth test placed its impulse at sample zero and lost the precursor during host latency compensation. Its original fit missed by 0.660 dB. These tests preserve half a second before the impulse, retain both sides during FFT alignment, and cross-check magnitude and phase against steady stereo tones at 44.1, 48 and 96 kHz. The 48 kHz API detent grid measures 670 individual settings against stated analog transfer functions. It does not measure production tolerances or simultaneous-band interaction on physical modules.

The JSON reports include the component circuit solve, ISA transformer fit, linked compressor steady-state checks and offline CPU timings. Timing uses 160 active stereo channels and eight stereo submasters with EQ and compressor, 48 kHz, 1,024 samples, one thread. The deadline is 21.33 ms. The offline test translates numeric JSFX operations and excludes REAPER scheduling, the audio driver, disk playback and the graphical mixer. Running the installed REAPER executable in this session returned Windows error 623. Actual ASIO headroom, native project recall, audition-script execution and the final mixer artwork remain unverified.
## Native playback test fixture

Load Benchmark Classic Consoles.lua from the Actions list, keeping benchmark-stereo.wav beside it. Choose a desk. The script builds a new 120-second session with 160 stereo media tracks, eight folder submasters, 168 Economy channel strips and eight compressors. The API fixture selects the 550B and activates four bands. Confirm the actual interface reports ASIO, 48 kHz and a 1,024-sample buffer in REAPER. Play the session and record RT CPU, longest real-time block and underruns from the performance meter. The script leaves playback and audio-device selection under operator control.
## Compressor and API EQ repair

For an existing Windows installation, close REAPER and run Install Console Repairs.cmd from the extracted folder. It copies and byte-checks six files in the standard REAPER resource directory. Existing project instances use the same filenames and slider numbers. In a portable installation copy the five Bus files and 2448-EQ.jsfx to Effects/Ehrin Classics in its resource directory. Reopen REAPER afterward.

All five compressor scripts and the API coefficient table now use ordinary decimal literals. The original offline checker accepted C-style exponent literals. Its parser now rejects those literals. Compressor gain reduction is reported to REAPER's track meter, and the API sets its eight-sample latency during block processing.

To run the host audio check, load Verify Classic Console Repairs.lua from the REAPER Actions list with benchmark-stereo.wav beside it. The script renders engaged and bypassed compressor takes and boost/cut takes in each API mode in a new temporary project. The result window shows changes in the rendered audio for all seven cases. REAPER's own native render has not been run from this workspace due to Windows error 623.
