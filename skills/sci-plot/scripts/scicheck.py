# -*- coding: utf-8 -*-
"""sci-plot 的检查：看最后印出来的图有没有毛病。由 sp.check(fig) 和 sp.save(fig, 路径) 调用。

FAIL 必须改（save 会拒绝存图），WARN 要看一眼再决定。
"""
from __future__ import annotations

import re

import matplotlib as mpl
import matplotlib.mathtext
import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.colors import to_hex, to_rgb
from matplotlib.container import BarContainer, ErrorbarContainer
from matplotlib.ft2font import FT2Font
from matplotlib.text import Text
from matplotlib.transforms import Bbox

import sciplot as sp

_MATH = mpl.mathtext.MathTextParser("path")
_SIDE = dict(left="左", right="右", top="上", bottom="下")


# ---- 认清每个坐标系是什么 -------------------------------------------------------
def _kind(ax) -> str:
    """data 普通图，image 场图，cbar 色标，twin 右纵轴。旧代码里原生的 colorbar、twinx 也认得。"""
    return getattr(ax, "_sp", None) or ("cbar" if getattr(ax, "_colorbar", None) else "twin" if sp._second(ax) else "data")


def _host(ax):
    """整个框落在另一张图里面的坐标系是插图（fig.add_axes 或 axes_grid1 画的），返回外面那张图。"""
    p = ax.get_position()
    for h in ax.figure.axes if _kind(ax) in ("data", "image") else ():
        q = h.get_position()
        if _kind(h) in ("data", "image") and q.x0 < p.x0 and p.x1 < q.x1 and q.y0 < p.y0 and p.y1 < q.y1:
            return h


def _parts(fig) -> list:
    """[(坐标系, 叫法, 种类)]，种类在 _kind 之外还有 inset 插图、top 上横轴。"""
    main = [ax for ax in fig.axes if _kind(ax) in ("data", "image") and _host(ax) is None]
    name = {ax: f"第 {k + 1} 张图" for k, ax in enumerate(main)}
    out = [(ax, name[ax], _kind(ax)) for ax in main]
    for ax in fig.axes:
        if ax in name:
            continue
        kind, home = _kind(ax), _host(ax)
        if home is None and kind == "twin":
            home = next((q for q in ax._twinned_axes.get_siblings(ax) if q in name), None)
        if home is None and kind == "cbar":
            m = getattr(getattr(ax, "_colorbar", None), "mappable", None)
            home = getattr(ax, "_sp_at", [getattr(m, "axes", None)])[0]
        what = {"twin": "右纵轴", "cbar": "色标"}.get(kind, "插图")
        out.append((ax, f"{name.get(home, '图')}的{what}", kind if kind in ("twin", "cbar") else "inset"))
    for ax, who, _ in list(out):
        out += [(c, f"{who}的插图", "inset") if isinstance(c, mpl.axes.Axes) else (c, f"{who}的上横轴", "top") for c in ax.child_axes]
    return out


def _mapped(ax):
    """这张图里用颜色表示数值的东西：imshow、pcolormesh、hexbin、带 c= 的散点。"""
    return next((q for q in [*ax.images, *ax.collections] if q.get_array() is not None and getattr(q, "filled", True)), None)      # 等高线的线不算


def _bar_label(ax) -> str | None:
    """这张图自己的色标的名字；没有色标返回 None。"""
    for c in ax.figure.axes:
        m = getattr(getattr(c, "_colorbar", None), "mappable", None)
        if m is not None and getattr(c, "_sp_at", (getattr(m, "axes", None),))[0] is ax:       # 挂在谁旁边就算谁的
            return c.get_ylabel() or c.get_xlabel() or " "


def _overlap(a, b) -> float:
    w, h = min(a.x1, b.x1) - max(a.x0, b.x0), min(a.y1, b.y1) - max(a.y0, b.y0)
    return max(w, 0) * max(h, 0) / max(min(a.width * a.height, b.width * b.height), 1e-9) if w > 0 and h > 0 else 0.0


# ---- 边框、刻度、标题 ----------------------------------------------------------
def _frame(ax, who, kind, R, fail, warn) -> None:
    tw, cat, k = getattr(ax, "_sp_twin", None), getattr(ax, "_sp_cat", ""), 72 / ax.figure.dpi
    box = ax.get_window_extent(R)
    second = tw or next((q for q in ax._twinned_axes.get_siblings(ax) if q is not ax), None)
    for s in _SIDE:
        if not (ax.spines[s].get_visible() or (s == "right" and second is not None and second.spines["right"].get_visible())):
            fail(f"{who}：缺{_SIDE[s]}边框")
    for name, axis, far in (("x", ax.xaxis, "top"), ("y", ax.yaxis, "right")):
        tk = (axis.get_major_ticks() or [None])[0]
        if name in cat or tk is None or not len(axis.get_majorticklocs()):
            continue
        if tk.get_tickdir() != "in":
            fail(f"{who}：{name} 轴刻度没有朝内")
        if tk.tick2line.get_visible() and not (far == "top" and not tk.tick1line.get_visible() and len(ax._twinned_axes.get_siblings(ax)) > 1):      # twiny 的刻度就在上边
            fail(f"{who}：{_SIDE[far]}边框没有数据，不该有刻度")
        size = tk.tick1line.get_markersize()
        if size > 3.0:
            fail(f"{who}：{name} 轴刻度长 {size:.1f} pt，太长（≤ 3 pt）")
        lo, hi = sorted(axis.get_view_interval())
        n = int(((axis.get_majorticklocs() >= lo) & (axis.get_majorticklocs() <= hi)).sum())
        if axis.get_scale() == "linear" and n > 8 and kind != "image":
            warn(f"{who}：{name} 轴有 {n} 个主刻度，偏多（3–6 个合适）")
    if any(g.get_visible() for g in [*ax.get_xgridlines(), *ax.get_ygridlines()]):
        fail(f"{who}：有网格线")
    if ax._left_title.get_text() or ax._right_title.get_text():
        fail(f"{who}：标题没有居中")
    if ax.title.get_text() and hasattr(ax, "_sp_top"):
        warn(f"{who}：有上横轴又有标题，标题会和字母、邻图的标题错开：去掉标题，条件用 tag() 写进框里")
    if len(ax.title.get_text()) > 40:
        warn(f"{who}：标题 {len(ax.title.get_text())} 个字符，太长")
    for axis, room, d in ((ax.xaxis, box.width, "width"), (ax.yaxis, box.height, "height")):
        if axis.label.get_text() and getattr(axis.label.get_window_extent(R), d) > 1.02 * room:
            warn(f"{who}：轴名“{axis.label.get_text()}”比坐标轴还长，改短")


# ---- 数据有没有丢、有没有画错 ------------------------------------------------------
def _data(ax, who, kind, R, fail, warn) -> None:
    k, f = 72 / ax.figure.dpi, ax.get_window_extent(R)
    (x0, x1), (y0, y1) = sorted(ax.get_xlim()), sorted(ax.get_ylim())
    xlog, ylog = ax.get_xscale() == "log", ax.get_yscale() == "log"
    outx, outy = (lambda v: (v < x0) | (v > x1)), (lambda v: (v < y0) | (v > y1))
    bars = [e for c in ax.containers for e in (c, getattr(c, "errorbar", None)) if isinstance(e, ErrorbarContainer)]
    caps = {q for e in bars for q in e.lines[1]}
    pts = [(q, "曲线", ax.convert_xunits(q.get_xdata()), ax.convert_yunits(q.get_ydata()), 0 if q.get_marker() in ("None", "", " ", None) else q.get_markersize())
           for q in ax.lines if q not in caps and len(q.get_xdata()) > 2 and q.get_transform() == ax.transData]
    pts += [(q, "散点", *np.ma.filled(q.get_offsets().astype(float), np.nan).T, np.sqrt(max(q.get_sizes(), default=0)))
            for q in ax.collections if isinstance(q, PathCollection) and q.get_offset_transform() == ax.transData]
    for q, s, x, y, size in pts:
        x, y = [np.ma.filled(np.ma.asarray(v, float), np.nan) for v in (x, y)]
        lost = ~np.isfinite(x + y) | ((x <= 0) & xlog) | ((y <= 0) & ylog)
        cut = ~lost & (outx(x) | outy(y) if s == "散点" else ~outx(x) & outy(y))         # 曲线常常只显示一段，横向不算
        s += "" if q.get_label().startswith("_") else f"“{q.get_label()}”"
        if lost.any() or cut.any():
            warn(f"{who}：{s} {len(x)} 个点里有 {lost.sum()} 个画不出来、{cut.sum()} 个超出坐标范围，告诉用户")
        px = ax.transData.transform(np.c_[x, y][~lost & ~outx(x) & ~outy(y)])
        near = int((np.minimum(px - [f.x0, f.y0], [f.x1, f.y1] - px).min(1) < 0.4 * size / k).sum()) if size and len(px) and q.get_clip_on() else 0
        if near > 0.04 * len(x):                   # 几百个点里碰到边的一两个不算
            warn(f"{who}：{s}有 {near} 个标记被边框切掉一半：ax.margins(x=0.05)，或者把范围放宽一点")
    n = sum(0 < (outx(v[:, 0]) | outy(v[:, 1])).sum() < len(v) for e in bars for c in e.lines[2] for v in (p.vertices for p in c.get_paths()) if len(v))
    if n:
        warn(f"{who}：有 {n} 根误差棒被坐标范围截断（对数轴画不出 ≤ 0 的一端），告诉用户")
    for c in [c for c in ax.containers if isinstance(c, BarContainer) and c.patches]:
        flat = c.orientation == "horizontal"
        b = np.array([[p.get_x(), p.get_width()] if flat else [p.get_y(), p.get_height()] for p in c.patches])
        (lo, hi), log = ((x0, x1), xlog) if flat else ((y0, y1), ylog)
        gone = int(((b.sum(1) > hi) | (b.sum(1) < lo)).sum())
        if log and lo <= 0:
            fail(f"{who}：对数轴的下限 ≤ 0，柱子全毁：重设范围")
        elif not log and not b[:, 0].any() and not lo <= 0 <= hi:
            fail(f"{who}：柱状图没有从 0 开始")
        elif gone:
            warn(f"{who}：有 {gone} 根柱子被坐标范围切掉，告诉用户")
    if kind == "twin":
        return
    # 图例、轴名、颜色
    if len({to_hex(q.get_color()) for q in ax.lines if q.get_linestyle() not in ("None", "") and len(q.get_xdata()) > 2}) > 7 and not _bar_label(ax):
        warn(f"{who}：线的颜色超过 7 种。有序参数用色标，否则拆图")
    fig = ax.figure
    handles, names = ax.get_legend_handles_labels()
    look = [(to_hex(q.get_color()), str(q._unscaled_dash_pattern), q.get_marker(), str(q.get_markerfacecolor()))
            for q in (getattr(h, "lines", [h])[0] for h in handles) if isinstance(q, mpl.lines.Line2D)]
    if len(set(look)) < len(look):
        warn(f"{who}：有两条曲线的颜色、线型、标记完全一样，图例里分不清：换颜色或拆图")
    listed = {t.get_text() for g in [*fig.legends, *[q.get_legend() for q in fig.axes]] if g for t in g.get_texts()}
    if len(look) > 1 and not ax.texts and not set(names) <= listed:
        warn(f"{who}：曲线有名字，却没有图例")
    bare = [s for s, axis, side in (("横", ax.xaxis, "x0"), ("纵", ax.yaxis, "y0"))       # 同一列或同一行里有一张写了轴名就算有
            if any(t.label1.get_visible() and re.fullmatch(r"[\d.\u2212-]+|\$\\mathdefault.*", t.label1.get_text()) for t in axis.get_major_ticks())
            and not any(getattr(q, f"get_{side[0]}label")() for q in fig.axes
                        if _kind(q) != "cbar" and abs(getattr(q.get_position(), side) - getattr(ax.get_position(), side)) < 0.01)
            and not getattr(fig, f"get_sup{side[0]}label")()]
    if bare:
        warn(f"{who}：{'、'.join(bare)}轴有数字，没有轴名")
    # 场图
    m = _mapped(ax)
    if m is not None and _bar_label(ax) is None and np.ndim(m.get_array()) < 3 and not re.match("gr[ae]y|binary|Greys|Grays", m.get_cmap().name):
        (warn if isinstance(m, PathCollection) else fail)(f"{who}：彩图没有色标。每张彩图都要有自己的一条：sp.colorbar(im, ax, \"|$E$| (a.u.)\")")
    if m is not None and m.get_clim()[0] < 0 < m.get_clim()[1] and re.match("div_|RdBu|coolwarm|bwr|seismic", m.get_cmap().name) and abs(float(m.norm(0)) - 0.5) > 0.02:
        warn(f"{who}：正负色带的 0 不在正中：vmin = -v，vmax = v")
    unit = [re.findall(r"\(([^()]*)\)\s*$", re.sub(r"\\(mathrm|rm|,)|[{}$ ]", "", v.get_text())) for v in (ax.xaxis.label, ax.yaxis.label)]
    if kind == "image" and unit[0] and unit[0] == unit[1] and re.fullmatch(r"([kcmnµμ]|\\mu)?m", unit[0][0]):
        real, drawn = (y1 - y0) / (x1 - x0), f.height / f.width
        if abs(drawn / real - 1) > 0.05:
            warn(f"{who}：两个方向都是长度，框的高 ÷ 宽是 {drawn:.2f}，实际尺寸是 {real:.2f}，图被拉伸：rows(aspect={real:.2f})")


# ---- 几张图之间 ---------------------------------------------------------------
def _align(fig, parts, fail, warn, tol: float = 0.3) -> None:
    """外沿齐平，同行对齐，没有“差一点对齐”的边；并排比较的图范围一致。单位毫米，上边从图顶算起。"""
    W, H = fig.get_size_inches() / sp.MM
    name = {ax: who for ax, who, _ in parts}
    P = []
    for ax, _, kind in parts:
        if kind in ("data", "image") and ax.get_visible() and ax.name != "polar":
            q = ax.get_position()
            P.append((ax, q.x0 * W, q.x1 * W, (1 - q.y1) * H, (1 - q.y0) * H))
    if len(P) < 2:
        return
    # 彩图和它右侧的色标算一块，对齐看色标的外框；文字不算
    bar = {ax: b[0].get_position().x1 * W for ax in name if (b := [c for c in sp._bars_of(ax) if c._sp_at[1] == "right"])}
    nat = {c._colorbar.mappable.axes: c.get_position().x1 * W for c in fig.axes if getattr(c, "_colorbar", None) and not getattr(c, "_sp_at", None) and c._colorbar.orientation == "vertical"}      # 原生色标只用来豁免
    hit = lambda a, b, i, j: min(a[j], b[j]) - max(a[i], b[i]) > 0.2 * min(a[j] - a[i], b[j] - b[i])      # noqa: E731
    G = (min(p[1] for p in P), max(bar.get(p[0], p[2]) for p in P), min(p[3] for p in P), max(p[4] for p in P))
    for p in P:
        o = [q for q in P if q is not p]
        # 紧贴大图的剖面（光斑图上边、右边的曲线）和大图同宽或同高，不要求再对齐外沿
        rib = lambda i, j: any(abs(q[i] - p[i]) <= tol and abs(q[i + 1] - p[i + 1]) <= tol and q[j + 1] - q[j] > p[j + 1] - p[j] + tol      # noqa: E731
                               and min(abs(q[j] - p[j + 1]), abs(q[j + 1] - p[j])) < 3 for q in o)
        side, tier = [q for q in o if hit(p, q, 3, 4)], [q for q in o if hit(p, q, 1, 2)]
        ends = ((1, "左", all(q[1] > p[1] - tol for q in side), G[0]), (2, "右", all(q[2] < p[2] + tol for q in side), G[1]),
                (3, "上", all(q[3] > p[3] - tol for q in tier), G[2]), (4, "下", all(q[4] < p[4] + tol for q in tier), G[3]))
        for k, s, outer, g in ends:
            if outer and abs(p[k] - g) > tol and not rib(*((1, 3) if k < 3 else (3, 1))) and not (k == 2 and min(abs(d.get(p[0], 1e9) - g) for d in (bar, nat)) <= tol):
                fail(f"{name[p[0]]}的{s}边框没有和整张图的{s}外沿对齐，差 {abs((bar.get(p[0], p[2]) if k == 2 else p[k]) - g):.1f} mm")
    for i, p in enumerate(P):                     # 同一行上下边框对齐；一张跨两行的大图除外
        for q in P[i + 1:]:
            span = any(hit(v, r, 1, 2) and hit(u, r, 3, 4) for u, v in ((p, q), (q, p)) for r in P if r is not p and r is not q)
            if hit(p, q, 3, 4) and not span and max(abs(p[3] - q[3]), abs(p[4] - q[4])) > tol:
                fail(f"{name[p[0]]}和{name[q[0]]}在同一行，上下边框没有对齐")
    far = lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1])) > 0.02 * max(abs(a[1] - a[0]), abs(b[1] - b[0]))      # noqa: E731
    shown = lambda a, n: any(t.label1.get_visible() and t.label1.get_text() for t in getattr(a, n + "axis").get_major_ticks())      # noqa: E731
    span = lambda a, n: np.log10(getattr(a, f"get_{n}lim")()) if getattr(a, f"get_{n}scale")() == "log" else getattr(a, f"get_{n}lim")()      # noqa: E731
    for p in P:                                   # 藏了数字，读者会拿左邻（纵轴）或正下方（横轴）那张的来读，范围就必须相同
        for n, s, k, near in (("y", "纵", 1, [q for q in P if q[2] <= p[1] + tol and hit(p, q, 3, 4)]), ("x", "横", 3, [q for q in P if q[3] >= p[4] - tol and hit(p, q, 1, 2)])):
            a, near = p[0], [q for q in near if shown(q[0], n)]
            if not near or not a.axison or shown(a, n) or n in getattr(a, "_sp_cat", "") or not any(t.tick1line.get_visible() for t in getattr(a, n + "axis").get_major_ticks()):
                continue
            b = min(near, key=lambda q: abs(q[k] - p[k]))[0]
            same = getattr(a, f"get_{n}scale")() == getattr(b, f"get_{n}scale")()
            if len(getattr(a, f"get_{n}ticks")()) and getattr(a, f"get_{n}label")() in ("", getattr(b, f"get_{n}label")()) and (not same or far(span(a, n), span(b, n))):
                fail(f"{name[a]}藏了{s}轴数字，范围却和{name[b]}不同")
    M = [(p[0], _mapped(p[0]), _bar_label(p[0])) for p in P if _bar_label(p[0]) and _mapped(p[0]) is not None]
    for i, (a, m, t) in enumerate(M):             # 每张都有自己的色标，看得懂，但同一个量范围不同就没法直接比
        for b, q, v in M[i + 1:]:
            if t == v and m.get_cmap() == q.get_cmap() and far(m.get_clim(), q.get_clim()):
                warn(f"{name[a]}和{name[b]}画的是同一个量，颜色范围却不同：要对比就用同样的 vmin、vmax")
    for k, s in ((1, "左"), (2, "右"), (3, "上"), (4, "下")):
        v = sorted((bar.get(p[0], p[2]) if k == 2 else p[k], name[p[0]]) for p in P)
        for (a, na), (b, nb) in zip(v[:-1], v[1:]):
            if tol < b - a < 3:
                warn(f"{na}和{nb}的{s}边框只差 {b - a:.1f} mm，看着像没对齐：对齐或拉开")
    tier = {}
    for p in P:
        tier.setdefault(round(p[3]), []).append(p[1])
    R = [sorted(v) for v in tier.values()]
    if any(max(abs(x - y) for x, y in zip(a, b)) > tol for i, a in enumerate(R) for b in R[i + 1:] if len(a) == len(b) > 1):
        warn("有两行的张数相同，但各列没有上下对齐")


# ---- 文字 --------------------------------------------------------------------
def _under(fig, texts, parts, warn) -> None:
    """文字、图例、插图底下有没有东西：先把它们藏起来重画一遍，再看那块地方的像素是不是一片底色。"""
    R = fig.canvas.get_renderer()

    def outside(b, t):                            # 框外的字（标题、轴名、数字、字母），底下应当是白的
        f = t.axes.get_window_extent(R) if t.axes else None
        return f is None or not (f.x0 < (b.x0 + b.x1) / 2 < f.x1 and f.y0 < (b.y0 + b.y1) / 2 < f.y1)

    legends = [(ax.get_legend(), who) for ax, who, _ in parts] + [(g, "整张图") for g in fig.legends]
    legends = [(g, w) for g, w in legends if g is not None and g.get_visible()]
    backed = {t for g, _ in legends if g.get_frame_on() for t in g.get_texts()}      # 有底框的图例不比底色
    own = [(f"“{s}”", b, t, w) for s, b, t, w in texts]
    own += [("图例", g.get_window_extent(R).padded(-0.4 * sp.SMALL / 72 * fig.dpi), g, w) for g, w in legends]
    ins = [("插图", c.get_tightbbox(R), c, w[:-3]) for c, w, kind in parts if kind == "inset"]
    lum = lambda c: float(np.dot(c, [0.2126, 0.7152, 0.0722]))                       # noqa: E731
    eng = fig.get_layout_engine()
    if eng:                                       # constrained_layout 的旧图：藏起文字时不要重新排版
        fig.set_layout_engine("none")
    for part in ([own, ins] if ins else [own]):
        keep = [(q[2], q[2].get_visible()) for q in own + (ins if part is ins else [])]
        for a, _ in keep:
            a.set_visible(False)
        fig.canvas.draw()
        px = np.asarray(fig.canvas.buffer_rgba())[::-1, :, :3].astype(float)
        for a, v in keep:
            a.set_visible(v)
        for s, b, a, w in part:
            z = px[max(int(b.y0) + 2, 0):int(b.y1) - 1, max(int(b.x0) + 2, 0):int(b.x1) - 1].reshape(-1, 3)
            if not len(z):
                continue
            word, mid = isinstance(a, Text), np.median(z, 0)
            out = word and "插图" not in w and outside(b, a)
            if word and a not in backed and a.get_bbox_patch() is None and abs(lum(mid / 255) - lum(to_rgb(a.get_color()))) < 0.3:
                warn(f"{w}：{s}和底色太接近，看不清：深底用白字，浅底用深字")
            if word and not out and a.axes is not None and _kind(a.axes) == "image":
                continue                          # 场图上的字，底下当然有东西，只比深浅
            if (abs(z - (255 if out else mid)).max(1) > 60).sum() > 2:
                warn(f"{w}：{s}压在曲线、点、柱子或边框上")
    if eng:
        fig.set_layout_engine(eng)
    fig.canvas.draw()


def _words(fig, texts, parts, R, fail, warn) -> None:
    W, H = fig.get_size_inches() * fig.dpi
    chars = {}
    for s, b, t, who in texts:
        file = mpl.font_manager.findfont(t.get_fontproperties())
        chars.setdefault(file, FT2Font(file).get_charmap())
        math = mpl.cbook.is_math_text(s)
        plain = re.sub(r"\$[^$]*\$", "", s) if math else s
        no = "".join(sorted({c for c in plain if ord(c) > 126 and ord(c) not in chars[file]}))
        if no:
            fail(f"{who}：“{s}”里的“{no}”字体里没有，会印成方框。上下标和符号写成数学式（$\\times10^{{-3}}$、$\\perp$），中文用 sp.use(\"Microsoft YaHei\")，没有就换成本机装了的中文字体")
        glyphs = _MATH.parse(s, 72, t.get_fontproperties()).glyphs if math else []
        if any(g[2] == 0xA4 and g[0].family_name == "STIXGeneral" for g in glyphs):      # mathtext 缺字时换成这个符号
            fail(f"{who}：“{s}”的 $ 里面有字体没有的字，会印成 ¤：上标写 ^{{-3}}，中文写在 $ 外面")
        if re.search(r"(^|[\s(])-\d", plain):
            warn(f"{who}：“{s}”的负号是连字符，和轴上的不一样：写成 $-2$")
        size = min((g[1] for g in glyphs), default=t.get_fontsize())
        if size < sp.FLOOR - 0.01:
            fail(f"{who}：“{s}”最小的字只有 {size:.1f} pt（下限 5 pt）")
        elif sp.FONT >= 8 and t.get_fontsize() < sp.SMALL - 0.01:
            warn(f"{who}：“{s}”只有 {t.get_fontsize():.1f} pt，这个期刊的字不小于 {sp.SMALL:g} pt")
        if b.x0 < -0.5 or b.y0 < -0.5 or b.x1 > W + 0.5 or b.y1 > H + 0.5:
            fail(f"{who}：“{s}”超出图的边界：letters() 要在内容都画完之后调用；用 place() 时把框往里挪")
    for i, (s, b, _, _) in enumerate(texts):
        for u, v, _, _ in texts[i + 1:]:
            if _overlap(b, v) > 0.08:
                fail(f"文字重叠：“{s}”和“{u}”")
    for c, who, kind in parts:
        for s, b, t, w in texts if kind == "cbar" else ():
            if t.axes is not c and _overlap(b, c.get_window_extent(R)) > 0.08:
                fail(f"{w}：“{s}”和色标重叠")
    for g in [g for g in [*fig.legends, *[ax.get_legend() for ax, _, _ in parts]] if g]:
        for s, b, t, who in texts:
            if t not in [*g.get_texts(), g.get_title()] and _overlap(b, g.get_window_extent(R).padded(-0.4 * sp.SMALL * fig.dpi / 72)) > 0.08:
                warn(f"{who}：图例压住了“{s}”")


# ---- 入口 --------------------------------------------------------------------
def check(fig, quiet: bool = False) -> list:
    """按 sci-plot 的规则检查一张图，返回 [(级别, 说明)]。"""
    if getattr(fig, "_sp_rows", None) and not getattr(fig, "_sp_tidy", False):
        sp.tidy(fig)
        fig._sp_tidy = False                      # 之后可能还要加东西，存图时再收紧一次
    fig.canvas.draw()
    R, out, texts = fig.canvas.get_renderer(), [], []
    W, H = fig.get_size_inches() * fig.dpi
    fail, warn = (lambda s: out.append(("FAIL", s))), (lambda s: out.append(("WARN", s)))

    def add(t, who):
        if t.get_visible() and t.get_text().strip():
            b = Text.get_window_extent(t, R)      # annotate 的箭头不算进文字
            ink = re.sub(r"\\[a-zA-Z]+|[{}$]", "", t.get_text()) if "$" in t.get_text() else t.get_text()
            if t.get_rotation() == 0 and not set(ink) & set("gjpqyQ,;()[]{}|_"):      # 没有下伸笔画的字，外框底下那一截是空的
                b = Bbox.from_extents(b.x0, b.y0 + 0.2 * t.get_fontsize() * fig.dpi / 72, b.x1, b.y1)
            if b.width > 0.5:
                texts.append((t.get_text().replace("\n", " "), b, t, who))

    parts = [q for q in _parts(fig) if q[0].get_visible() and q[0].axison]
    for ax, who, kind in parts:
        for axis in (ax.xaxis, ax.yaxis):
            lo, hi = sorted(axis.get_view_interval())
            for tk in [*axis.get_major_ticks(), *axis.get_minor_ticks()]:
                if lo - 1e-9 * abs(lo) <= tk.get_loc() <= hi + 1e-9 * abs(hi):
                    add(tk.label1, who), add(tk.label2, who)
            add(axis.label, who), add(axis.get_offset_text(), who)
            if axis.get_offset_text().get_text():
                warn(f"{who}：轴端冒出一个倍率，换单位（A → µA），或者把数据乘好、倍率写进轴名：Reading ($\\times10^{{-3}}$)")
        for t in [ax.title, ax._left_title, ax._right_title, *ax.texts]:
            add(t, who)
        lg = ax.get_legend()
        for t in [*lg.get_texts(), lg.get_title()] if lg else ():
            add(t, who)
            if len(t.get_text()) > 32:
                warn(f"{who}：图例“{t.get_text()}”太长，只留名字，数值写进图注")
        if ax.name == "polar":                    # 极坐标没有四条边框，只查文字
            continue
        if kind in ("data", "image", "inset"):
            _frame(ax, who, kind, R, fail, warn)
        if kind in ("data", "image", "twin"):
            _data(ax, who, kind, R, fail, warn)
    for t in [*fig.texts, *[t for g in fig.legends for t in g.get_texts()]]:
        add(t, "整张图")
    _under(fig, texts, parts, warn)
    _words(fig, texts, parts, R, fail, warn)
    _align(fig, [q for q in _parts(fig) if q[0].get_visible()], fail, warn)
    u = fig.dpi * sp.MM
    if H / u > 170:
        warn(f"总高 {H / u:.0f} mm。上限：Nature 170，AIP 211，IEEE 220")
    if texts:
        B = [b for _, b, _, _ in texts] + [ax.get_window_extent(R) for ax in fig.axes if ax.get_visible()]
        for v, s in ((min(b.x0 for b in B), "左"), (W - max(b.x1 for b in B), "右"), (min(b.y0 for b in B), "下"), (H - max(b.y1 for b in B), "上")):
            if v / u > 5:
                warn(f"{s}边空了 {v / u:.0f} mm，版面没有占满")
    out = list(dict.fromkeys(out))
    if not quiet:
        for lv, s in out:
            print(f"[{lv}] {s}")
        print("检查通过" if not out else f"共 {sum(a == 'FAIL' for a, _ in out)} 个 FAIL，{sum(a == 'WARN' for a, _ in out)} 个 WARN")
    return out
