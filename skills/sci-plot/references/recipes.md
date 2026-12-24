# 各类图的写法

目录：[多子图排版](#多子图排版) · [曲线](#曲线) · [整数轴](#整数轴) · [对数轴](#对数轴) · [有序参数](#有序参数) · [堆叠曲线](#堆叠曲线) · [双纵轴](#双纵轴) · [柱状图](#柱状图) ·
[箱线和分布](#箱线和分布) · [前后对比](#前后对比) · [大量散点](#大量散点) · [场图和热图](#场图和热图) · [图像阵列](#图像阵列) · [混淆矩阵](#混淆矩阵) · [插图](#插图) · [方向图](#方向图) · [改旧图](#改旧图)

以下都假设已经 `import sciplot as sp; sp.use()`。

## 多子图排版

```python
fig, (a, b, c, d, e) = sp.rows([2, 3], aspect=[0.81, 0.78])     # 每行一个高宽比
fig, ax = sp.rows([[2, 1], 3])                                  # 第一行一宽一窄
fig, ax = sp.rows([[1, 1.1, "1:1"]], heights=40)                # 最后一张是正方形，框高 40 mm
```

- 先画完所有内容（轴名、色标、右纵轴、标题），最后 `sp.letters(...)`，它会量出实际占位再把边框撑满。
- 哪张放哪：重要的放第一行、给大一点。带色标的图放在同一行或同一列，绘图框一样宽，最整齐。
- 2 张对 4 张、3 张对 6 张这类成倍数的行，中间的边框也会自动对上，优先选这种组合。
- 双栏总高一般不超过 170 mm。一行三格的框高约 35–40 mm，一行两格约 40–60 mm。
- 一张图跨两行时用 `sp.place`：它的上边对齐右侧第一张的上边，下边对齐右侧最后一张的下边。

## 曲线

- 测量点少于约 40 个：标记加细线。点很密（频谱、场分布）：只画线，不加标记。
- 频谱、场分布这类连续量，横轴范围正好取数据范围，曲线从左框走到右框。带标记的点两端要留空，不然首尾标记只剩半个：
  `rows`、`panels` 自动留 4 %，自己设 `xlim` 或用 `place` 时要自己留。
- 只显示其中一段时，先把数据截到这一段再画。只设 `xlim` 的话，框外的线还留在 PDF 里，编辑部用 Illustrator 打开会冒出来。
- 纵轴上方留 5–25 % 的空给图例，曲线不碰框。
- 实验对模型：实验黑色实心方块，模型玫红空心圆或实线。
- 两三条线且旁边有空：用 `sp.tag(ax, x, y, "Annealed", 颜色)` 代替图例。

```python
ax.plot(f, exp, color="black", marker="s", lw=0.9, label="Experiment")
ax.plot(f, sim, color=sp.LINE[1], marker="o", mfc="w", lw=0.9, label="Simulation")
sp.band(ax, z, lo, hi, sp.LINE[0])                       # 误差带；含义写进图注
ax.errorbar(x, y, yerr=s, color=sp.LINE[0], marker="o", elinewidth=0.6)
```

## 整数轴

层数、循环次数、编号：先 `ax.set_xlim(0.3, 10.7)`，再 `sp.integers(ax.xaxis)`，刻度不会落在半整数上。

## 对数轴

`ax.set_yscale("log")` 之后刻度自动处理。跨 5 个数量级以上（转移曲线、暗电流）在设好范围后调用
`sp.decades(ax.yaxis)`，它按框高决定每几个量级标一个数。有 0 或负值时用 `ax.set_yscale("log", nonpositive="mask")`，
否则会画成一条掉到底的竖线；噪声段要带标记画，不然孤立的正值看不见。
轴名写线性量（`$I_\mathrm{D}$ (A)`），不写 log₁₀。`check` 会数出画不出来的点，告诉用户。

## 有序参数

栅压、温度、厚度的几个取值：`for y, c in zip(Y, sp.ordered(len(Y)))`，深到浅对应小到大。
图例加标题 `ax.legend(title=r"$V_\mathrm{G}$ (V)")`，条目只写数字，用 `label=f"${v}$"`，负号才和轴上的一样。超过 7 个取值就改用色标或画成二维图。
很多条曲线几乎重合时，上色也分不开：全部画成同色细线（`lw=0.4, alpha=0.4`），再叠一条中位数，差异有多大写进图注。

## 堆叠曲线

拉曼、XRD、不同温度的谱：每条加固定偏移，偏移量大于单条的峰值；纵轴 `yticks=[]`，轴名写 `Intensity (a.u., offset)`；
名字用 `sp.tag` 写在每条线上方的空处、同色。

## 双纵轴

```python
b = sp.twin(ax, sp.LINE[0], sp.LINE[1])
ax.plot(x, gain, color=sp.LINE[0], marker="o"); b.plot(x, nf, color=sp.LINE[1], marker="s", mfc="w")
```

两侧范围错开，让两条线不交叉。单位相同的两个量不要用双纵轴。

上横轴换算：`sp.topx(ax, lambda e: 1239.84 / e, lambda w: 1239.84 / w, "Wavelength (nm)")`（下轴是 eV）。有上横轴就不再加标题，条件用 `sp.tag` 写进框里。

## 柱状图

```python
sp.bars(ax, ["A", "B", "C"], {"Before": v0, "After": v1}, err={"Before": s0, "After": s1})
```

纵轴从 0 起，有负值时自动加零线。差别只有百分之几时柱状图看不出来，改画点图：`ax.errorbar` 加 `sp.categories`。
每组有原始点且不多于 20 个时，把点叠在柱上。百分比的柱：刻度只标到 100，上面的空留给图例。

## 箱线和分布

- 分类轴：`sp.boxes(ax, [数组…], 标签)`。
- 数值横轴（每个温度一个箱）：`sp.boxes(ax, [数组…], positions=T)`，箱宽和留边自动定。
- 两组并排：两次调用，`positions=x ± 0.2`、`width=0.32`、`label=名字`，最后设 `xlim` 和 `sp.categories(ax, 标签)`。

须是 5–95 % 分位，图注要写。直方图用 `ax.stairs(np.histogram(v, bins)[0], bins)`，几组叠放时只画轮廓线，不填色；箱宽要一致。

## 前后对比

同一批样品测两次（退火前后、镀膜前后），差别常常淹没在样品之间的差异里，均值加误差棒看不出来：
不多于 20 个就用灰细线把每个样品连起来，两端画点；更多就画逐个差值的直方图，加一条 0 线。

```python
ax.plot([0, 1], [before, after], color=sp.GRAY, lw=0.6)
ax.plot(np.zeros(n), before, "s", color="black"), ax.plot(np.ones(n), after, "o", color=sp.LINE[1])
ax.set_xlim(-0.4, 1.4), sp.categories(ax, ["Before", "After"])
```

## 大量散点

上千个点不要抽样：

```python
h = ax.hexbin(x, y, gridsize=50, mincnt=1, cmap=sp.cmap("aura_deep"), linewidths=0, rasterized=True)
sp.colorbar(h, ax, "Counts")
```

比较两种方法时画 y = x 虚线，两轴的范围和刻度都相同、绘图框取正方形（`"1:1"`），范围要包住全部点。

## 场图和热图

```python
fig, ax = sp.rows([2], aspect=np.ptp(x) / np.ptp(z))                # 两个方向都是长度：高 ÷ 宽按实际尺寸
for q, F in zip(ax, (E1, E2)):
    im = sp.image(q, abs(F).T, z, x, "aura_deep", vmin=0, vmax=v)   # 形状 (ny, nx)；复数场先取 abs 或 .real
    sp.colorbar(im, q, "|$E$| (a.u.)")                              # 每张一条；要对比就用同样的 vmin、vmax
```

- 几张图要比较时用同样的 vmin、vmax，每张各带自己的色标，图名用居中标题。相邻且纵轴相同时，右边的 `tick_params(labelleft=False)`。
- 两个方向都是长度时，绘图框的宽高比按实际尺寸给，不要拉伸。
- 上限用 99.5 分位会让少数点饱和，要在图注里写。
- 有正负的量：`cm="div_slate_rose"`，`vmin=-v, vmax=v`。
- 坐标不均匀（能量换成了波长）时 `sp.image` 会拒绝画，改用 `ax.pcolormesh(x, y, z, cmap=sp.cmap(), rasterized=True)`。
- 场图上的参考线两边都看得清：`path_effects=[withStroke(linewidth=1.4, foreground="white")]`（`matplotlib.patheffects`），文字不加描边。
- 显微图用比例尺，不画坐标轴（`ax.axis("off")`）。亮度、对比度整幅统一调，同一组图用同样的调整和比例尺，写进图注。

## 图像阵列

处理前后对比这类一排排小图，拼成一个数组再画，四边框和外沿对齐都不用另管：

```python
cell = lambda q: np.pad(q[::-1].astype(float), 1, constant_values=np.nan)        # 图像第 0 行在上，先翻过来；小图之间留一条白缝
A = np.vstack([np.hstack([cell(q) for q in row]) for row in [after, before]])    # 从下往上排
fig, ax = sp.rows([1], 183, aspect=A.shape[0] / A.shape[1])
sp.image(ax, A, cm="gray", vmin=0, vmax=1)
h = A.shape[0] / 2
ax.set_xticks([]), ax.set_yticks([h / 2 - 0.5, 1.5 * h - 0.5], ["After", "Before"]), ax.tick_params(which="both", length=0)
```

小图按固定规则选（每类第一张、前 10 张），不要挑好看的，规则写进图注。画完看一眼有没有上下颠倒。

## 混淆矩阵

`sp.image(ax, n, aspect="equal")`，`ax.invert_yaxis()`，两个轴都用 `sp.categories`，格子内写全部非零的数，色标照样要有，深格白字、浅格黑字，字号 5 pt。
对角线远大于其他格时用 `norm=LogNorm()`，错误才看得见。

## 插图

```python
i = sp.box(ax.inset_axes([0.55, 0.55, 0.4, 0.38]), nx=3, ny=3)
i.tick_params(labelsize=5.5)            # IEEE、AIP 去掉这行，字不能小于下限
```

放在空白处，只放大一个局部或给一条补充曲线。插图的轴名也要写，它往下多占约 5 mm，别压到主图的曲线。

## 方向图

极坐标没有四条边框，网格是唯一的读数依据，要留，但要细、要在曲线下面：

```python
ax = fig.add_axes([0.12, 0.1, 0.76, 0.8], projection="polar"); ax.plot(theta, dB)
ax.set_axisbelow(True), ax.grid(lw=0.4, color="#D0D0D0"), ax.set_rlim(-40, 0), ax.set_rgrids([-30, -20, -10], angle=100)   # 数字放在旁瓣少的方向
```

## 改旧图

已有 matplotlib 脚本：开头加 `sp.use()`，删掉旧的 rcParams 和 `spines[...].set_visible(False)`，对每个数据坐标系（包括 `twinx` 得到的）调用 `sp.box(ax)`，
插图换成 `ax.inset_axes`，
把左对齐的标题拆成 `sp.title` 和 `sp.letters`，`savefig(bbox_inches="tight")` 换成 `sp.save`。
只有图片没有数据时，问用户要数据；不要从图片上描点，除非用户要求并知道精度有限。
