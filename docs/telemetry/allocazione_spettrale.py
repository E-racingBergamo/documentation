"""Figura dell'allocazione dello spettro a 2,4 GHz per la sezione "Scelta del canale".

Tutto in scala: canali Wi-Fi con la maschera spettrale 802.11 OFDM, canali BLE di
advertising, zona dei forni a microonde, bordi di banda e le tre frequenze candidate
con le larghezze di banda dei modi usati nella scala (LoRa 812 kHz, FLRC 1,2 MHz,
FSK 2,4 MHz). Asse verticale: densità spettrale EIRP in dBm/MHz.

Uso: python3 allocazione_spettrale.py [percorso_output.png]
"""
import sys

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "allocazione_spettrale.png"

# --- Parametri -------------------------------------------------------------------
BAND = (2400.0, 2483.5)
EDGE_MARGIN = 3.5                      # margine dal bordo superiore della banda [MHz]

WIFI_EIRP = 20.0                       # dBm, access point tipico
WIFI_BW = 20.0                         # MHz
WIFI_PSD = WIFI_EIRP - 10 * np.log10(WIFI_BW)   # ~7 dBm/MHz
# Maschera 802.11 OFDM (dBr) in funzione dello scostamento dal centro [MHz]
MASK_DF = np.array([0, 9, 11, 20, 30, 45])
MASK_DB = np.array([0, 0, -20, -28, -40, -50])

WIFI_MAIN = [1, 6, 11]                 # canali non sovrapposti più usati
WIFI_EU = [12, 13]                     # consentiti in Europa

BLE_ADV = {37: 2402.0, 38: 2426.0, 39: 2480.0}
BLE_BW = 2.0

MICROWAVE = (2450.0, 2460.0)

OUR_EIRP = 9.0                         # dBm, valore di progetto
MODES = [                              # nome, banda occupata [MHz], colore
    ("LoRa 812 kHz", 0.812, "#2e7d32"),
    ("FLRC 1,2 MHz", 1.2, "#7b1fa2"),
    ("FSK 2,4 MHz", 2.4, "#ef6c00"),
]
CANDIDATES = [
    (2424.0, "tra i canali 1 e 6"),
    (2449.5, "tra i canali 6 e 11"),
    (2476.0, "sopra il canale 11\n(se 12 e 13 non usati)"),
]

FLOOR = -45.0                          # fondo dell'asse [dBm/MHz]
f = np.linspace(2390, 2494, 20000)


def wifi_center(ch):
    return 2412.0 + 5.0 * (ch - 1)


def wifi_psd(ch):
    df = np.abs(f - wifi_center(ch))
    psd = WIFI_PSD + np.interp(df, MASK_DF, MASK_DB)
    return np.where(df <= 30, psd, np.nan)


def our_psd(fc, bw):
    """Forma indicativa: -3 dB ai bordi della banda occupata, poi caduta rapida."""
    x = (f - fc) / (bw / 2)
    lin = np.exp(-np.log(2) * x ** 4)
    psd_peak = OUR_EIRP - 10 * np.log10(bw)
    return psd_peak + 10 * np.log10(np.maximum(lin, 1e-6))


def comma(x, _pos=None):
    s = f"{x:g}"
    return s.replace(".", ",")


def draw(ax, xlim, detail):
    # bordi della banda
    ax.axvspan(xlim[0], BAND[0], color="0.85", zorder=0)
    ax.axvspan(BAND[1], xlim[1], color="0.85", zorder=0)
    ax.axvspan(BAND[1] - EDGE_MARGIN, BAND[1], facecolor="none", edgecolor="0.6",
               hatch="///", lw=0, zorder=0)

    # forni a microonde
    ax.axvspan(*MICROWAVE, color="#fff3c4", zorder=0)

    # Wi-Fi
    for ch in WIFI_MAIN + WIFI_EU:
        main = ch in WIFI_MAIN
        psd = wifi_psd(ch)
        ax.plot(f, psd, color="#1f5fa8", lw=1.6 if main else 1.2,
                ls="-" if main else "--", zorder=2)
        if main:
            inband = np.abs(f - wifi_center(ch)) <= 11
            ax.fill_between(f, FLOOR, psd, where=inband, color="#1f5fa8", alpha=0.12,
                            zorder=1)
        c = wifi_center(ch)
        if xlim[0] < c < xlim[1]:
            ax.text(c, WIFI_PSD + 1.5 if main else WIFI_PSD - 6, f"Wi-Fi {ch}", ha="center", va="bottom",
                    color="#1f5fa8", fontsize=9 if detail else 10,
                    fontweight="bold" if main else "normal")

    # BLE advertising
    for n, fc in BLE_ADV.items():
        ax.axvspan(fc - BLE_BW / 2, fc + BLE_BW / 2, color="#c62828", alpha=0.18, zorder=1)
        if xlim[0] < fc < xlim[1]:
            ax.text(fc, FLOOR + 2, f"BLE {n}", rotation=90, ha="center", va="bottom",
                    color="#c62828", fontsize=8)

    # candidati
    for fc, _ in CANDIDATES:
        for name, bw, col in MODES:
            ax.plot(f, our_psd(fc, bw), color=col, lw=1.4, zorder=3)
        ax.axvline(fc, color="0.3", ls=":", lw=0.8, zorder=2)

    ax.set_xlim(*xlim)
    ax.set_ylim(FLOOR, 30 if not detail else 18)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(comma))
    ax.grid(axis="y", color="0.9", lw=0.6)


plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False})
fig = plt.figure(figsize=(13, 8.5), constrained_layout=True)
gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1])

# --- vista d'insieme -----------------------------------------------------------
ax = fig.add_subplot(gs[0, :])
draw(ax, (2395, 2488.5), detail=False)
for fc, label in CANDIDATES:
    ax.annotate(f"{comma(fc)} MHz\n{label}", xy=(fc, OUR_EIRP - 10 * np.log10(0.812)),
                xytext=(fc, 28), ha="center", va="top", fontsize=9,
                arrowprops=dict(arrowstyle="-", color="0.4", lw=0.8))
ax.text(2397.5, -20, "fuori\nbanda", ha="center", fontsize=8, color="0.4")
ax.text(2486, -20, "fuori\nbanda", ha="center", fontsize=8, color="0.4")
ax.text(np.mean(MICROWAVE), -40, "forni a\nmicroonde", ha="center", fontsize=8,
        color="#8a6d00")
ax.set_xticks([2400, 2412, 2424, 2437, 2449.5, 2462, 2467, 2472, 2476, 2483.5])
ax.set_ylabel("Densità spettrale EIRP [dBm/MHz]")
ax.set_title("Banda ISM 2,4 GHz: canali Wi-Fi, Bluetooth e frequenze candidate",
             fontweight="bold")

# --- dettagli -----------------------------------------------------------------
for i, (fc, label) in enumerate(CANDIDATES):
    a = fig.add_subplot(gs[1, i])
    draw(a, (fc - 7, fc + 7), detail=True)
    a.set_title(f"{comma(fc)} MHz – {label.replace(chr(10), ' ')}", fontsize=10)
    a.set_xlabel("Frequenza [MHz]")
    if i == 0:
        a.set_ylabel("Densità spettrale EIRP [dBm/MHz]")

# --- legenda ------------------------------------------------------------------
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

handles = [
    Line2D([], [], color="#1f5fa8", lw=1.6, label="Wi-Fi 1, 6, 11 (20 dBm, maschera 802.11)"),
    Line2D([], [], color="#1f5fa8", lw=1.2, ls="--", label="Wi-Fi 12, 13 (consentiti in Europa)"),
    Patch(color="#c62828", alpha=0.25, label="Canali BLE di advertising"),
    Patch(color="#fff3c4", label="Forni a microonde"),
    Patch(facecolor="none", edgecolor="0.6", hatch="///", label="Margine dal bordo della banda"),
] + [Line2D([], [], color=c, lw=1.4, label=f"{n} (9 dBm EIRP)") for n, _, c in MODES]
fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False,
           bbox_to_anchor=(0.5, -0.07), fontsize=9)

fig.savefig(OUT, dpi=200, bbox_inches="tight")
print("salvato:", OUT)
