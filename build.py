#!/usr/bin/env python3
"""Builds the RS-232 wiring cheatsheet.

Writes rs232_cheatsheet.html (one A4 page, inline SVG) next to this script,
then renders rs232_cheatsheet.pdf with headless Chrome/Chromium if one is found.

    python3 build.py            # HTML + PDF
    python3 build.py --html     # HTML only
    CHROME=/path/to/chrome python3 build.py
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

INK = "#2a2018"
PAPER = "#f3ead3"
PANEL = "#ebdfc0"
RUST = "#b8431a"    # driven by the Computer (DTE)
TEAL = "#1d6b6a"    # driven by the Modem (DCE)
GREY = "#a89d85"
MUST = "#d9a441"
GOLD = "#ffdc5e"    # text on the dark header bars (bright enough to survive printing)

# signal -> (full name, DB9 pin, DB25 pin, driver)   driver: C, M, or G (ground)
SIGNALS = [
    ("TxD", "Transmit Data",        3, 2,  "C"),
    ("RxD", "Receive Data",         2, 3,  "M"),
    ("RTS", "Request To Send",      7, 4,  "C"),
    ("CTS", "Clear To Send",        8, 5,  "M"),
    ("DTR", "Data Terminal Ready",  4, 20, "C"),
    ("DSR", "Data Set Ready",       6, 6,  "M"),
    ("DCD", "Data Carrier Detect",  1, 8,  "M"),
    ("RI",  "Ring Indicator",       9, 22, "M"),
    ("GND", "Signal Ground",        5, 7,  "G"),
    ("FG",  "Frame / Shield Ground", None, 1, "G"),
]
DB9 = {s[2]: (s[0], s[4]) for s in SIGNALS if s[2]}
DB25 = {s[3]: (s[0], s[4]) for s in SIGNALS}
COL = {"C": RUST, "M": TEAL, "G": INK, None: GREY}


def icon(kind, h=4.2, color=INK):
    """Small pictograms. viewBox 0 0 24 20."""
    if kind == "computer":
        body = (
            f'<rect x="4" y="1" width="16" height="11.5" rx="1.5" fill="{color}"/>'
            f'<rect x="6.2" y="3" width="11.6" height="7.2" rx="0.8" fill="{PAPER}"/>'
            f'<rect x="7.6" y="4.6" width="4" height="1.1" fill="{color}"/>'
            f'<rect x="7.6" y="6.8" width="6.5" height="1.1" fill="{color}"/>'
            f'<rect x="9.5" y="12.5" width="5" height="1.6" fill="{color}"/>'
            f'<rect x="1.5" y="15" width="21" height="4" rx="1" fill="{color}"/>'
            f'<rect x="3.5" y="16.4" width="17" height="1.2" fill="{PAPER}"/>'
        )
    else:  # modem
        body = (
            f'<path d="M4 9 C4 2, 9 2, 9 6 S14 9, 14 4" fill="none" stroke="{color}" stroke-width="1.4" stroke-linecap="round"/>'
            f'<rect x="1.5" y="9.5" width="21" height="7.5" rx="1.4" fill="{color}"/>'
            f'<circle cx="5.5" cy="13.2" r="1.15" fill="{PAPER}"/>'
            f'<circle cx="9.3" cy="13.2" r="1.15" fill="{PAPER}"/>'
            f'<circle cx="13.1" cy="13.2" r="1.15" fill="{PAPER}"/>'
            f'<rect x="16" y="12.4" width="4.5" height="1.6" fill="{PAPER}"/>'
            f'<rect x="3.5" y="17" width="2.5" height="1.6" fill="{color}"/>'
            f'<rect x="18" y="17" width="2.5" height="1.6" fill="{color}"/>'
        )
    w = h * 24 / 20
    return (f'<svg class="ico" viewBox="0 0 24 20" width="{w:.2f}mm" height="{h:.2f}mm">'
            f'{body}</svg>')


def pin(x, y, n, male, color, r=1.75, fs=1.9):
    if male:
        return (f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{color}"/>'
                f'<text x="{x:.2f}" y="{y + fs * 0.36:.2f}" font-size="{fs}" fill="{PAPER}" '
                f'text-anchor="middle" font-weight="700">{n}</text>')
    return (f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r - 0.25}" fill="{PAPER}" stroke="{color}" stroke-width="0.5"/>'
            f'<text x="{x:.2f}" y="{y + fs * 0.36:.2f}" font-size="{fs}" fill="{color}" '
            f'text-anchor="middle" font-weight="700">{n}</text>')


def dsub(n, male, pitch, width_mm):
    """Mating-face view. Male: pin 1 top-left. Female: pin 1 top-right."""
    top = 5 if n == 9 else 13
    table = DB9 if n == 9 else DB25
    rowgap = 5.0
    padx, lab = 4.6, 3.4
    W = (top - 1) * pitch + 2 * padx + 2
    H = rowgap + 2 * 3.0 + 2 * lab + 1.0
    x0 = 1 + padx
    yt = lab + 0.5 + 3.0
    yb = yt + rowgap
    out = [f'<svg viewBox="0 0 {W:.2f} {H:.2f}" width="{width_mm}mm" '
           f'font-family="Liberation Mono, DejaVu Sans Mono, monospace">']
    # shell (D shape: wide row on top)
    sx0, sx1 = 1.0, W - 1.0
    inset = pitch * 0.5 + 0.6
    y0, y1 = yt - 3.0, yb + 3.0
    out.append(
        f'<path d="M{sx0 + 1.6:.2f} {y0:.2f} H{sx1 - 1.6:.2f} Q{sx1:.2f} {y0:.2f} {sx1 - 0.3:.2f} {y0 + 1.6:.2f} '
        f'L{sx1 - inset + 0.9:.2f} {y1 - 1.3:.2f} Q{sx1 - inset + 0.5:.2f} {y1:.2f} {sx1 - inset - 0.9:.2f} {y1:.2f} '
        f'H{sx0 + inset + 0.9:.2f} Q{sx0 + inset - 0.5:.2f} {y1:.2f} {sx0 + inset - 0.9:.2f} {y1 - 1.3:.2f} '
        f'L{sx0 + 0.3:.2f} {y0 + 1.6:.2f} Q{sx0:.2f} {y0:.2f} {sx0 + 1.6:.2f} {y0:.2f} Z" '
        f'fill="{PANEL if male else "#ddd0ad"}" stroke="{INK}" stroke-width="0.55"/>')
    for i in range(n):
        num = i + 1
        if num <= top:
            k = num - 1
            x = x0 + k * pitch
            y, ly = yt, y0 - 0.9
        else:
            k = num - top - 1
            x = x0 + pitch / 2 + k * pitch
            y, ly = yb, y1 + 2.5
        if not male:
            x = W - x
        sig, drv = table.get(num, (None, None))
        c = COL[drv]
        out.append(pin(x, y, num, male, c))
        if sig:
            out.append(f'<text x="{x:.2f}" y="{ly:.2f}" font-size="2.0" fill="{c}" '
                       f'text-anchor="middle" font-weight="700">{sig}</text>')
    out.append('</svg>')
    return "".join(out)


# Mac mini-DIN-8: pin -> (x, y) looking INTO THE SOCKET (female); male is mirrored
DIN_POS = {8: (-4.3, -4.4), 7: (0, -4.4), 6: (4.3, -4.4),
           5: (-5.7, 0.2), 4: (-1.2, 0.2), 3: (5.7, 0.2),
           2: (-3.3, 4.7), 1: (3.3, 4.7)}
DIN_DRV = {1: "C", 2: "M", 3: "C", 4: "G", 5: "M", 6: "C", 7: "M", 8: "M"}


def din8(male, width_mm):
    R = 9.4
    W = 2 * R + 2
    c = R + 1
    out = [f'<svg viewBox="0 0 {W} {W}" width="{width_mm}mm" '
           f'font-family="Liberation Mono, DejaVu Sans Mono, monospace">']
    out.append(f'<circle cx="{c}" cy="{c}" r="{R}" fill="{INK}"/>')
    out.append(f'<circle cx="{c}" cy="{c}" r="{R - 0.9}" fill="{PANEL if male else "#ddd0ad"}"/>')
    # top locating notch + bottom rectangular key
    out.append(f'<rect x="{c - 1.1}" y="{c - R + 0.2}" width="2.2" height="1.5" fill="{INK}"/>')
    out.append(f'<rect x="{c - 1.5}" y="{c + 5.0}" width="3.0" height="2.9" rx="0.3" fill="{INK}"/>')
    for num, (x, y) in DIN_POS.items():
        if male:
            x = -x
        out.append(pin(c + x, c + y, num, male, COL[DIN_DRV[num]], r=1.7, fs=2.0))
    out.append('</svg>')
    return "".join(out)


def flow(drv):
    """Three cells: computer side, arrow, modem side."""
    if drv == "C":
        return (f'<td class="c out" style="color:{RUST}">OUT</td>'
                f'<td class="c arr" style="color:{RUST}">&#9472;&#9472;&#9654;</td>'
                f'<td class="c" style="color:{RUST}">in</td>')
    if drv == "M":
        return (f'<td class="c" style="color:{TEAL}">in</td>'
                f'<td class="c arr" style="color:{TEAL}">&#9664;&#9472;&#9472;</td>'
                f'<td class="c out" style="color:{TEAL}">OUT</td>')
    return '<td class="c" colspan="3" style="letter-spacing:.12em">&#9472; common &#9472;</td>'


rows = []
for sig, name, p9, p25, drv in SIGNALS:
    rows.append(
        f'<tr><td class="sig" style="color:{COL[drv]}">{sig}</td><td>{name}</td>'
        f'<td class="c num">{p9 if p9 else "shell"}</td><td class="c num">{p25}</td>{flow(drv)}</tr>')
RS_ROWS = "\n".join(rows)

MAC = [
    (1, "HSKo", "Handshake Out",        "C", "DTR (+RTS)", "20 (+4)", "4 (+7)"),
    (2, "HSKi", "Handshake In / clock", "M", "CTS",        "5",       "8"),
    (3, "TxD&minus;", "Transmit Data &minus;", "C", "TxD", "2",       "3"),
    (4, "GND",  "Signal Ground",        "G", "GND",        "7",       "5"),
    (5, "RxD&minus;", "Receive Data &minus;",  "M", "RxD", "3",       "2"),
    (6, "TxD+", "Transmit Data +",      "C", "&mdash; leave open", "&ndash;", "&ndash;"),
    (7, "GPi",  "General Purpose In",   "M", "DCD",        "8",       "1"),
    (8, "RxD+", "Receive Data +",       "M", "tie to GND", "7",       "5"),
]
mrows = []
for p, sig, name, drv, rs, d25, d9 in MAC:
    if drv == "C":
        d = f'<td class="c out" style="color:{RUST}">OUT &#9654;</td>'
    elif drv == "M":
        d = f'<td class="c out" style="color:{TEAL}">&#9664; IN</td>'
    else:
        d = '<td class="c">&#9472;</td>'
    mrows.append(
        f'<tr><td class="c num">{p}</td><td class="sig" style="color:{COL[drv]}">{sig}</td>'
        f'<td>{name}</td>{d}<td class="sig">{rs}</td><td class="c num">{d25}</td><td class="c num">{d9}</td></tr>')
MAC_ROWS = "\n".join(mrows)

CI = lambda h=4.2, c=INK: icon("computer", h, c)
MI = lambda h=4.2, c=INK: icon("modem", h, c)

HTML = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>RS-232 Wiring Cheatsheet</title>
<style>
@page {{ size: 210mm 297mm; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; }}
body {{ width: 210mm; height: 297mm; background: {PAPER}; color: {INK};
  font-family: "Liberation Mono", "DejaVu Sans Mono", monospace; font-size: 7.4pt; line-height: 1.25;
  -webkit-print-color-adjust: exact; print-color-adjust: exact; overflow: hidden; }}
.page {{ position: relative; width: 210mm; height: 297mm; padding: 7mm 8mm 6mm; }}
.frame {{ position: absolute; inset: 3.5mm; border: 0.5mm solid {INK}; pointer-events: none; }}
header {{ display: flex; align-items: stretch; background: {INK}; color: {PAPER}; height: 17mm; }}
header .stripes {{ width: 16mm; display: flex; flex-direction: column; }}
header .stripes i {{ flex: 1; }}
header .t {{ flex: 1; padding: 2.2mm 4mm 0; }}
header h1 {{ margin: 0; font-size: 21pt; letter-spacing: .09em; line-height: 1; }}
header .sub {{ margin-top: 1.6mm; font-size: 7.6pt; letter-spacing: .22em; color: {GOLD}; font-weight: 700; }}
header .rev {{ padding: 2.6mm 4mm 0 0; text-align: right; font-size: 6.6pt; letter-spacing: .1em; color: {GOLD}; font-weight: 700; line-height: 1.5; }}
.legend {{ display: flex; gap: 5mm; align-items: center; margin: 2.2mm 0 2.4mm; padding: 1.3mm 2.5mm;
  border: 0.3mm solid {INK}; background: {PANEL}; font-size: 7.2pt; }}
.legend b {{ letter-spacing: .06em; }}
.legend .k {{ display: flex; align-items: center; gap: 1.5mm; }}
.dot {{ display: inline-block; width: 2.6mm; height: 2.6mm; border-radius: 50%; }}
.ring {{ display: inline-block; width: 2.6mm; height: 2.6mm; border-radius: 50%; border: 0.5mm solid {INK}; }}
.ico {{ vertical-align: middle; }}
h2 {{ margin: 0 0 1.4mm; font-size: 9.6pt; letter-spacing: .14em; background: {INK}; color: {PAPER};
  padding: 1mm 2.4mm; display: flex; justify-content: space-between; align-items: center; }}
h2 small {{ font-size: 6.6pt; letter-spacing: .1em; color: {GOLD}; font-weight: 700; }}
.row {{ display: flex; gap: 4mm; }}
table {{ border-collapse: collapse; width: 100%; }}
th {{ background: {PANEL}; border-top: 0.4mm solid {INK}; border-bottom: 0.4mm solid {INK};
  font-size: 6.6pt; letter-spacing: .06em; padding: 0.9mm 1mm; text-align: left; vertical-align: bottom; }}
th.c, td.c {{ text-align: center; }}
td {{ padding: 0.95mm 1mm; border-bottom: 0.15mm dashed {GREY}; white-space: nowrap; }}
tr:nth-child(even) td {{ background: rgba(120, 150, 90, .13); }}
td.sig {{ font-weight: 700; font-size: 8pt; }}
td.num {{ font-weight: 700; font-size: 8.4pt; }}
td.out {{ font-weight: 700; }}
td.arr {{ font-size: 7pt; padding-left: 0; padding-right: 0; }}
th small {{ display: block; font-weight: 400; font-size: 5.8pt; letter-spacing: .04em; }}
.conn {{ border: 0.3mm solid {INK}; background: #f7f0dd; padding: 1.2mm 1.6mm 1.4mm; }}
.conn .cap {{ display: flex; align-items: center; gap: 1.6mm; font-weight: 700; font-size: 7.8pt; letter-spacing: .08em;
  border-bottom: 0.25mm solid {INK}; padding-bottom: 0.8mm; margin-bottom: 0.8mm; }}
.conn .cap .tag {{ margin-left: auto; font-size: 6.4pt; padding: 0.3mm 1.4mm; color: {PAPER}; letter-spacing: .1em; }}
.conn .draw {{ text-align: center; line-height: 0; }}
.conn p {{ margin: 0.8mm 0 0; font-size: 6.5pt; line-height: 1.3; }}
.note {{ font-size: 6.5pt; line-height: 1.35; margin-top: 1.3mm; }}
.note b {{ letter-spacing: .04em; }}
.sec {{ margin-bottom: 3mm; }}
.foot {{ display: flex; gap: 3mm; }}
.box {{ flex: 1; border: 0.3mm solid {INK}; background: {PANEL}; padding: 1.3mm 2mm 1.5mm; font-size: 6.6pt; line-height: 1.38; }}
.box h3 {{ margin: 0 0 0.8mm; font-size: 7.4pt; letter-spacing: .14em; border-bottom: 0.25mm solid {INK}; padding-bottom: 0.6mm; }}
.box pre {{ margin: 0; font: inherit; }}
.colo {{ position: absolute; left: 8mm; right: 8mm; bottom: 4.6mm; display: flex; justify-content: space-between;
  font-size: 5.8pt; letter-spacing: .14em; color: #6d6250; }}
</style></head><body><div class="page">
<div class="frame"></div>

<header>
  <div class="stripes"><i style="background:{RUST}"></i><i style="background:{MUST}"></i><i style="background:{TEAL}"></i></div>
  <div class="t"><h1>RS-232 WIRING CHEATSHEET</h1>
    <div class="sub">DB9 &middot; DB25 &middot; MAC MINI-DIN-8 &nbsp;//&nbsp; QUICK REFERENCE CARD</div></div>
  <div class="rev">VINTAGE COMPUTING<br>BENCH REFERENCE<br>FORM RS232-A4</div>
</header>

<div class="legend">
  <b>KEY</b>
  <span class="k">{CI(4.4, RUST)} <b style="color:{RUST}">COMPUTER</b> <span>(DTE)</span> <span class="dot" style="background:{RUST}"></span> drives</span>
  <span class="k">{MI(4.4, TEAL)} <b style="color:{TEAL}">MODEM</b> <span>(DCE)</span> <span class="dot" style="background:{TEAL}"></span> drives</span>
  <span class="k"><span class="dot" style="background:{INK}"></span> ground</span>
  <span class="k"><span class="dot" style="background:{GREY}"></span> unused</span>
  <span class="k" style="margin-left:auto"><span class="dot" style="background:{INK}"></span> male pin <span class="ring"></span> female socket</span>
</div>

<!-- ============ 1. RS-232 ============ -->
<div class="sec">
<h2><span>1 &#9658; RS-232 SIGNALS</span><small>SIGNAL NAMES ARE ALWAYS FROM THE COMPUTER'S POINT OF VIEW</small></h2>
<div class="row">
  <div style="width:103mm">
    <table>
      <tr><th>SIG</th><th>NAME</th><th class="c">DB9<small>pin</small></th><th class="c">DB25<small>pin</small></th>
        <th class="c">{CI(4.6)}<small>COMPUTER</small><small>(DTE)</small></th><th class="c"></th>
        <th class="c">{MI(4.6)}<small>MODEM</small><small>(DCE)</small></th></tr>
      {RS_ROWS}
    </table>
    <div class="note"><b>READ IT LIKE THIS:</b> TxD leaves the Computer on DB9 pin 3 / DB25 pin 2 and
      is an <i>input</i> on the Modem's same-numbered pin. Computer&harr;Modem cables are wired
      straight through (pin N to pin N). DB25 pins not listed are unused for async serial.
      &ldquo;DB9&rdquo; is properly a DE-9.</div>
  </div>
  <div style="flex:1; display:flex; flex-direction:column; gap:2mm">
    <div class="conn">
      <div class="cap">{CI(4.2, RUST)} DB9 MALE <span style="font-weight:400">(pins)</span><span class="tag" style="background:{RUST}">COMPUTER SIDE</span></div>
      <div class="draw">{dsub(9, True, 8.2, 58)}</div>
      <p>The port on the Computer (DTE), e.g. a PC/AT COM port. Shown looking into the pins.</p>
    </div>
    <div class="conn">
      <div class="cap">{MI(4.2, TEAL)} DB9 FEMALE <span style="font-weight:400">(sockets)</span><span class="tag" style="background:{TEAL}">MODEM SIDE</span></div>
      <div class="draw">{dsub(9, False, 8.2, 58)}</div>
      <p>The port on the Modem (DCE), and the cable end that plugs into the Computer. Shown looking into the sockets &mdash; mirror image of the male.</p>
    </div>
  </div>
</div>
<div class="row" style="margin-top:2mm">
  <div class="conn" style="flex:1">
    <div class="cap">{CI(4.2, RUST)} DB25 MALE <span style="font-weight:400">(pins)</span><span class="tag" style="background:{RUST}">COMPUTER SIDE</span></div>
    <div class="draw">{dsub(25, True, 6.3, 91)}</div>
    <p>Standard on the Computer / terminal (DTE). Pin 1 is top-left when looking into the pins.</p>
  </div>
  <div class="conn" style="flex:1">
    <div class="cap">{MI(4.2, TEAL)} DB25 FEMALE <span style="font-weight:400">(sockets)</span><span class="tag" style="background:{TEAL}">MODEM SIDE</span></div>
    <div class="draw">{dsub(25, False, 6.3, 91)}</div>
    <p>Standard on the Modem (DCE). Pin 1 is top-right when looking into the sockets.</p>
  </div>
</div>
</div>

<!-- ============ 2. MAC ============ -->
<div class="sec">
<h2><span>2 &#9658; MAC MINI-DIN-8 SERIAL (RS-422)</span><small>MAC PLUS AND LATER &middot; THE MAC IS THE COMPUTER (DTE)</small></h2>
<div class="row">
  <div style="width:116mm">
    <table>
      <tr><th class="c">PIN</th><th>MAC</th><th>NAME</th><th class="c">{CI(4.2)}<small>AT THE MAC</small></th>
        <th>RS-232<small>equivalent</small></th><th class="c">{MI(4.2)} DB25<small>modem pin</small></th><th class="c">{MI(4.2)} DB9<small>modem pin</small></th></tr>
      {MAC_ROWS}
    </table>
    <div class="note"><b>MAC &rarr; RS-232:</b> use the &minus; data lines as TxD / RxD, leave TxD+ open, and
      tie RxD+ (pin 8) to GND (pin 4). HSKo is the Mac's only handshake output: wire it to DTR alone
      for a basic cable, or to DTR <i>and</i> RTS for hardware handshaking. GPi is not connected on
      some models (e.g. Mac Plus).</div>
  </div>
  <div style="flex:1; display:flex; gap:2mm">
    <div class="conn" style="flex:1">
      <div class="cap" style="font-size:7pt">{CI(3.8, RUST)} FEMALE<span class="tag" style="background:{RUST}">COMPUTER</span></div>
      <div class="draw">{din8(False, 31)}</div>
      <p>The socket on the back of the Mac, looking into it. Key at the bottom.</p>
    </div>
    <div class="conn" style="flex:1">
      <div class="cap" style="font-size:7pt">{MI(3.8, TEAL)} MALE<span class="tag" style="background:{TEAL}">CABLE</span></div>
      <div class="draw">{din8(True, 31)}</div>
      <p>The cable plug, looking into the pins &mdash; mirror image. Mac modems and printers have the same female socket as the Mac.</p>
    </div>
  </div>
</div>
</div>

<!-- ============ 3. NOTES ============ -->
<div class="foot">
  <div class="box"><h3>NULL MODEM {CI(3.4)}&harr;{CI(3.4)}</h3>
<pre>Computer-to-Computer: cross each
pair, in both directions.
 TxD <b>&#9472;&#9472;&#9472;&#9654;</b> RxD
 RTS <b>&#9472;&#9472;&#9472;&#9654;</b> CTS
 DTR <b>&#9472;&#9472;&#9472;&#9654;</b> DSR + DCD
 GND <b>&#9472;&#9472;&#9472;&#9472;</b> GND
Minimum 3-wire: TxD, RxD, GND</pre></div>
  <div class="box"><h3>WHICH SIDE AM I?</h3>
    Gender is only a convention: plenty of vintage machines put a <b>female</b> DB25 on the Computer.
    Role decides direction, not gender. Test: with nothing attached, measure pins to GND &mdash;
    the pin idling at &minus;3 to &minus;15 V is that device's data <b>output</b>.
    DB25 pin 2 negative = Computer (DTE); pin 3 negative = Modem (DCE).</div>
  <div class="box"><h3>LEVELS &amp; FRAMING</h3>
<pre>MARK  = 1 = idle = -3 to -15 V
SPACE = 0        = +3 to +15 V
Control lines: ON = positive
Idle &#9472; START(0) &#9472; data LSB first
     &#9472; [parity] &#9472; STOP(1)
Usual: 9600 8N1</pre></div>
</div>

<div class="colo"><span>RS-232 WIRING CHEATSHEET</span><span>ALL CONNECTORS DRAWN LOOKING INTO THE MATING FACE</span><span>A4 &middot; 1 OF 1</span></div>
</div></body></html>
"""


CHROME_CANDIDATES = [
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
]


def find_chrome():
    env = os.environ.get("CHROME")
    if env:
        return env
    for c in CHROME_CANDIDATES:
        p = shutil.which(c) or (c if os.path.isfile(c) else None)
        if p:
            return p
    return None


def main():
    here = Path(__file__).resolve().parent
    html = here / "rs232_cheatsheet.html"
    pdf = here / "rs232_cheatsheet.pdf"
    html.write_text(HTML, encoding="utf-8")
    print(f"wrote {html.name}")
    if "--html" in sys.argv[1:]:
        return 0
    chrome = find_chrome()
    if not chrome:
        print("No Chrome/Chromium found; set CHROME=/path/to/browser, or open the "
              "HTML and print to PDF (A4, no margins, background graphics on).",
              file=sys.stderr)
        return 1
    subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", html.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"wrote {pdf.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
