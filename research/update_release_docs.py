from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=root/'Package/Read Me.txt'
s=p.read_text(encoding='cp1252')
s=s.replace('Ctrl+M again or Escape closes the custom mixer.', 'Ctrl+M again closes the custom mixer. Escape cancels edits/popups but keeps the mixer open.')
s=s.replace('Double-click an EQ/filter knob, or right-click a knob/fader, to edit inline.', 'Double-click an EQ/filter knob to restore its default. Right-click a knob/fader to edit inline.')
s=s.replace('click the Brown/Black selector.', 'click the black-dot selector beside EQ In.')
s=s.replace('The Brown/Black button changes the curves and ranges', 'The black-dot button beside EQ In changes the curves and ranges')
s=s.replace('without changing normalized knob positions. When replacing legacy ReaEQ, the', 'without changing normalized knob positions. Lit selects Black and changes the LF caps\nto black; unlit selects Brown. Stereo channels display separate L/R meters.\nWhen replacing legacy ReaEQ, the')
s=s.replace('The red-circle button arms recording.', 'The red Rec button arms recording and glows red while armed.')
s=s.replace('passed 25 rendered DSP cases', 'passed 29 rendered DSP cases')
s=s.replace('Pink shelf/Q shapes and compressor detector, knee and Auto timing require', 'Pink shelf/Q shapes and the full compressor detector, knee and feedback response require')
p.write_text(s,encoding='utf-8')
p=root/'Package/Processing Notes.md'
s=p.read_text(encoding='utf-8')
start=s.index('- [SSL X-Rack')
end=s.index('- [W3C Audio',start)
s=s[:start]+'''- [Original SSL 82E02 schematic](https://www.ka-electronics.com/images/SSL/ssl_82E02.pdf): original Brown circuit reference.
- [Original SSL 82E242 engineering change](https://www.ka-electronics.com/images/SSL/ssl_82E242_eco.pdf): Black shelves +/-15 dB, bells +/-18 dB; LF Bell Q 1.7, HF Bell Q 1.0; mid Q 0.5–4.5. It identifies Brown HF Bell Q as approximately 0.6. These values replace the later X-Rack targets previously used.
- [SSL 611 calibration instructions](https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/SSL/611-I_O-Module-Calibration.pdf): Pink mid bands reach +/-22 dB at narrow Q. Pink shelves retain +/-20 dB. The original 292 schematic is included as T82292.71 in the [4000G service manual](https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/SSL-4000G-Console-Service-Manual-v1_1.pdf). The full Pink circuit has not yet been translated into DSP.
- [Original SSL 82E27 timing schematic](https://www.ka-electronics.com/images/SSL/ssl_82E27.pdf): Auto uses 0.47 uF / 91 kohm and 6.8 uF / 750 kohm branches, with diode-open time constants 42.77 ms and 5.1 s. The implementation now models this ideal two-capacitor network, including coupled charging, using a closed-form matrix exponential. This replaces the provisional weighted fast/slow blend.
- [Original SSL 82E26 sidechain schematic](https://www.ka-electronics.com/images/SSL/ssl_82E26.pdf): reference for future full feedback-detector reconstruction. The current source driving the timing network remains a provisional dB-domain gain demand; nominal attack is converted to a charging resistance, rather than implementing the entire original circuit.
''' + s[end:]
s=s.replace('`10^((abs(gain_dB)-20)/80)`','`10^((abs(gain_dB)-22)/80)`')
s=s.replace('and two Auto branches. Knee widths 6/3/1 dB\nfor 2/4/10 ratios and the Auto weighting are provisional.', 'and the ideal Auto timing network described above. Knee widths 6/3/1 dB\nfor 2/4/10 ratios remain provisional.')
s=s.replace('At 48 kHz, 25 render cases passed:', 'At 48 kHz, 29 render cases passed:')
s=s.replace('| Pink mid at same position | +16.000 dB |','| Pink mid at same position | +17.600 dB |\n| Black LF / HF Bell maximum | +18.000 / +18.000 dB |\n| Black LF shelf maximum, measured at 1 Hz | +14.998 dB |\n| Pink narrow mid maximum | +22.000 dB |')
s += '''
## December 2026 Circuit Refinement Checks

The Black original specification couples maximum mid gain to Q (+/-15 dB broad,
+/-18 dB narrow). That coupling is NOT implemented yet. Original frequency
ranges also differ from some approved panel scales; those scales have been
retained. Brown LF Bell Q remains provisional. Full circuit phase, high-frequency
warping and gain/Q interactions still require fitting or circuit derivation.

`research/validate_circuit.py` compares the Auto matrix coefficients with SciPy
expm at 44.1/48/96 kHz and six attack settings (maximum error 1.11e-16), and
checks charging trajectories against an independent ODE solver.
`research/validate_native_auto.py` compares actual REAPER-rendered audio with the
independent network reference: mean gain-reduction error 0.000012 dB, maximum
0.000113 dB. These establish implementation correctness for this ideal network,
not a hardware match. `research/circuit-refinement.png` visualizes the model.

`tests/interaction_update.lua` exercises the real mixer handlers: EQ default
reset and numeric editing, Escape cancellation without closing, Ctrl+M closing,
the adjacent black-dot model selector, preserved positions, Rec text, and L/R
meter reads. The revised mixer was also inspected visually in REAPER.

## Published Measurement Availability

[Thompson and Heilemann, 2026](https://arxiv.org/html/2606.18573v1) describe
audio and control-voltage measurements of a 1991 SSL G384, including 90 settings.
The linked [measurement dataset](https://doi.org/10.60593/ur.d.31892026) was still
an unreleased placeholder when checked; no raw measurements were downloaded or
used for fitting. Their results emphasize why the full feedback loop matters.

[Gu et al., 2025](https://www.yichenggu.com/SolidStateBusComp/) measured a later
SSL 500-series G Bus unit. Its Hugging Face dataset is gated and noncommercial;
no access terms were accepted and no files were obtained. Published third-party
plugin EQ plots are useful comparisons, but are not original-console ground truth.

Next accuracy work is full original Pink/E circuit transfer derivation, Black
gain/Q coupling, and a feedback compressor model validated against calibrated
hardware audio/control-voltage measurements. Current processing remains experimental.
'''
p.write_text(s,encoding='utf-8')
(root/'research/processing-notes.md').write_text(s,encoding='utf-8')
