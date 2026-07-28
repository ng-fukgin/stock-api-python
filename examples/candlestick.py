"""用本库抓取的真实数据绘制 K 线图（蜡烛图 + 均线 + 成交量）。

依赖：matplotlib、requests（已在本项目虚拟环境中安装）。

用法：
    python examples/candlestick.py                # 默认：贵州茅台 SH600519，120 根日K
    python examples/candlestick.py SZ300750 90    # 指定代码与根数
    python examples/candlestick.py SH600519 120 out.png

说明：
    - 数据来自腾讯行情接口（无频率限制），使用前复权。
    - 颜色遵循 A 股习惯：涨=红，跌=绿。
"""

import os
import sys
import datetime as dt

# 让脚本在「项目根目录」下也能直接 import stock_api
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import matplotlib
matplotlib.use("Agg")  # 无界面环境，必须放在 import pyplot 之前
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager
from stock_api.stocks.kline import TencentKline


# ------------------------- 中文/英文标题字体 -------------------------
def _cjk_font() -> FontProperties | None:
    """在已安装字体中找一个支持中文的字体；找不到则返回 None（改用英文标题）。"""
    # 候选字体名关键字，优先黑体/雅黑等无衬线中文字体
    keywords = ["SimHei", "Microsoft YaHei", "Noto Sans SC", "STHeiti",
                "Hei", "Song", "CJK SC", "WenQuanYi", "Source Han"]
    for font in fontManager.ttflist:
        for kw in keywords:
            if kw.lower() in font.name.lower():
                return FontProperties(fname=font.fname)
    return None


UP = "#e74c3c"     # 涨：红
DOWN = "#27ae60"   # 跌：绿


def _moving_average(values, window):
    out = []
    for i in range(len(values)):
        if i + 1 < window:
            out.append(None)
        else:
            out.append(sum(values[i + 1 - window:i + 1]) / window)
    return out


def draw(code: str, limit: int, out_path: str):
    klines = TencentKline.get_daily_kline(code, limit=limit)
    if not klines:
        raise RuntimeError(f"未获取到 {code} 的 K 线数据，请检查代码或网络。")

    dates = [dt.datetime.strptime(k.date, "%Y-%m-%d") for k in klines]
    opens = [k.open for k in klines]
    closes = [k.close for k in klines]
    highs = [k.high for k in klines]
    lows = [k.low for k in klines]
    vols = [k.volume for k in klines]

    ma5 = _moving_average(closes, 5)
    ma10 = _moving_average(closes, 10)
    ma20 = _moving_average(closes, 20)

    cjk = _cjk_font()
    name = klines[0].__dict__.get("name") if hasattr(klines[0], "name") else code

    fig, (ax_price, ax_vol) = plt.subplots(
        2, 1, figsize=(12, 6.4), sharex=True,
        gridspec_kw={"height_ratios": [4, 1], "hspace": 0.05},
    )

    # ---- 蜡烛图 ----
    for i in range(len(klines)):
        color = UP if closes[i] >= opens[i] else DOWN
        # 影线
        ax_price.plot([i, i], [lows[i], highs[i]], color=color, linewidth=0.8, zorder=1)
        # 实体
        body_h = abs(closes[i] - opens[i])
        bottom = min(opens[i], closes[i])
        ax_price.add_patch(plt.Rectangle(
            (i - 0.4, bottom), 0.8, max(body_h, 1e-6),
            facecolor=color, edgecolor=color, zorder=2,
        ))

    # ---- 均线 ----
    x = list(range(len(klines)))
    ax_price.plot(x, ma5, color="#f39c12", linewidth=1.0, label="MA5")
    ax_price.plot(x, ma10, color="#2980b9", linewidth=1.0, label="MA10")
    ax_price.plot(x, ma20, color="#8e44ad", linewidth=1.0, label="MA20")

    price_label = "价格 (元)" if cjk else "Price"
    vol_label = "成交量" if cjk else "Volume"
    ax_price.set_ylabel(price_label, fontsize=10, fontproperties=cjk)
    ax_price.legend(loc="upper left", fontsize=9, frameon=False)
    ax_price.grid(True, axis="y", linestyle=":", alpha=0.4)
    ax_price.set_xlim(-1, len(klines))
    ax_price.set_ylim(min(lows) * 0.98, max(highs) * 1.02)

    # ---- 成交量 ----
    for i in range(len(klines)):
        color = UP if closes[i] >= opens[i] else DOWN
        ax_vol.bar(i, vols[i], color=color, width=0.8)
    ax_vol.set_ylabel(vol_label, fontsize=10, fontproperties=cjk)
    ax_vol.grid(True, axis="y", linestyle=":", alpha=0.4)
    ax_vol.set_xlim(-1, len(klines))
    ax_vol.set_ylim(0, max(vols) * 1.1)

    # x 轴日期标签（每 ~max(1, n/10) 根显示一次）
    step = max(1, len(dates) // 10)
    tick_idx = list(range(0, len(dates), step))
    ax_vol.set_xticks(tick_idx)
    ax_vol.set_xticklabels([dates[i].strftime("%Y-%m-%d") for i in tick_idx],
                           rotation=30, ha="right", fontsize=8)

    if cjk:
        title = f"{name} ({code}) 日K线 · 前复权"
        ax_price.set_title(title, fontproperties=cjk, fontsize=13, pad=10)
        for ax in (ax_price, ax_vol):
            for lbl in ax.get_yticklabels():
                lbl.set_fontproperties(cjk)
    else:
        title = f"{code} Daily K-line (qfq)"
        ax_price.set_title(title, fontsize=13, pad=10)

    fig.subplots_adjust(left=0.07, right=0.97, top=0.92, bottom=0.12)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    print(f"已生成图表：{out_path}（{len(klines)} 根 K 线）")


if __name__ == "__main__":
    code = sys.argv[1] if len(sys.argv) > 1 else "SH600519"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 120
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, "examples", "assets", "candlestick_demo.png")
    draw(code, limit, out)
