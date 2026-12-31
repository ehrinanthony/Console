# Console shared tape and live electronics

This pass updates the Console JSFX and Lua controls. The offline HTML previews and Python listening models are earlier research snapshots. The JSFX is generated from live.jsfx.in, live_fit.json, circuits.json and the profile data by export_live.py. The project keeps the previous slider order and adds a hidden reel identifier.

## Operating the shared machine

Select **In** on each strip, then **Tracks → Assign** and the same shared number. Select adjacent slots. Switch **Adjacent Bleed** on once for the group. Mix and Transport also show **Bleed**. On a pre-update project, toggle it off and on in Console to initialize the reel ID. Independent tracks retain stereo crosstalk. Use **Repro** to hear the return.

- The exchange uses direct neighbors only. A mono assignment publishes the average of both channels to one slot. Stereo publishes separate left and right slots. Only the outside edges receive from the next strips. An empty slot interrupts the path. The code never sends a received signal back through the exchange.
- The signal is sampled after record, tape, playback EQ and transport, before noise, decoding, output trim, dry blend and track fader. Input monitor and a low mix setting can mask a strip's own return while it continues to print signal to the shared reel. Use **In** bypass or unassign it to stop that feed.
- Each shared reel has a saved identifier. The eight group numbers select distinct ring buffers. Members check the reel ID, machine, mode, adjacent physical slot, frame timestamp and source activity. Input FX, take FX and inactive project tabs are excluded using [host placement](https://www.reaper.fm/sdk/js/advfunc.php). The negative control used a deliberately different reel ID. Concurrent playback of two copies of a project was not separately tested.
- In the active project the cross-track path operates during playback and recording, for host blocks through 4096 samples. The delay is the largest supported processing block encountered while engaged, plus the machine latency. The [JSFX delay declaration](https://www.reaper.fm/sdk/js/vars.php) compensates the output. In the tested 1024-sample configuration at 44.1 kHz, Studio reported 1031 samples and Physical reported 1251. Stopped input monitoring does not exchange tracks.
- Console temporarily sets [no anticipative FX](https://www.reaper.fm/sdk/reascript/reascripthelp.html) on participating tracks and records which flags it owns. It restores those flags on Console bypass, unassignment or switching Bleed off. Turn Bleed off before manually deleting an instance. Direct FX edits, copying a strip with its slot occupied or inserting other high-latency processing can break synchronization. Render the participating tracks together. Offline and isolated stem rendering were not verified.

## Circuit modeling choices

Each profile has complementary bilinear record and replay shelving networks around the nonlinear tape path. The time constants provide turnover points. The bounded gains are effective fits to the complete path. Standard flux curves alone cannot determine the individual amplifier gains. The record and playback stages have separate smooth overload limits. The J37 retains an asymmetric term. The nonlinear residual is oversampled twice and retains its magnetic state in Physical mode. B77 HS and B215 have additional level-dependent bandwidth. A separate low-frequency spread term and high-frequency pickup term color each adjacent feed. Their combined response is normalized at the reference frequency. The 388 uses a small post-decoder residual to approximate its measured dbx-on isolation.

The model is a circuit approximation. It does not solve every schematic node, transformer, bias oscillator, head winding, Dolby IC or component tolerance. The fitted ceilings, leakage slopes, head geometry and separation values without a matching test are estimates. The [measurement handbook](https://studylib.net/doc/18711843/audio-measurement-handbook) describes strong variation with frequency. [MRL's EQ overview](https://mrltapes.com/pages/equalization-fundamentals.html) and [Studer's standards table](https://www.reeltoreel.nl/studer/Public/Products/Recording_Analog/A827_MCH/Brochures/A827_MCH_Specs_OrderInfo.pdf#page=2) inform curve selection. The latter is a standards reference for another machine.

| Machine | Selected HF turnover constant | Raw separation target | Evidence and uncertainty |
|---|---:|---:|---|
| Studer A800 | 50 µs | 46 dB | 15 ips NAB setup. Separation estimate. |
| Studer A820 | 17.5 µs | 60 dB | Half-inch 30 ips setup. Separation estimate. |
| Ampex ATR-102 | 17.5 µs | 60 dB | Extended LF version. [Electronics limits](https://ampex.sufficiently.com/files/Ampex_ATR-100/ATR-100-1-MASTER.pdf#page=33) constrain headroom. Separation estimate. |
| Studer J37 | 35 µs | 45 dB | [Manual](https://www.thehistoryofrecording.com/Manuals/Studer/J37_Op_Serv.pdf#page=7), both tracks recording. |
| Ampex MM-1200 | 50 / 17.5 µs | 50 dB at 500 Hz | [16-track specification](https://www.thehistoryofrecording.com/Manuals/AMPEX/AMPEX_MM1200_Manual.pdf#page=23) at both speeds. |
| Revox B77 HS | 35 / 70 µs | 50 dB | IEC assumption, separation estimate. [HS high-level review](https://rcaudio.rclabs.com.br/library/docs/Schematics%2C%20Service%20Manuals%20and%20Catalogs/Revox/Revox-B-77-Review.pdf#page=1). |
| Tascam 388 | 50 µs | 55 dB | [Manual pp. 44–45](https://reel2reeltexas.com/Tascam388Manual.pdf#page=44), 75 dB with dbx. |
| Nakamichi Dragon | 70 / 120 µs | 40 dB | [ZX/SX and EX EQ](https://www.richardhess.com/manuals/Nakamichi/nak_Dragon_Service_Manual_hi_res.pdf#page=83). Separation estimate. |
| Revox B215 | 70 µs | 59 dB | [Audio tables I–III](https://www.worldradiohistory.com/Archive-All-Audio/Archive-Audio/80s/Audio-Best-Of-Vol-I.pdf#page=92), same-direction separation, HX-S bandwidth. |
| Tascam 244 | 70 µs | 45 dB | Raw estimate, cassette dbx topology assumed. |
| Tascam 424 MkIII | 70 µs | 55 dB | [Recorder specification](https://www.tascam.eu/en/docs/424mkIII_manual.pdf#page=45), 55 dB minimum used as a target at both speeds. |
| Sony WM-D6C | 70 µs | 36 dB | Metal configuration, separation and battery-limited headroom estimated. |

## REAPER measurements

The two-track test put a sine at −18 dBFS peak on one channel and measured RMS on a silent neighbor. Raw separation uses NR off. All 18 configurations landed within 0.1 dB of their selected separation target at 1 kHz except the MM-1200, tested at its specified 500 Hz. This checks implementation of those targets, not agreement with an independent hardware unit. Automatic NR tests used 315 Hz on the Dragon, 400 Hz on the B215 and 1 kHz elsewhere. H3 is third harmonic divided by fundamental, not total harmonic distortion.

- 388 separation measured 55.00 dB without dbx and 75.04 dB with dbx. Its dbx H3 was 0.498% at nominal and 3.005% at +15 dB.
- Dragon EX-II, SX and ZX each reached approximately 3% H3 at their respective high-level test points. Nominal H3 measured 0.351%, 0.882% and 0.397%.
- B215 without NR measured −2.99 dB at 16 kHz relative to 1 kHz at nominal. B77 HS at +8 dB measured −0.98 dB against the published −1 dB target.
- In a six-track test the A800 tone reached both neighbors at roughly −46 dB. It stayed below the test threshold across an empty slot, in another group, at an intentionally wrong ID and after bypass. A stereo source with only its left side driven reached the left neighbor without propagating through the silent right slot.
- See live-results.json for measured levels, including every configuration. The extra test arrays contain bleed relative to source in dB, H3 in percent and output relative to nominal in dB. The routing RMS arrays are successive stereo channels. check_live.py accepts the two REAPER test logs to repeat the numerical checks.

