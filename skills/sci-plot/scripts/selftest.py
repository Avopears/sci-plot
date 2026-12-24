# -*- coding: utf-8 -*-
"""改了 sciplot.py 或 scicheck.py 之后跑一遍：python selftest.py"""
import sys
import warnings

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import sciplot as sp


def _selftest() -> int:
    sp.use()
    x = np.linspace(0, 1, 60)
    fig, ax = sp.panels(1, 2, 120)
    for k in range(2):
        ax[k].plot(x, x ** (k + 1)), ax[k].set(xlabel="Voltage (V)", ylabel="Current (mA)"), sp.title(ax[k], ["Control", "Treated"][k])
    sp.letters(ax)
    good = sp.check(fig, quiet=True)
    ax[0].spines["top"].set_visible(False), ax[0].tick_params(direction="out", length=5)
    ax[1].set_title("left", loc="left"), ax[1].text(0.5, 0.5, "tiny", fontsize=3), ax[1].grid(True)
    bad = " ".join(s for _, s in sp.check(fig, quiet=True))
    f2 = plt.figure(figsize=(183 * sp.MM, 100 * sp.MM))              # 2 + 3 排版，右边没对齐
    for x0, y0, w in ((12, 6, 70), (95, 6, 70), (12, 56, 45), (74, 56, 45), (135, 56, 45)):
        sp.place(f2, x0, y0, w, 35)
    bad += " ".join(s for _, s in sp.check(f2, quiet=True))
    f3, a3 = sp.rows([2, 3], 183)
    a3[0].tick_params(top=True)
    sp.letters(a3)
    bad3 = " ".join(s for _, s in sp.check(f3, quiet=True))
    good += [q for q in [bad3] if "对齐" in q or "没有占满" in q]
    bad += bad3
    f4, (a, b, c, d) = sp.panels(1, 4, 183)                      # 这几种错以前都会显示“检查通过”
    sp.bars(a, ["A", "B"], {"One": [9, 9], "Two": [9, 9]}), a.set(ylim=(0, 10), ylabel="读数 (×10⁻³)"), a.legend(loc="upper left")
    b.plot(x, x * 5e-6), b.set_ylabel("Current (A)")
    c.plot(x, x), c.set_ylim(0, 0.5)
    d.plot(x, x * 9), d.tick_params(labelleft=False)
    sp.letters([a, b, c, d])
    bad += " ".join(s for _, s in sp.check(f4, quiet=True))
    f5, a = sp.panels(1, 1)
    sp.bars(a, ["A", "B"], {"One": [3, -2]})
    bad += "" if a.get_ylim()[0] < 0 else "负柱丢了"
    f6, a = sp.panels(1, 1)
    sp.boxes(a, [[1, 2, 3, np.nan]], ["A"])
    good += [q for q in ("负柱丢了",) if q in bad] + ([] if any(np.isfinite(q.get_ydata()).all() and len(q.get_ydata()) for q in a.lines) else ["含 NaN 的箱子丢了"])
    f7, a7 = sp.rows([2, 3], 183)                                # 色标外框和下一行的右边框对齐
    bar = sp.colorbar(sp.image(a7[1], np.outer(x, x)), a7[1], "I (a.u.)").ax
    sp.letters(a7), sp.letters(a7)                               # 重复调用不该叠出两套字母
    right = lambda q: q.get_position().x1 * 183      # noqa: E731
    good += [s for _, s in sp.check(f7, quiet=True) if "对齐" in s or "重叠" in s] + (["色标外框没对齐"] if abs(right(bar) - right(a7[4])) > 0.3 else [])
    p = a7[4].get_position()
    a7[4].set_position([p.x0, p.y0, p.width - 1 / 183, p.height])
    good += [] if any("右外沿对齐" in s for _, s in sp.check(f7, quiet=True)) else ["错开 1 mm 没查出来"]
    f8, (a, b) = sp.panels(1, 2, 183)                            # 文字类别和日期的刻度数字
    a.bar(["Ctrl", "Low", "High"], [1, 2, 3]), b.plot(np.arange("2026-01", "2026-06", dtype="datetime64[M]"), range(5))
    f8.canvas.draw()
    good += [] if [t.get_text() for t in a.get_xticklabels()] == ["Ctrl", "Low", "High"] else ["类别名写错"]
    good += [] if "Date" in type(b.xaxis.get_major_formatter()).__name__ and len({t.get_text() for t in b.get_xticklabels()}) == len(b.get_xticklabels()) else ["日期写错"]
    want = ["图例压在", "会印成方框", "轴端冒出", "超出坐标范围", "藏了纵轴数字", "缺上边框", "右外沿对齐", "上边框没有数据", "没有朝内", "太长", "没有居中", "最小的字", "网格线"]
    miss = [w for w in want if w not in bad]
    print("正常图：", good or "无问题", "\n坏图漏报：", miss or "无")
    return int(bool(good) or bool(miss))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    warnings.simplefilter("ignore")               # 坏图里故意用了缺字
    sys.exit(_selftest())
