"""Draw the figures from the saved results and write index.html from tools/template.html."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
S = Path.home() / "trading-tests/strategies"
W, H = 260, 150


def svg(label, body):
    return f'<svg class="fig" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">{body}</svg>'


def text(x, y, s, anchor="start", cls=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" class="{cls}">{s}</text>'


def rect(x, y, w, h, cls):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="2" class="{cls}"/>'


def line(x1, y1, x2, y2, cls="axis"):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{cls}"/>'


def path(xs, ys, cls):
    return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in zip(xs, ys))}" class="{cls}"/>'


def deribit():
    r = json.loads((S / "deribit_mm/results/summary.json").read_text())
    edge, fees, total, kept = r["test_edge"], r["test_fees"], r["test_pnl"], r["test_kept_pnl"]
    after = total - edge + fees
    y = lambda v: 68 - v / 1000 * 2.1
    steps = [("Edge", 0, edge, "a"), ("After fill", edge, edge + after, "b"), ("Fees", edge + after, total, "b"),
             ("Result", 0, total, "b"), ("Kept", 0, kept, "b")]
    out = text(4, 12, "Dollars over five test days") + line(4, y(0), W - 4, y(0))
    for i, (name, v0, v1, cls) in enumerate(steps):
        x, top, d = 10 + 50 * i, y(max(v0, v1)), v1 - v0
        out += rect(x, top, 38, abs(y(v0) - y(v1)), cls) + text(x + 19, H - 3, name, "middle")
        out += text(x + 19, top - 4 if d > 0 or i in (1, 2) else y(v1) + 12, f"{d / 1000:+.1f}k".replace("-", "−"), "middle", "num")
    return svg("Dollars over five test days: edge, price move after the fill, fees, result, and result for the fills the model kept", out)


def bars(rows, scale, label, title):
    out = text(4, 14, title)
    for i, (name, v, s, cls) in enumerate(rows):
        y = 24 + i * (H - 24) / len(rows)
        out += text(4, y + 11, name) + rect(4, y + 15, max(v * scale, 2), 11, cls) + text(max(v * scale, 2) + 10, y + 25, s, "start", "num")
    return svg(label, out)


def shadow():
    m = pd.read_csv(S / "shadow_execution/results/costs.csv").mean(numeric_only=True)
    rows = [(n, m[k + "_total"], f'{m[k + "_total"]:.2f} bp', c)
            for n, k, c in [("Copy other orders", "shadow", "a"), ("Rest at random times", "random", "a"), ("Aggressive", "aggressive", "b")]]
    return bars(rows, 42, "Total cost of three ways to execute an order", "Total cost per trade")


def unlocks():
    x = lambda v: 172 + v * 150
    out = line(x(0), 22, x(0), H - 18) + text(x(0), H - 4, "0%", "middle") + text(x(-1), H - 4, "−100%") + text(x(.5), H - 4, "+50%", "middle")
    for i, (name, f, cls) in enumerate([("Schedule edited later", "edited_schedule", "a"), ("Schedule known at the time", "point_in_time", "b")]):
        d = pd.read_csv(S / f"token_unlocks/results/{f}.csv")
        net, y = (d.gross - d.cost).to_numpy(), 38 + i * 58
        jitter = np.random.default_rng(0).uniform(-9, 9, len(net))
        out += text(4, y - 24 + 12, name) + text(W - 4, y - 12, f"mean {net.mean():+.1%}", "end", "num")
        out += "".join(f'<circle cx="{x(v):.1f}" cy="{y + 9 + j:.1f}" r="2.2" class="{cls} dot"/>' for v, j in zip(net, jitter))
        out += line(x(net.mean()), y - 3, x(net.mean()), y + 21, "mean")
    return svg("Return of every trade under two versions of the unlock schedule", out)


def limit_up():
    n = 9
    out = "".join(rect(8 + c * 12.4, 14 + r * 12.4, 10, 10, "b" if r * 10 + c < n else "off") for r in range(10) for c in range(10))
    return svg("9 of every 100 trades were on the lending list", out + text(146, 58, "9%", "start", "big") + text(146, 78, "of trades on the") + text(146, 93, "lending list"))


def curves(series, ticks, label, title, log=False):
    f = np.log10 if log else (lambda v: v)
    lo, hi = (f(v) for v in (min(min(s[1]) for s in series), max(max(s[1]) for s in series)))
    y = lambda v: 28 + (hi - f(v)) / (hi - lo) * (H - 52)
    out = text(4, 14, title)
    for v, s in ticks:
        out += line(34, y(v), W - 4, y(v)) + text(30, y(v) + 4, s, "end")
    for dates, vals, cls, name, dy in series:
        xs = np.linspace(34, W - 4, len(vals))
        k = max(1, len(vals) // 220)
        out += path(xs[::k], [y(v) for v in vals[::k]], "l" + cls) + text(W - 6, y(vals[-1]) + dy, name, "end", "num")
    first, last = series[0][0][0][:4], series[0][0][-1][:4]
    return svg(label, out + text(34, H - 4, first) + text(W - 4, H - 4, last, "end"))


def straddles():
    d = pd.read_csv(S / "option_straddles/results/returns.csv")
    dates = list(d.date)
    return curves([(dates, d.gross.cumsum().to_numpy(), "a", "Middle price", -8), (dates, (d.gross - d.cost).cumsum().to_numpy(), "b", "Real quotes", -40)],
                  [(0, "0"), (-5, "−5"), (-10, "−10")], "Running total of monthly returns at the middle price and at real quotes", "Sum of monthly returns")


def overnight():
    n, d = (pd.read_csv(S / f"overnight_nasdaq/results/{f}.csv") for f in ("returns", "daytime"))
    dates = list(n.date)
    return curves([(dates, (1 + n.gross - n.cost).cumprod().to_numpy(), "a", "Overnight, 2 bp cost", -14), (dates, (1 + d.gross).cumprod().to_numpy(), "b", "Daytime, no cost", 25)],
                  [(1, "$1"), (5, "$5"), (.2, "$0.2")], "Growth of one dollar held only overnight and only during the day", "Growth of $1", log=True)


def wire():
    rows = [("Vectors", .955, "95.5%", "a"), ("Text of the same budget", .373, "37.3%", "off"), ("Vectors after the countermeasure", 0, "0.0%", "b")]
    return bars(rows, 200, "Share of the answers the receiving model recovered", "Information recovered (recall)")


page = (HERE / "template.html").read_text()
for f in (deribit, shadow, unlocks, limit_up, straddles, overnight, wire):
    assert page.count("{{%s}}" % f.__name__) == 1
    page = page.replace("{{%s}}" % f.__name__, f())
(HERE.parent / "index.html").write_text(page)
