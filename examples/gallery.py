# -*- coding: utf-8 -*-
"""画出 README 里的示例图：python examples/gallery.py

全部是合成数据，只演示画法，不代表任何真实测量。
"""
import sys
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/sci-plot/scripts"))
import sciplot as sp

DOCS = ROOT / "docs"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def slits(x, z, paraxial: bool):
    """两条 3 µm 宽、相距 12 µm 的狭缝后面的场，波长 1 µm：逐点叠加柱面波；paraxial 用傍轴近似。"""
    s = np.concatenate([c + np.linspace(-1.5, 1.5, 61) for c in (-6, 6)])
    k, X, Z = 2 * np.pi, x[:, None, None] - s, z[None, :, None]
    r = Z + X ** 2 / (2 * Z) if paraxial else np.sqrt(Z ** 2 + X ** 2)
    a = 1 / np.sqrt(Z) if paraxial else np.sqrt(Z / r) * np.sqrt(Z) / r
    return abs((a * np.exp(1j * k * r)).sum(-1)) * (s[1] - s[0])


def fields():
    """第一行 2 张带色标的场图，第二行 3 张曲线：左右外框自动对齐。"""
    rng = np.random.default_rng(0)
    sp.use()
    fig, (a, b, c, d, e) = sp.rows([2, 3], aspect=[0.62, 0.78])
    x, z = np.linspace(-20, 20, 401), np.linspace(4, 68, 641)
    F = {"Exact": slits(x, z, False), "Paraxial": slits(x, z, True)}
    top = np.percentile(F["Exact"], 99.7)
    for ax, (name, v) in zip((a, b), F.items()):                       # 要对比，所以颜色范围一样；每张都有自己的色标
        im = sp.image(ax, v, z, x, "aura_deep", 0, top)
        ax.set_xlabel(r"$z$ (µm)"), sp.title(ax, name), sp.colorbar(im, ax, "|$E$| (a.u.)")
    a.set_ylabel(r"$x$ (µm)"), b.tick_params(labelleft=False)
    k = int(np.argmin(abs(z - 60)))
    c.plot(x, F["Exact"][:, k], color="black", label="Exact"), c.plot(x, F["Paraxial"][:, k], color=sp.LINE[1], label="Paraxial")
    c.set(xlim=(-20, 20), ylim=(0, 1.35 * F["Exact"][:, k].max()), xlabel=r"$x$ (µm)", ylabel="|$E$| (a.u.)"), c.legend(ncol=2), sp.title(c, r"$z$ = 60 µm")
    f = np.linspace(500, 800, 25)
    line = lambda f: 1 - 0.82 / (1 + ((f - 650) / 22) ** 2)                                     # noqa: E731
    d.plot(f, line(f) + rng.normal(0, 0.02, f.size), "s", color="black", label="Data")
    g = np.linspace(490, 810, 400)
    d.plot(g, line(g), color=sp.LINE[1], label="Fit")
    d.set(xlim=(490, 810), ylim=(0, 1.35), xlabel="Wavelength (nm)", ylabel="Transmission"), d.legend(ncol=2)
    t = np.linspace(-1, 9, 500)
    for T, col in zip((100, 200, 300), sp.ordered(3)):
        e.plot(t, np.where(t > 0, np.exp(-t * T / 600) * (1 - np.exp(-t / 0.15)), 0), color=col, label=f"{T}")
    e.set(xlim=(-1, 9), ylim=(-0.05, 1.3), xlabel="Time (ns)", ylabel="Intensity (norm.)"), e.legend(title="$T$ (K)", ncol=3, handlelength=1.2)
    sp.letters([a, b, c, d, e])
    sp.save(fig, DOCS / "fields", dpi=300, formats=("png",))


def devices():
    """器件图常用的六种：转移曲线、双纵轴、分组柱、箱线、密度图、场图。"""
    rng = np.random.default_rng(1)
    sp.use()
    fig, (a, b, c, d, e, f) = sp.rows([3, 3], aspect=[0.8, 0.926])          # 带色标的框窄一点，0.926 正好让它们是正方形
    v = np.linspace(-6, 2, 161)
    ion = lambda vd: 0.09 * vd * np.log1p(np.exp((v + 3) / 0.12)) / 25 + 2e-10                      # noqa: E731
    for vd, col in zip((1, 5, 10), sp.ordered(3)):
        a.plot(v, ion(vd) * np.exp(rng.normal(0, 0.08, v.size)), color=col, label=f"{vd}")
    a.set(yscale="log", xlim=(-6, 2), ylim=(1e-11, 1e2), xlabel=r"$V_\mathrm{GS}$ (V)", ylabel=r"$I_\mathrm{D}$ (A mm$^{-1}$)")
    sp.decades(a.yaxis), a.legend(title=r"$V_\mathrm{DS}$ (V)", loc="lower right"), sp.title(a, "$T$ = 300 K")
    q = np.linspace(20, 60, 17)
    r = sp.twin(b, sp.LINE[0], sp.LINE[1])
    b.plot(q, 21 - 0.012 * (q - 36) ** 2 + rng.normal(0, 0.15, q.size), color=sp.LINE[0], marker="o")
    r.plot(q, 2.1 + 0.0016 * (q - 38) ** 2 + rng.normal(0, 0.03, q.size), color=sp.LINE[1], marker="s", mfc="w")
    b.set(ylim=(4, 24), xlabel="Temperature (°C)", ylabel="Efficiency (%)"), r.set(ylim=(1.5, 5.5), ylabel="Voltage (V)")
    sp.bars(c, ["A", "B", "C"], {"As grown": [31, 38, 42], "Annealed": [44, 57, 69]}, err={"As grown": [3, 2, 3], "Annealed": [4, 3, 4]})
    c.set(ylim=(0, 95), ylabel="Yield (%)", xlabel="Process"), c.legend(loc="upper left")
    sp.boxes(d, [rng.normal(1.8 + 0.12 * k, 0.12 + 0.02 * k, 200) for k in range(5)], ["W1", "W2", "W3", "W4", "W5"])
    d.set(xlabel="Wafer", ylabel=r"$V_\mathrm{T}$ (V)")
    x = rng.normal(0, 1, 20000)
    h = e.hexbin(x, 0.8 * x + rng.normal(0, 0.5, x.size), gridsize=34, extent=(-4, 4, -4, 4), mincnt=1, cmap=sp.cmap("aura_deep"), linewidths=0, rasterized=True)
    e.plot([-4, 4], [-4, 4], color="black", ls="--", lw=0.8)
    e.set(xlim=(-4, 4), ylim=(-4, 4), xlabel="Method 1 (norm.)", ylabel="Method 2 (norm.)"), sp.colorbar(h, e, "Counts")
    p = np.linspace(-2, 2, 161)
    im = sp.image(f, np.exp(-(p[:, None] ** 2 + p ** 2)) * np.cos(5 * p), p, p, "div_slate_rose", -1, 1)
    f.set(xlabel=r"$x$ (µm)", ylabel=r"$y$ (µm)"), sp.colorbar(im, f, "Amplitude (a.u.)")
    sp.letters([a, b, c, d, e, f])
    sp.save(fig, DOCS / "devices", dpi=300, formats=("png",))


def compare():
    """同一批数据：上排是 matplotlib 默认样式，下排是 sci-plot。"""
    from PIL import Image
    rng = np.random.default_rng(2)
    x, y = np.linspace(0, 10, 21), np.linspace(0, 1, 60)
    s1, s2 = 1 - np.exp(-x / 2.5) + rng.normal(0, 0.015, x.size), 0.8 * (1 - np.exp(-x / 4)) + rng.normal(0, 0.015, x.size)
    X, Y = np.meshgrid(np.linspace(-3, 3, 121), np.linspace(-3, 3, 121))
    Z = np.exp(-X ** 2 - Y ** 2) + 0.6 * np.exp(-((X - 1.6) ** 2 + (Y + 1) ** 2) * 2)

    def draw(axs, new):
        a, b, c = axs
        a.plot(x, s1, marker="s" if new else "o", color="black" if new else None, label="Sample A")
        a.plot(x, s2, marker="o", color=sp.LINE[1] if new else None, label="Sample B", **(dict(mfc="w") if new else {}))
        a.set(xlabel="Time (s)", ylabel="Signal (V)"), a.legend(loc="lower right")
        for n, T in enumerate((100, 200, 300)):
            b.plot(y, np.exp(-((y - 0.5) / (0.08 + 0.05 * n)) ** 2) / (1 + 0.4 * n), color=sp.ordered(3)[n] if new else None, label=f"{T}" if new else f"T = {T} K")
        b.set(xlabel="Energy (eV)", ylabel="Intensity (a.u.)"), b.legend(title="$T$ (K)") if new else b.legend()
        if new:
            im = sp.image(c, Z, X[0], Y[:, 0]), b.set(xlim=(0, 1), ylim=(0, 1.1))
            sp.colorbar(im[0], c, "Intensity (a.u.)")
        else:
            im = c.imshow(Z, origin="lower", extent=(-3, 3, -3, 3))
            c.figure.colorbar(im, ax=c, label="Intensity (a.u.)")
        c.set(xlabel="x (µm)" if not new else r"$x$ (µm)", ylabel="y (µm)" if not new else r"$y$ (µm)")

    mpl.rcdefaults(), mpl.use("Agg")
    f0, ax0 = plt.subplots(1, 3, figsize=(11, 3.2), layout="constrained")
    draw(ax0, False)
    f0.savefig(DOCS / "_old.png", dpi=200)
    sp.use()
    f1, ax1 = sp.rows([[1, 1, "1:1"]], heights=40)
    draw(ax1, True)
    sp.letters(ax1)
    sp.save(f1, DOCS / "_new", dpi=300, formats=("png",))
    ims = [Image.open(DOCS / n).convert("RGB") for n in ("_old.png", "_new.png")]
    ims = [i.resize((2100, round(2100 * i.height / i.width)), Image.LANCZOS) for i in ims]
    out = Image.new("RGB", (2100, sum(i.height for i in ims) + 60), "white")
    out.paste(ims[0], (0, 0)), out.paste(ims[1], (0, ims[0].height + 60))
    out.save(DOCS / "before_after.png")
    [(DOCS / n).unlink() for n in ("_old.png", "_new.png")]


if __name__ == "__main__":
    DOCS.mkdir(exist_ok=True)
    todo = sys.argv[1:] or ["fields", "devices", "compare"]
    for name in todo:
        {"fields": fields, "devices": devices, "compare": compare}[name]()
