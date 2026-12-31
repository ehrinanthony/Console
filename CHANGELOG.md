# Changelog

## 7.0 — 2026-12-31

- The Windows x64 edition includes 88 native CLAP processors and Console Tape with shared decks and adjacent-track bleed. Back up older Console JSFX before installing. The installer removes matching legacy effects and existing projects do not convert automatically.
- The cross-platform configuration archive includes 88 JSFX processors without the shared Tape deck. Use separate REAPER resource folders for the two editions.
- Added native build instructions and automated builds for Windows x64, macOS universal and Linux x64.

- Each send has a Pre button in all ten Sends views and in the 3-Band Splitter. Turn it on for pre-fader, post-FX audio or off for post-fader audio.

- Added the stock JS 3-Band Splitter to Custom Effect channels. Drag a destination to move its send, Shift + Drag to add another, or Alt + Click a destination to remove that send.

- Added Narrow Fader to the channel menu in all ten modes. The stereo LED rows match Console’s peak meters. Enlarged the 2448 fader cap in both widths.

- Refined the nine stereo compressor models using hardware recordings and measurements. The panels share the strip background and grey/yellow controls. Vari-Mu retains its original FX identity.

- Custom adds nine linked stereo compressors for channels and buses. The header reads Compressor, and each slot menu sorts by the visible model name, including Pul-Q.

- Mixer redraws reuse insert locations within each frame and skip redundant processing checks during drags. Meter values and automation remain live.

- The channel strip developed for Ehrin, now called Custom, combines 80 gain, 4000 filters, compression and 2448 A/B EQ. Its bus uses the 4000 compressor with Brown EQ.

- 737 adds a shared input and bus strip with native mixing controls, stereo peak metering and a track-colored nameplate. The 737 master shares Console's Cockos loudness meter and standard Plugins, Sends and Routing controls.

## 6.48 — 2026-12-17

- Knob and fader drags apply before each redraw. Console reuses fonts across strips.
- Selecting a track centers it in the scrolling area when space allows. The master and pinned strips stay fixed. Manual scrolling remains available until the next selection.
- The audio effects are unchanged from the original 6.47 release.

## 6.47 — 2026-12-15

- Select a track in Console, the native mixer or the arrange view to follow it across all three views.
- Drag a name strip to reorder a track or a selected group in the project. Hold near an edge to scroll, release at the green line to move or press Escape to cancel. REAPER Undo reverses the move.
- Use the arrow on an armed track to choose its input. The rest of the name strip handles selection and dragging.
- Right-click Solo to toggle Solo Defeated. Use Shift with the mouse wheel to scroll by nearly a full mixer page.

Master and pinned Sub-Masters stay fixed in Console. Track visibility and folder grouping preferences still apply.

## 6.46 — 2026-12-10

- SSL fader index aligns with its dB scale at different strip heights.
- SSL low-pass increases clockwise from 3 kHz to 20 kHz; added HP/LP symbols.
- Console follows REAPER's Group Folders To Left preference live.
- Refined ISA buttons, artwork, control placement and meter readouts.
- Added cross-platform configuration archive packaging with payload/hash checks.

## 6.45 — 2026-12-05

- Implemented working Mode 80 gain, color, EQ, high-pass and bus compression.
- Combined 4000 channel compressor/gate and EQ, with saved EQ Pre switching.
- Separated input/gain and filters for 80, 2448, A-Range and ISA.
- Bus processing defaults to saturation/gain, filters, compressor, EQ.
- Migrates settings and parameter envelopes; preserves bypass and supports rollback.
- Verified native audio equivalence in both 4000 orders, split-filter equivalence,
  control bindings, stage ordering, automation migration and failed-insertion rollback.

## 6.44 — 2026-12-05

- Top buttons ordered 4000, 80, 610, 2448, A-Range, ISA.
- Native channel menus include Mode with all six choices and a current-mode check.
- Each channel can use its own managed effects and panel appearance.
- Top mode buttons reset all channels, even when clicking the selected mode.
- Removed Mode from the empty-space menu.
- Mixed-mode rendering, control linking, artwork caching and rollback support.
- Shareable Windows package, complete installer payload, MIT license and source archive.

Earlier engineering changes are recorded in `Package/Read Me.txt` and
`Package/Processing Notes.md`.
