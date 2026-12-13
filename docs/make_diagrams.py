"""Draw wiring-block and optics diagrams into media/.  python3 docs/make_diagrams.py"""
import os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "media")

def box(ax, x, y, w, h, text, fc="#e8eef7"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=fc, ec="#333", lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9)

def wiring():
    fig, ax = plt.subplots(figsize=(10, 6), dpi=120); ax.set_xlim(0, 10); ax.set_ylim(0, 6); ax.axis("off")
    box(ax, 4.3, 1.2, 1.8, 3.9, "XIAO\nESP32S3 Sense\n\ncamera, mic,\nmicroSD,\nBLE + Wi-Fi", "#dfeedd")
    items = [("0.49\" OLED (I2C)", 0.2, 4.2, "D4 SDA / D5 SCL / 3V3 / GND"),
             ("MAX98357A amp", 0.2, 2.7, "D0 BCLK / D1 LRC / D3 DIN"),
             ("Record LED + 330 ohm", 0.2, 1.2, "D6 -> LED -> GND")]
    for name, x, y, lab in items:
        box(ax, x, y, 2.4, 0.9, name)
        ax.annotate("", xy=(4.3, y + 0.45), xytext=(2.6, y + 0.45), arrowprops=dict(arrowstyle="-", lw=1.4))
        ax.text(3.45, y + 0.55, lab, ha="center", fontsize=6.3)
    box(ax, 7.4, 4.2, 2.4, 0.9, "Button (D7 -> GND)")
    ax.annotate("", xy=(6.1, 4.65), xytext=(7.4, 4.65), arrowprops=dict(arrowstyle="-", lw=1.4))
    box(ax, 7.4, 2.7, 2.4, 0.9, "Speaker 8 ohm\n(on amp + / - outputs)", "#f6ecd9")
    box(ax, 7.4, 1.2, 2.4, 0.9, "LiPo 3.7V 500mAh\n(via slide switch)", "#f6dede")
    ax.annotate("", xy=(6.1, 1.65), xytext=(7.4, 1.65), arrowprops=dict(arrowstyle="-", lw=1.4))
    ax.text(5, 5.6, "Smart glasses v1 - wiring block diagram", ha="center", fontsize=12)
    ax.text(5, 0.4, "Pins per Seeed pin map. microSD uses D8-D10 + GPIO21 on the Sense board: leave free.", ha="center", fontsize=8)
    fig.savefig(os.path.join(OUT, "diagram_wiring.png"), facecolor="white"); plt.close(fig)

def optics():
    fig, ax = plt.subplots(figsize=(9, 5), dpi=120); ax.set_xlim(0, 9); ax.set_ylim(0, 5); ax.axis("off")
    ax.add_patch(Rectangle((6.6, 3.55), 0.5, 0.8, fc="#333")); ax.text(6.85, 4.5, "OLED", ha="center", fontsize=9)
    ax.add_patch(Rectangle((4.9, 3.6), 0.25, 0.7, fc="#bcd", ec="#357")); ax.text(5.0, 4.5, "lens", ha="center", fontsize=9)
    ax.annotate("", xy=(3.3, 3.95), xytext=(6.6, 3.95), arrowprops=dict(arrowstyle="->", lw=2, color="#d60"))
    ax.add_patch(Polygon([[2.7, 3.4], [3.0, 3.1], [3.9, 4.5], [3.6, 4.8]], fc="#9cf", ec="#246", alpha=0.7))
    ax.text(1.7, 3.0, "beam splitter\n(45 degrees)", ha="center", fontsize=9)
    ax.annotate("", xy=(3.3, 0.9), xytext=(3.3, 3.9), arrowprops=dict(arrowstyle="->", lw=2, color="#d60"))
    ax.add_patch(Rectangle((2.9, 0.4), 0.8, 0.5, fc="#fff", ec="#333")); ax.text(3.3, 0.15, "your eye", ha="center", fontsize=9)
    ax.annotate("", xy=(3.3, 3.9), xytext=(3.3, 4.6), arrowprops=dict(arrowstyle="-", lw=1, color="#777", ls="--"))
    ax.text(3.3, 4.8, "real world (in front of you)", ha="center", fontsize=8, color="#555")
    ax.text(4.7, 2.2, "you see the real world straight through\nthe splitter, plus the OLED text reflected in it", fontsize=9, color="#333")
    ax.add_patch(Rectangle((2.6, 4.6), 1.4, 0.07, fc="black")); ax.text(4.2, 4.63, "matte-black light trap (stops forward leak)", fontsize=8, va="center")
    ax.text(4.5, 5.35 - 0.2, "", fontsize=1)
    ax.set_title("Optics concept (top view, schematic - not to scale)", fontsize=11, pad=14)
    ax.set_ylim(0, 5.2)
    fig.savefig(os.path.join(OUT, "diagram_optics.png"), facecolor="white"); plt.close(fig)

if __name__ == "__main__":
    wiring(); optics(); print("ok")
