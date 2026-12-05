# Changelog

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
