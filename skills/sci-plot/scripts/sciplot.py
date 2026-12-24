# -*- coding: utf-8 -*-
"""sci-plot：四边框、刻度朝内、外沿齐平的论文数据图样式（matplotlib）。

    import sys; sys.path.insert(0, r"<skill>/scripts")
    import sciplot as sp

    sp.use()
    fig, ax = sp.rows([2, 3], width=183)             # 第一行 2 张、第二行 3 张，左右外框自动对齐并占满版面
    ax[0].plot(x, y, color=sp.LINE[0])
    sp.title(ax[0], "Control")                       # 框上方居中的短标题
    sp.letters(ax)                                   # 收紧排版，再加 a b c；最后调用
    sp.save(fig, "fig2")                             # 检查 + SVG / PDF / PNG

尺寸全部用毫米，字号和线宽用 pt。图按最终印刷尺寸画，存图时不裁边，所以文件里的字号就是纸上的字号。
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import AutoMinorLocator, LogLocator, MaxNLocator, NullLocator

for _s in (sys.stdout, sys.stderr):            # 英文系统的终端编码印不了中文，会在存图前就报错
    if hasattr(_s, "reconfigure") and (_s.encoding or "").lower().replace("-", "") != "utf8":
        _s.reconfigure(encoding="utf-8", errors="replace")

MM = 1 / 25.4
TICK, MINOR, FRAME = 2.2, 1.2, 0.6             # 主刻度长、次刻度长、边框线宽（pt）
FONT, SMALL, LETTER, FLOOR = 7.0, 6.5, 8.0, 5.0  # 轴名和标题、刻度数字和图例、面板字母、最小字号（pt）

# ---- 颜色 -------------------------------------------------------------------
# 默认配色：取前 N 个，不循环。LINE 画线和点，FILL 画柱和面积，PAIR 是同一色相的（深，浅）。
LINE = ["#0F4B81", "#D94F70", "#88B04B", "#92A8D1", "#9A214E", "#D98C8D"]
FILL = ["#B7D5F6", "#D94F70", "#45B5AA", "#E99460", "#92A8D1"]
PAIR = {"navy": ("#0F4B81", "#92A8D1"), "rose": ("#D94F70", "#EAA6C3"),
        "indigo": ("#605F9D", "#ADA7CB"), "wine": ("#9A214E", "#D98C8D")}
# 高被引物理、器件论文里最常见的黑、红、蓝一套。
CLASSIC = ["#000000", "#D7261E", "#1F4FA8", "#1E8A3C", "#B0329A", "#EF8A17"]
GRAY, SHADE = "#939598", "#ECF1FA"            # 参考线；层、拟合区间的浅色带

_BANDS = {
    "indigo_cream": ["#33344F", "#424263", "#50527A", "#666494", "#89739D", "#AC7FA6", "#CD8CAE", "#DEA8B7", "#EBC9C0", "#FAF1CA"],
    "aura_deep": ["#FADBC1", "#F0C6B0", "#E4B0A3", "#D79B99", "#C68892", "#B1768C", "#9A6687", "#805980", "#614E76", "#444368"],
    "slate_blush": ["#212638", "#606D97", "#A398B8", "#F0DAE6", "#FBF0F4"],
    "navy_blush": ["#132043", "#1F4172", "#F1B4BB", "#FDF0F0"],
    "div_slate_rose": ["#515A85", "#ECF4F8", "#C0627A"],
}


def cmap(name: str = "aura_deep", reverse: bool = False):
    """色带：先查自带的，没有再交给 matplotlib（viridis、magma……）。有正负的量用 div_ 开头的。"""
    if name in _BANDS:
        c = _BANDS[name][::-1] if reverse else _BANDS[name]
        return LinearSegmentedColormap.from_list(name + ("_r" if reverse else ""), c)
    return mpl.colormaps[name + ("_r" if reverse else "")]


def ordered(n: int, name: str = "indigo_cream", lo: float = 0.0, hi: float = 0.72) -> list:
    """同一参数的 n 个取值（温度、栅压、厚度……）：从一条色带上等距取色，避开太浅的一端。"""
    m = cmap(name)
    return [mpl.colors.to_hex(m(v)) for v in np.linspace(lo, hi, n)]


# ---- 样式 -------------------------------------------------------------------
def use(font: str = "Arial", size: float = 7.0) -> None:
    """设置 rcParams。画图前调用一次，之后不要再改字号常数。

    size 是轴名和标题的字号（pt），刻度和图例小半磅，面板字母大一磅。Nature、Science 系 7，AIP 8.5，IEEE 9.5。
    """
    global FONT, SMALL, LETTER
    have = {f.name for f in mpl.font_manager.fontManager.ttflist}
    want, font = font, next((f for f in (font, "Arial", "Helvetica", "Liberation Sans") if f in have), "DejaVu Sans")
    if font != want:
        print(f"没有装 {want}，改用 {font}：投稿前换成期刊要的字体")
    FONT, SMALL, LETTER = size, size - 0.5, size + 1
    find = lambda s: mpl.font_manager.findfont(mpl.font_manager.FontProperties(family=font, style=s))     # noqa: E731
    slanted = font if find("italic") != find("normal") else "Arial" if "Arial" in have else "DejaVu Sans"      # 雅黑没有斜体，变量借 Arial 的
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": [font, "Helvetica", "Liberation Sans", "DejaVu Sans"],
        "font.size": FONT, "axes.labelsize": FONT, "axes.titlesize": FONT, "axes.titleweight": "normal",
        "xtick.labelsize": SMALL, "ytick.labelsize": SMALL, "legend.fontsize": SMALL, "legend.title_fontsize": SMALL,
        "mathtext.fontset": "custom", "mathtext.rm": font, "mathtext.it": f"{slanted}:italic", "mathtext.bf": f"{font}:bold",
        "mathtext.default": "it", "axes.unicode_minus": True, "axes.formatter.use_mathtext": True,
        # 四边框；刻度朝内，只画在有数据的边（下、左；右纵轴由 twin() 加，上横轴由 topx() 加）
        "axes.linewidth": FRAME, "axes.edgecolor": "black", "axes.labelcolor": "black", "text.color": "black",
        "axes.spines.top": True, "axes.spines.right": True, "axes.spines.left": True, "axes.spines.bottom": True,
        "xtick.direction": "in", "ytick.direction": "in", "xtick.top": False, "ytick.right": False,
        "xtick.major.size": TICK, "ytick.major.size": TICK, "xtick.minor.size": MINOR, "ytick.minor.size": MINOR,
        "xtick.major.width": FRAME, "ytick.major.width": FRAME, "xtick.minor.width": FRAME * 0.8, "ytick.minor.width": FRAME * 0.8,
        "xtick.major.pad": 3.2, "ytick.major.pad": 2.6, "axes.labelpad": 2.2, "axes.titlepad": 3.0, "axes.titlelocation": "center",
        "xtick.color": "black", "ytick.color": "black", "axes.grid": False, "axes.axisbelow": False,
        "axes.xmargin": 0.0, "axes.ymargin": 0.06,
        "lines.linewidth": 1.0, "lines.markersize": 3.0, "lines.markeredgewidth": 0.7, "patch.linewidth": 0.5, "hatch.linewidth": 0.4,
        "errorbar.capsize": 1.5, "axes.prop_cycle": mpl.cycler(color=LINE),
        "legend.frameon": False, "legend.handlelength": 1.6, "legend.handletextpad": 0.5, "legend.labelspacing": 0.28,
        "legend.borderaxespad": 0.6, "legend.columnspacing": 1.0,
        "figure.facecolor": "white", "savefig.facecolor": "white", "figure.dpi": 150,
        "svg.fonttype": "none", "pdf.fonttype": 42, "ps.fonttype": 42,
    })
    try:                                       # 上下标默认缩到 0.7 倍，6.5 pt 的刻度会变成 4.6 pt；改到 0.78 倍，保证 ≥ 5 pt
        import matplotlib._mathtext as _m
        _m.SHRINK_FACTOR = 0.78
        # matplotlib 把 Arial 的 x 高算成约 1.8 倍，上标会飘起来；改成按字形实测
        _m.TruetypeFonts.get_xheight = lambda self, name, size, dpi: self.get_metrics(name, "it", "x", size, dpi).iceberg
    except Exception:                          # 换了 matplotlib 版本找不到这个常数时，check() 会报出过小的字
        pass


def _ticks(axis, n: int) -> None:
    axis.set_major_locator(MaxNLocator(nbins=n, steps=[1, 2, 5, 10], min_n_ticks=3))
    axis.get_major_locator()._sp = True            # 自动刻度：tidy() 改了框的大小后会重新定个数
    axis.set_minor_locator(AutoMinorLocator(2))
    axis.isDefault_majloc = axis.isDefault_minloc = True      # 日期、文字类别的数据来了，matplotlib 还能换成自己的定位器


def _bins(ax):
    (W, H), q = ax.figure.get_size_inches() / MM, ax.get_position()
    return int(np.clip(W * q.width // 9, 3, 7)), int(np.clip(H * q.height // 7, 3, 6))


def _second(ax) -> bool:
    """旧代码里 ax.twinx() 得到的右纵轴。"""
    return ax.yaxis.get_ticks_position() == "right" and len(ax._twinned_axes.get_siblings(ax)) > 1


def box(ax, nx: int | None = None, ny: int | None = None):
    """把任意一个坐标系改成四边框，刻度朝内、只在下边和左边。改旧图时直接对每个 ax 调用。

    nx、ny 是主刻度的最多间隔数，默认按绘图框的大小定：约每 9 mm 一个（横）、每 7 mm 一个（纵）。
    """
    if ax.name == "polar":
        return ax
    auto = _bins(ax)
    nx, ny = nx or auto[0], ny or auto[1]
    for s in ax.spines.values():
        s.set_visible(True), s.set_linewidth(FRAME)
    ax.grid(False)
    right = _second(ax)
    top = ax.xaxis.get_ticks_position() == "top" and len(ax._twinned_axes.get_siblings(ax)) > 1
    ax.tick_params(which="both", direction="in", top=top, right=right, bottom=not (right or top), left=not (right or top))
    ax.tick_params(which="major", length=TICK, width=FRAME), ax.tick_params(which="minor", length=MINOR, width=FRAME * 0.8)
    for axis, n in ((ax.xaxis, nx), (ax.yaxis, ny)):
        if axis.get_scale() == "linear" and isinstance(axis.get_major_locator(), MaxNLocator):
            _ticks(axis, n)
    ax._sp = getattr(ax, "_sp", "twin" if right else "data")
    return ax


def place(fig, x: float, y: float, w: float, h: float, **kw):
    """按毫米放一个坐标系：x、y 是绘图框左上角离图左边和上边的距离。不规则排版用它。"""
    W, H = fig.get_size_inches() / MM
    return box(fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H], **kw))


def rows(spec, width: float = 183.0, aspect=0.8, heights=None, style: bool = True):
    """按行排版：每一行都从同一条左边线排到同一条右边线，外沿齐平，占满整个宽度。

    spec     每行一项：整数 = 这一行几张等宽的图；列表 = 相对宽度，如 [2, 1]；"1:1" = 正方形（要给 heights）。
             rows([2, 3]) 就是第一行 2 张、第二行 3 张。
    aspect   绘图框的高 ÷ 宽，一个数或每行一个；同一行不等宽时按最宽的算。
    heights  绘图框的高（毫米），一个数或每行一个，给了就不看 aspect。
    style    False = 只用这里的排版，不套四边框和朝内刻度。
    边距和间距不用给：letters() 或 save() 会调用 tidy()，按轴名、数字、色标的实际大小自动定。
    返回 fig 和一维的坐标系数组（按行排）；只有一张图时直接返回这个坐标系。
    """
    spec = [[1] * q if isinstance(q, int) else list(q) for q in spec]
    each = lambda v: list(v) if isinstance(v, (list, tuple, np.ndarray)) else [v] * len(spec)          # noqa: E731
    fig = plt.figure(figsize=(width * MM, 60 * len(spec) * MM))
    grid = [dict(ratio=q, aspect=a, height=h, axes=[fig.add_axes([0.1, 0.1, 0.8, 0.8], label=f"{i}-{k}") for k in range(len(q))])
            for i, (q, a, h) in enumerate(zip(spec, each(aspect), each(heights)))]
    fig._sp_rows = grid
    _arrange(fig, {}, 12.0, 2.5, None)
    axs = [ax for g in grid for ax in g["axes"]]
    for ax in axs:
        ax._sp = "data"
        if style:
            box(ax)
    return fig, (axs[0] if len(axs) == 1 else np.array(axs, dtype=object))


def panels(nrows: int = 1, ncols: int = 1, width: float = 89.0, aspect=0.8, heights=None):
    """nrows × ncols 张等大的图，等于 rows([ncols] * nrows)。"""
    return rows([ncols] * nrows, width, aspect, heights)


def _arrange(fig, over: dict, left: float, right: float, pad: float | None):
    """由每张图四周的伸出量（毫米）算出所有绘图框的位置。over 为空时用初始估计。

    对齐看黑框，不看文字：彩图和它右侧的色标算一块，这一块的右边界是色标的外框。各行按“块”分宽度，
    所以每列左边框对齐，右边是色标外框和别的行的边框对齐；数字和轴名都伸在外面，和左边一样。
    """
    grid, W = fig._sp_rows, fig.get_size_inches()[0] / MM
    o = lambda ax: over.get(ax, (9.0, 1.0, 3.5, 8.0, 0.0))                                             # noqa: E731  左、右（从块的右边界算起）、上、下、色标占的宽度
    pad = 2.5 if pad is None else pad
    n, need, ext = [sum(g["ratio"]) if all(isinstance(q, int) for q in g["ratio"]) else len(g["axes"]) for g in grid], [], []
    for g in grid:
        A = g["axes"]
        need.append([o(a)[1] + o(b)[0] + pad for a, b in zip(A[:-1], A[1:])])
        ext.append([o(a)[4] for a in A])
    gap = []
    for i in range(len(grid)):                    # 张数相同的行逐列取最大，成倍数的行用同一个间距，这样中间的边框也上下对齐
        mate = [k for k in range(len(grid)) if k == i or (min(n[i], n[k]) > 1 and max(n[i], n[k]) % min(n[i], n[k]) == 0)]
        own = [max(v) for v in zip(*(need[k] for k in mate))] if all(len(need[k]) == n[i] - 1 for k in mate) else [max(max(need[k], default=0) for k in mate)] * (len(grid[i]["axes"]) - 1)
        gap.append([max(own) if max(own) - v < 5 else v for v in own])      # 差得不多的取一致
    y, put = max((o(a)[2] for a in grid[0]["axes"]), default=0) + 1.0, []
    for i, g in enumerate(grid):
        room, sq = W - left - right - sum(gap[i]), [q == "1:1" for q in g["ratio"]]
        if any(sq) and g["height"] is None:
            raise ValueError("有 1:1 的正方形时要给这一行的 heights")
        rest = room - sum(g["height"] + e for k, e in zip(sq, ext[i]) if k)
        tot = sum(q for q, k in zip(g["ratio"], sq) if not k) or 1
        w = [g["height"] if k else rest * q / tot - e for q, k, e in zip(g["ratio"], sq, ext[i])]
        if not any(sq) and len(w) > 1 and n[i] == sum(g["ratio"]) > len(w):      # [2, 1] 当成合并的格子，和 3 张一行的边框对齐
            c = (rest - max(gap[i]) * (n[i] - len(w))) / n[i]
            w = [c * q + max(gap[i]) * (q - 1) - e for q, e in zip(g["ratio"], ext[i])]
        if min(w) < 12:
            raise ValueError(f"第 {i + 1} 行的绘图框只剩 {min(w):.1f} mm 宽，太窄：减少张数或拆成两张图")
        h, x = g["height"] or g["aspect"] * max(w), left
        for ax, v, e, d in zip(g["axes"], w, ext[i], gap[i] + [0]):
            put.append((ax, x, y, v, h))
            x += v + e + d
        below = max(o(a)[3] for a in g["axes"])
        y += h + below + (max(o(a)[2] for a in grid[i + 1]["axes"]) + pad if i + 1 < len(grid) else 1.0)
    fig.set_size_inches(W * MM, y * MM)
    for ax, x, t, w, h in put:
        ax.set_position([x / W, 1 - (t + h) / y, w / W, h / y])
    for c in fig.axes:
        if getattr(c, "_sp_at", None):
            _put_bar(c)


def _bars_of(ax) -> list:
    """这张图自己的色标。"""
    return [c for c in ax.figure.axes if getattr(c, "_sp_at", None) and c._sp_at[0] is ax]


def _marked(ln) -> bool:
    if isinstance(ln, mpl.collections.PathCollection):
        return len(ln.get_offsets()) > 0
    return ln.get_marker() not in ("None", None, "", " ") and 0 < len(ln.get_xdata()) <= 40


class _Plain(mpl.ticker.LogFormatter):
    """不到一个数量级的对数轴写 2、3、4，不写 2×10⁰（挤在一起）。"""

    def __call__(self, v, pos=None):
        return f"{v:g}" if super().__call__(v, pos) else ""


def tidy(fig, edge: float = 1.0, pad: float = 2.5):
    """收紧 rows() / panels() 的排版：量出轴名、数字、色标、右纵轴实际占多少地方，再把绘图框撑满。

    edge = 内容离图边的距离，pad = 相邻两张图的内容之间的距离（毫米）。letters() 和 save() 会自动调用。
    """
    for axis in [q for ax in fig.axes for q in (ax.xaxis, ax.yaxis) if q.get_scale() == "log"]:
        lo, hi = sorted(axis.get_view_interval())
        if 1e-3 <= lo and hi < 1e4 and hi < 10 * lo and isinstance(axis.get_minor_formatter(), mpl.ticker.LogFormatter):
            axis.set_major_formatter(_Plain()), axis.set_minor_formatter(_Plain())
    if not getattr(fig, "_sp_rows", None):
        return fig
    if any(a.figure is None for g in fig._sp_rows for a in g["axes"]):
        raise ValueError("rows() 排好的图里有一张被删掉了：按实际张数重排，如 rows([3, 2])")
    for ax in [a for g in fig._sp_rows for a in g["axes"]]:      # 离散点的两端留 4 %，首尾的标记才不会被边框切掉一半
        both = [b for b in (ax, getattr(ax, "_sp_twin", None)) if b is not None]
        if ax.get_autoscalex_on() and any(_marked(q) for b in both for q in [*b.lines, *b.collections] if isinstance(q, (mpl.lines.Line2D, mpl.collections.PathCollection))):
            [b.margins(x=0.04) for b in both]
    for _ in range(3):
        fig.canvas.draw()
        R, u, over = fig.canvas.get_renderer(), fig.dpi * MM, {}
        for ax in [a for g in fig._sp_rows for a in g["axes"]]:
            f, tw = ax.get_window_extent(R), getattr(ax, "_sp_twin", None)
            b = [f] + [q.get_tightbbox(R) for q in (ax, tw, *_bars_of(ax)) if q is not None and q.get_visible()]
            b = [q for q in b if q is not None]
            reach = max(max(q.x1 for q in b) - f.x1, 0) / u
            bar = max([c.get_window_extent(R).x1 - f.x1 for c in _bars_of(ax) if c._sp_at[1] == "right"], default=0) / u
            over[ax] = (max(f.x0 - min(q.x0 for q in b), 0) / u, reach - bar, max(max(q.y1 for q in b) - f.y1, 3.4 * u) / u,
                        max(f.y0 - min(q.y0 for q in b), 0) / u, bar)
        for ax in over:
            for axis, k in zip((ax.xaxis, ax.yaxis), _bins(ax)):
                if getattr(axis.get_major_locator(), "_sp", False):
                    axis.get_major_locator().set_params(nbins=k)
        _arrange(fig, over, max(over[g["axes"][0]][0] for g in fig._sp_rows) + edge, max(over[g["axes"][-1]][1] for g in fig._sp_rows) + edge, pad)
    fig._sp_tidy = True
    return fig


# ---- 文字 -------------------------------------------------------------------
def title(ax, text: str):
    """绘图框上方居中的短标题：写条件、样品或物理量的名字，不写结论，也不写成句子。"""
    return ax.set_title(text, loc="center", fontsize=FONT, fontweight="normal", pad=3.0)


def letters(axs, style: str = "nature", start: int = 0, dx: float | None = None):
    """面板字母，放在绘图框左上角外侧，和标题同一条基线，同一列左对齐。最后调用（要先有轴名）。

    style：nature → a；science → A；paren → (a)（AIP、Optica）；below → (a) 放在每张图下方居中（IEEE Transactions 模板的写法）。
    dx：字母左边离绘图框的毫米数，默认对齐到轴名左缘。
    """
    axs = list(np.atleast_1d(axs))
    for ax in axs:                                # 重复调用时先去掉上一次的字母
        if getattr(ax, "_sp_letter", None) is not None:
            ax._sp_letter.remove()
            ax._sp_letter = None
    if style == "below":
        for i, ax in enumerate(axs):
            old, now = getattr(ax, "_sp_xlabel", ("", None)), ax.get_xlabel()
            name = old[0] if now == old[1] else now      # 重复调用时从不带字母的轴名拼起
            ax._sp_xlabel = name, f"{name}\n({chr(97 + start + i)})".lstrip("\n")
            ax.set_xlabel(ax._sp_xlabel[1], linespacing=1.4)
        return tidy(axs[0].figure)
    fig = tidy(axs[0].figure)
    fig.canvas.draw()
    R, (W, H) = fig.canvas.get_renderer(), fig.get_size_inches() * fig.dpi
    pos = [ax.get_position() for ax in axs]
    edge = [min(ax.yaxis.get_tightbbox(R).x0 if ax.yaxis.get_tightbbox(R) else p.x0 * W, p.x0 * W) for ax, p in zip(axs, pos)]
    for i, ax in enumerate(axs):                  # 有上横轴时，字母让到它最左边那个数字的外侧
        if hasattr(ax, "_sp_top"):
            edge[i] = min(edge[i], ax._sp_top.xaxis.get_tightbbox(R).x0 - 0.9 * LETTER / 72 * fig.dpi)
    out, bars = [], [c.get_tightbbox(R) for c in fig.axes if getattr(c, "_sp", None) in ("cbar", "twin")]
    for i, (ax, p) in enumerate(zip(axs, pos)):
        same = [e for e, q in zip(edge, pos) if abs(q.x0 - p.x0) < 1e-3]
        near = [b.x1 + 0.5 * MM * fig.dpi for b in bars if b.x1 < p.x0 * W and b.y0 < p.y1 * H < b.y1 + LETTER]      # 左邻的色标：字母不站到它头上
        x = p.x0 - dx * MM / fig.get_size_inches()[0] if dx is not None else max([min(same), 0.002 * W] + near) / W
        c = chr(97 + start + i)
        s = {"nature": c, "science": c.upper(), "paren": f"({c})"}[style]
        out.append(fig.text(x, p.y1 + 3.0 / 72 * fig.dpi / H, s, fontsize=LETTER, fontweight="bold", ha="left", va="baseline"))
        ax._sp_letter = out[-1]
    return out


def tag(ax, x: float, y: float, text: str, color: str = "black", frac: bool = False, **kw):
    """图内文字：曲线旁边的同色名字，或者 T = 300 K 这样的条件。frac=True 时 x、y 是 0–1 的框内位置。"""
    kw = {"fontsize": SMALL, "ha": "left", "va": "center", **kw}
    return ax.text(x, y, text, color=color, transform=ax.transAxes if frac else ax.transData, **kw)


# ---- 坐标轴 -----------------------------------------------------------------
def categories(ax, labels, axis: str = "x"):
    """分类轴：刻度线去掉（类别之间没有数值），另一个方向仍是四边框、朝内刻度。"""
    a = ax.xaxis if axis == "x" else ax.yaxis
    a.set_major_locator(mpl.ticker.FixedLocator(range(len(labels)))), a.set_minor_locator(NullLocator())
    a.set_major_formatter(mpl.ticker.FixedFormatter([str(s) for s in labels]))
    ax.tick_params(axis=axis, which="both", length=0)
    lo, hi = sorted(getattr(ax, f"get_{axis}lim")())
    if getattr(ax, f"get_autoscale{axis}_on")() and (lo > -0.4 or hi < len(labels) - 0.6):     # 没设过范围：两端留出半格，首尾的点才不压边框
        getattr(ax, f"set_{axis}lim")(*(-0.6, len(labels) - 0.4)[::-1 if a.get_inverted() else 1])
    ax._sp_cat = getattr(ax, "_sp_cat", "") + axis
    return ax


def twin(ax, left: str, right: str):
    """双纵轴：左右两条边框、刻度和数字各用自己曲线的颜色，上下仍是黑色。返回右边的坐标系。"""
    b = ax.twinx()
    b._sp = "twin"
    ax.tick_params(axis="y", which="both", right=False, colors=left), ax.spines["left"].set_color(left), ax.yaxis.label.set_color(left)
    b.tick_params(axis="y", which="both", left=False, right=True, direction="in", colors=right)
    b.tick_params(axis="x", which="both", top=False, bottom=False)
    for s in ("left", "top", "bottom"):
        b.spines[s].set_visible(False)
    ax.spines["right"].set_visible(False), b.spines["right"].set_color(right), b.yaxis.label.set_color(right)
    _ticks(b.yaxis, 5)
    ax._sp_twin = b
    return b


def integers(axis):
    """整数轴（层数、循环次数、编号）：主次刻度都只落在整数上。先设好范围再调用。"""
    lo, hi = sorted(axis.get_view_interval())
    ax = axis.axes
    side = ax.get_position().width * ax.figure.get_size_inches()[0] if axis.axis_name == "x" else ax.get_position().height * ax.figure.get_size_inches()[1]
    axis.set_major_locator(MaxNLocator(nbins=int(np.clip(side / MM // 7, 3, 7)), integer=True, steps=[1, 2, 5, 10]))
    axis.set_minor_locator(mpl.ticker.MultipleLocator(1) if hi - lo <= 25 else NullLocator())


class _Spaced(MaxNLocator):
    """换算后刻度不等距：从稀的一端往密的一端挑，离上一个不到约 3 个字宽的跳过。"""

    def __call__(self):
        v, ax = np.asarray(super().__call__()), self.axis.axes
        v = v[(v >= min(ax.get_xlim())) & (v <= max(ax.get_xlim()))]
        px, keep = ax.transData.transform(np.c_[v, 0 * v])[:, 0], []
        order = np.argsort(px)
        if len(v) > 2 and px[order[1]] - px[order[0]] < px[order[-1]] - px[order[-2]]:
            order = order[::-1]
        for i in order:
            if not keep or abs(px[i] - px[keep[-1]]) > 3.2 * SMALL / 72 * ax.figure.dpi:
                keep.append(i)
        return np.sort(v[keep])


def topx(ax, forward, inverse, label: str):
    """上横轴换算成另一个量（能量 ↔ 波长）：它有数据，所以上边框有刻度和数字。forward、inverse 是互逆的函数。"""
    b = ax.secondary_xaxis("top", functions=(forward, inverse))
    b.tick_params(which="both", direction="in"), b.tick_params(which="major", length=TICK, width=FRAME)
    b.set_xlabel(label), b.xaxis.set_major_locator(_Spaced(nbins=7, steps=[1, 2, 5, 10])), b.xaxis.set_minor_locator(NullLocator())
    b.xaxis.label.set_va("bottom")                # 默认按基线放，括号的下半截会压到数字
    ax._sp_top = b
    return b


def decades(axis, every: int | None = None):
    """对数轴：每隔 every 个数量级标一个数字。默认按轴长自动定，保证数字之间至少隔 5 mm。先设好范围再调用。"""
    if every is None:
        ax, n = axis.axes, abs(np.diff(np.log10(axis.get_view_interval()))[0])
        side = ax.get_position().width * ax.figure.get_size_inches()[0] if axis.axis_name == "x" else ax.get_position().height * ax.figure.get_size_inches()[1]
        every = max(1, math.ceil(n * 5 / (side / MM)))
    axis.set_major_locator(LogLocator(base=10, subs=(1.0,), numticks=99) if every == 1 else mpl.ticker.FixedLocator([10.0 ** k for k in range(-60, 61, every)]))
    axis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10) / 10 if every == 1 else (1.0,), numticks=999))
    axis.set_minor_formatter(mpl.ticker.NullFormatter())


# ---- 图像、色标 --------------------------------------------------------------
def image(ax, z, x=None, y=None, cm="aura_deep", vmin=None, vmax=None, **kw):
    """场图、热图。z 的形状是 (ny, nx)；x、y 是均匀取样的坐标。刻度朝内，颜色按图边缘的明暗自动取黑或白。"""
    if np.ndim(z) != 2:
        raise ValueError("sp.image 只画二维数值；RGB 照片用 ax.imshow(z)")
    if np.iscomplexobj(z):
        raise ValueError("z 是复数场，直接画只剩实部：先取 abs(E)，或者 E.real 配有正负的色带")
    z, ext = np.ma.filled(np.ma.asarray(z, float), np.nan), []      # 掩膜当缺失值，留白
    x, y = [np.arange(n) if v is None else np.asarray(v, float) for v, n in ((x, z.shape[1]), (y, z.shape[0]))]
    if z.shape[:2] != (len(y), len(x)):
        raise ValueError(f"z 是 {z.shape[0]} 行 {z.shape[1]} 列，y 有 {len(y)} 个、x 有 {len(x)} 个：z 的形状要是 (ny, nx)，是不是忘了转置 z.T")
    for v in (x, y):
        half = (v[-1] - v[0]) / (len(v) - 1) / 2 if len(v) > 1 else 0.5
        if abs(v - np.linspace(v[0], v[-1], len(v))).max() > abs(half):
            raise ValueError("坐标不是均匀取样（比如能量换成了波长），这样画位置会错：改用 ax.pcolormesh(x, y, z, rasterized=True)")
        ext += [v[0] - half, v[-1] + half]
    m = cmap(cm) if isinstance(cm, str) else cm
    im = ax.imshow(z, origin="lower", extent=ext, aspect=kw.pop("aspect", "auto"), cmap=m, vmin=vmin, vmax=vmax, interpolation="none", rasterized=True, **kw)
    ax._sp = "image"
    rgb = im.cmap(im.norm(z))
    rgb = rgb[..., :3] * rgb[..., 3:] + 1 - rgb[..., 3:]          # 缺失值是透明的，看到的是白底
    k = [max(1, round(0.03 * n)) for n in z.shape]
    rim = np.concatenate([rgb[:k[0]].reshape(-1, 3), rgb[-k[0]:].reshape(-1, 3), rgb[:, :k[1]].reshape(-1, 3), rgb[:, -k[1]:].reshape(-1, 3)])
    dark = float(np.nanmean(rim @ [0.2126, 0.7152, 0.0722])) < 0.5
    ax.tick_params(which="both", color="white" if dark else "black")
    ax.tick_params(labelcolor="black")
    return im


def _put_bar(c):
    """把色标放到它那张图旁边（排版变动后重放一次）。"""
    ax, side, size, gap = c._sp_at
    if side == "top" and (ax.get_title() or sum(getattr(a, "_sp", "") in ("data", "image") for a in c.figure.axes) > 1):
        gap = max(gap, (3.0 + 1.2 * LETTER) * 0.353)      # 标题和字母贴着框，色标在它们上面
    (W, H), p = c.figure.get_size_inches() / MM, ax.get_position()
    c.set_position([p.x1 + gap / W, p.y0, size / W, p.height] if side == "right" else [p.x0, p.y1 + gap / H, p.width, size / H])


def colorbar(im, ax, label: str = "", side: str = "right", size: float = 2.0, gap: float = 1.2, n: int = 5):
    """色标：和绘图框等高（或等宽），细边框，短刻度朝内。每张彩图都要有自己的一条。

    要比较的几张图，把 vmin、vmax 设成一样，不要共用一条色标。side="top" 横放在标题和字母上面。
    """
    if ax.figure.get_layout_engine() is not None:
        raise ValueError("这张图用了 constrained_layout 或 tight_layout：色标改用 fig.colorbar(im, ax=ax)，或者用 sp.rows() 重排")
    c = ax.figure.add_axes([0, 0, 0.1, 0.1], label=f"bar{len(ax.figure.axes)}")
    c._sp_at = (ax, side, size, gap)
    _put_bar(c)
    c._sp = "cbar"
    b = ax.figure.colorbar(im, cax=c, orientation="vertical" if side == "right" else "horizontal")
    b.outline.set_linewidth(FRAME)
    if isinstance(im.norm, mpl.colors.LogNorm):   # 对数颜色：两个量级以上用自带的 10 的幂，不到就标 1、2、5
        if im.norm.vmax / im.norm.vmin < 100:
            b.locator, b.formatter = LogLocator(subs=(1, 2, 5)), mpl.ticker.FormatStrFormatter("%g")
    elif not isinstance(im.norm, (mpl.colors.SymLogNorm, mpl.colors.BoundaryNorm)):
        b.locator = MaxNLocator(nbins=n, steps=[1, 2, 5, 10])
    b.update_ticks(), b.minorticks_off()
    c.tick_params(which="major", direction="in", length=1.5, width=FRAME * 0.8, top=False, left=False)
    if side == "top":
        c.xaxis.set_ticks_position("top"), c.xaxis.set_label_position("top"), c.xaxis.label.set_va("bottom")
    b.set_label(label)
    return b


# ---- 常用图 -----------------------------------------------------------------
def bars(ax, groups, series: dict, err: dict | None = None, colors=None, width: float = 0.78):
    """分组柱：实色、细深色描边，纵轴从 0 起（有负值时加一条零线），柱顶不写数字。series = {图例名: 各组的值}。"""
    n, err = len(series), err or {}
    colors = colors or ([LINE[0]] if n == 1 else FILL if n > 2 else list(PAIR["navy"]))
    if set(err) - set(series):
        raise ValueError(f"err 里的 {sorted(set(err) - set(series))} 在 series 里没有，误差棒会悄悄消失")
    if n > len(colors):
        raise ValueError(f"{n} 组，只有 {len(colors)} 种颜色：拆图，或者自己给 colors")
    w, x = width / n, np.arange(len(groups))
    for k, (name, v) in enumerate(series.items()):
        ax.bar(x + (k - (n - 1) / 2) * w, v, w, color=colors[k], edgecolor="black", linewidth=0.4, label=name,
               yerr=err.get(name), error_kw={"elinewidth": 0.6, "capthick": 0.6, "capsize": 1.4})
    ax.set_xlim(-0.6, len(groups) - 0.4)
    if ax.dataLim.y0 < 0:                          # 有负值，或误差棒伸到 0 以下；都为正时 matplotlib 自己从 0 起
        ax.axhline(0, color="black", lw=FRAME)
    return categories(ax, groups)


def boxes(ax, data, labels=None, color: str = LINE[0], width: float | None = None, whis=(5, 95), positions=None, label: str | None = None):
    """箱线图：细线、浅填充，中位线用主色，默认须到 5–95 % 分位，不画离群点（图注里写明）。

    只给 labels：分类轴。给 positions：放在这些横坐标上（数值轴，或并排的两组），width 是数据单位，
    默认取最小间隔的 0.55 倍，两端各留一格；并排两组时自己给 width，画完再调用 categories()。label 是图例名。
    """
    if labels is not None and len(labels) != len(data):
        raise ValueError(f"{len(data)} 组数据，{len(labels)} 个标签：每组一个数组，二维数组传 data.T")
    raw = [np.ma.filled(np.ma.asarray(v, float), np.nan).ravel() for v in data]
    data = [v[np.isfinite(v)] for v in raw]        # 有一个 NaN，matplotlib 就会让整只箱子消失
    if sum(map(len, raw)) > sum(map(len, data)):
        none = [str(labels[i] if labels is not None else i + 1) for i, v in enumerate(data) if not len(v)]
        print(f"boxes：去掉 {sum(map(len, raw)) - sum(map(len, data))} 个缺失值，写进图注" + (f"；{'、'.join(none)} 整组没有数据" if none else ""))
    p = np.arange(len(data), dtype=float) if positions is None else np.asarray(positions, float)
    step = np.diff(np.sort(p)).min() if len(p) > 1 else 1.0
    line = dict(color=color, linewidth=0.7)
    ax.boxplot(data, positions=p, widths=width or 0.55 * step, whis=whis, showfliers=False, patch_artist=True, manage_ticks=False,
               boxprops=dict(facecolor=mpl.colors.to_rgba(color, 0.22), edgecolor=color, linewidth=0.7), whiskerprops=line, capprops=line,
               medianprops=dict(color=color, linewidth=1.2))
    if label:                                  # 图例的色块和箱体同色、同描边
        ax.add_patch(mpl.patches.Rectangle((0, 0), 0, 0, facecolor=mpl.colors.to_rgba(color, 0.22), edgecolor=color, linewidth=0.7, label=label))
    ax.set_xlim(p.min() - 0.6 * step, p.max() + 0.6 * step) if positions is None else ax.set_xlim(p.min() - step, p.max() + step)
    if labels is not None and positions is None:
        categories(ax, labels)
    return ax


def band(ax, x, lo, hi, color: str, alpha: float = 0.22):
    """误差带或范围。"""
    return ax.fill_between(x, lo, hi, color=color, alpha=alpha, linewidth=0)


# ---- 检查与保存 --------------------------------------------------------------
def check(fig, quiet: bool = False) -> list:
    """检查一张图，返回 [(级别, 说明)]。FAIL 必须改，WARN 要看一眼再决定。规则在同目录的 scicheck.py。"""
    from scicheck import check as run
    return run(fig, quiet)


def save(fig, path, dpi: int = 600, formats=("svg", "pdf", "png"), strict: bool = True):
    """检查后按原尺寸存图（不裁边，字号不变）。有 FAIL 时不存；确有理由时 strict=False。"""
    if not getattr(fig, "_sp_tidy", False):
        tidy(fig)
    bad = [s for lv, s in check(fig) if lv == "FAIL"]
    if bad and strict:
        raise SystemExit("有 FAIL，没有存图：改好再存，或者说明理由后用 strict=False")
    path = Path(path)
    if path.suffix.lower() in (".svg", ".pdf", ".png", ".tif", ".tiff", ".eps"):
        path = path.with_suffix("")
    path.parent.mkdir(parents=True, exist_ok=True)
    for f in formats:
        fig.savefig(path.with_name(path.name + "." + f), dpi=dpi)
    w, h = fig.get_size_inches() / MM
    print(f"已存 {path.name}（{w:.0f} × {h:.0f} mm）：{', '.join(formats)}")
