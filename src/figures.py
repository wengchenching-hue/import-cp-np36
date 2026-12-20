"""reports/fig_renewal.png(續約森林圖)、fig_validity.png(效度與跨季穩定性)。"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from build import ROOT

REP = ROOT / "reports"
plt.rcParams.update({"font.family": "Microsoft JhengHei", "axes.unicode_minus": False, "figure.facecolor": "#ffffff",
                     "axes.facecolor": "#ffffff", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#c3c2b7", "text.color": "#0b0b0b", "axes.labelcolor": "#52514e",
                     "xtick.color": "#52514e", "ytick.color": "#0b0b0b"})
BLUE, ORANGE, MUTED = "#257de0", "#f47230", "#898781"
RES = json.loads((REP / "results.json").read_text("utf-8"))
SRC = f"資料:TPBL 官網例行賽逐場數據,截至 {RES['資料']['最後比賽日']}"


def renewal():
    new = RES["續約基準"]["新洋將平均 np36"]
    r = pd.read_csv(REP / "renewal.csv")
    r = r[r.tier != "樣本不足"].sort_values("est")
    fig, ax = plt.subplots(figsize=(8.5, 7.2))
    y = range(len(r))
    ax.hlines(y, r.lo, r.hi, color=BLUE, lw=2, alpha=.45)
    ax.scatter(r.est, y, s=64, color=BLUE, edgecolor="#ffffff", lw=1.5, zorder=3)
    ax.vlines(new, -.8, len(r) - .4, color=MUTED, lw=1.2, ls="--")
    ax.text(new, len(r) - .1, f"換新洋將的平均 {new:.1f}", ha="center", color="#52514e", fontsize=9)
    ax.set_ylim(-.8, len(r) + .5)
    ax.axvline(0, color="#c3c2b7", lw=1)
    ax.set_yticks(list(y), [f"{n}|{t}" for n, t in zip(r["name"], r.team)], fontsize=9)
    ax.set_xlabel("真實水準估計(每 36 分鐘淨得分貢獻,0 = 聯盟平均;線段為 95% 區間)")
    ax.set_title(f"{len(r)} 位洋將中,{(r.lo > new).sum()} 位的區間完全高於「換新洋將」的平均", loc="left", fontsize=12, pad=18)
    fig.text(.01, .005, SRC + ";只列證據量達 200 分鐘以上者", fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, .02, 1, 1))
    fig.savefig(REP / "fig_renewal.png", dpi=160)


def validity():
    t = pd.read_csv(REP / "player_seasons.csv")
    q = t[(t["min"] >= 400) & (t.season != "2026-27") & (t.identity == "Imported")]
    p = pd.read_csv(REP / "yoy_pairs.csv")
    v = pd.read_csv(REP / "validity_players.csv").set_index(["群體", "指標", "對象"]).loc[("洋將", "np36", "pm36")]
    z = pd.read_csv(REP / "yoy.csv").set_index(["群體", "指標"])
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 5))
    a.scatter(q.np36, q.pm36, s=50, color=BLUE, edgecolor="#ffffff")
    a.set(xlabel="NP36", ylabel="正負值(每 36 分鐘)")
    a.set_title(f"效度:洋將 NP36 與正負值\nr = {v.r:.2f}(95% CI {v.lo:.2f}~{v.hi:.2f},n = {v.n:.0f} 球員季)", loc="left", fontsize=11)
    for k, c, n in (("Local", ORANGE, "本土"), ("Imported", BLUE, "洋將")):
        d = p[p.identity_0 == k]
        s = z.loc[(n, "np36")]
        b.scatter(d.np36_0, d.np36_1, s=50, color=c, edgecolor="#ffffff", marker="o" if k == "Imported" else "s",
                  label=f"{n} r = {s.r:.2f}({s.lo:.2f}~{s.hi:.2f},n = {s.n:.0f})")
    lim = (-5.5, 7)
    b.plot(lim, lim, color="#c3c2b7", lw=1, zorder=0)
    b.set(xlim=lim, ylim=lim, xlabel="前一季 NP36", ylabel="下一季 NP36")
    b.legend(frameon=False, fontsize=9, loc="upper left")
    b.set_title("跨季穩定性:同身份內只有中等相關\n(灰線 = 兩季相同;兩季皆達 200 分鐘)", loc="left", fontsize=11)
    fig.text(.01, .005, SRC, fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, .03, 1, 1))
    fig.savefig(REP / "fig_validity.png", dpi=160)


def ranking():
    t = pd.read_csv(REP / "player_seasons.csv")
    out = ["# 球員排行與信賴區間", "", SRC + "。本檔由 `src/figures.py` 產生,請勿手改。", "",
           "- **NP36**:每 36 分鐘淨得分貢獻,0 = 該季聯盟平均。**依「收縮估計」排序**(上場少的人會被拉向同身份平均)。",
           "- **重抽區間**:把球員的各場比賽重抽 2,000 次得到的原始 NP36 95% 區間。",
           "- **估計區間**:收縮估計的 95% 區間。兩人區間大幅重疊時,名次先後沒有意義。",
           "- 只列上場 200 分鐘以上者;完整名單(含樣本不足者)見 `player_seasons.csv`。", ""]
    for s in sorted(t.season.unique(), reverse=True):
        for k, n in (("Imported", "洋將"), ("Local", "本土")):
            d = t[(t.season == s) & (t.identity == k)]
            r = d[d["min"] >= 200].sort_values("np36_shrunk", ascending=False)
            out += [f"## {s} {n}(達門檻 {len(r)} 人,樣本不足 {len(d) - len(r)} 人)", "",
                    "| # | 球員 | 球隊 | 場 | 分鐘 | NP36 | 重抽區間 | 收縮估計 | 估計區間 | TS% | 失誤率 | +/-36 |",
                    "|--:|---|---|--:|--:|--:|:-:|--:|:-:|--:|--:|--:|"]
            out += [f"| {i} | {x['name']} | {x.team} | {x.gp} | {x['min']:.0f} | {x.np36:+.1f} | {x.boot_lo:+.1f} ~ {x.boot_hi:+.1f} | "
                    f"**{x.np36_shrunk:+.1f}** | {x.lo:+.1f} ~ {x.hi:+.1f} | {x.ts:.1%} | {x.tov_pct:.1%} | {x.pm36:+.1f} |"
                    for i, (_, x) in enumerate(r.iterrows(), 1)]
            out.append("")
    (REP / "球員排行.md").write_text("\n".join(out), "utf-8")


def teams():
    """reports/續約建議_各隊整合.md:每隊一張表,結論與理由都由數據規則產生。"""
    r = pd.read_csv(REP / "renewal.csv")
    g = pd.read_csv(ROOT / "data/processed/games.csv")
    g = g[g.season == g.season.max()].drop_duplicates(["game_id", "team"])
    rec = g.groupby("team").margin.agg(gp="size", w=lambda m: (m > 0).sum())
    ts, tov = ((r[c] * r["min"]).sum() / r["min"].sum() for c in ("ts", "tov_pct"))
    new = RES["續約基準"]["新洋將平均 np36"]
    r["team_np"] = r.team.map(r.groupby("team").apply(lambda d: (d.np36 * d["min"]).sum() / d["min"].sum(), include_groups=False))

    def why(x):
        if x.tier == "樣本不足":
            return f"本季只打 {x['min']:.0f} 分鐘,不判斷"
        n = [f"TS% {x.ts:.0%}" + ("(高)" if x.ts > ts + .04 else "(低)" if x.ts < ts - .04 else "")]
        if abs(x.tov_pct - tov) > .03:
            n.append(f"失誤率 {x.tov_pct:.0%}" + ("(偏多)" if x.tov_pct > tov else "(少)"))
        if x.prev_min >= 200 and abs(x.np36 - x.prev_np36) >= 1.5:
            n.append(f"本季{'進步' if x.np36 > x.prev_np36 else '下滑'}({x.prev_np36:+.1f} → {x.np36:+.1f})")
        return ";".join(n)

    names = lambda d, t: "、".join(d[d.tier == t]["name"]) or "—"
    tiers = ["優先續約", "有條件續約", "不優先", "樣本不足"]
    order = r.drop_duplicates("team").sort_values("team_np", ascending=False).team
    out = ["# 七隊洋將續約建議(整合版)", "", SRC + "。本檔由 `src/figures.py` 產生,請勿手改。", "",
           f"**怎麼看**:NP36 是每 36 分鐘比聯盟平均多貢獻幾分。「勝過換人」是下一季優於新洋將平均({new:+.1f})的機率:"
           "75% 以上優先,50~75% 有條件,其餘不優先。前季數據以一半權重計入(人為設定);兩者合計不到 200 分鐘者不判斷。"
           "※ 表示換個前季權重,等級就會改變。", "",
           "## 總覽(依全隊洋將本季 NP36 排序)", "",
           "| 球隊 | 戰績 | 洋將 NP36 | " + " | ".join(tiers) + " |", "|---|:-:|--:|" + "---|" * 4]
    for t in order:
        d = r[r.team == t]
        out.append(f"| {t} | {rec.w[t]}勝{rec.gp[t] - rec.w[t]}敗 | {d.team_np.iloc[0]:+.1f} | " + " | ".join(names(d, k) for k in tiers) + " |")
    for t in order:
        d = r[r.team == t]
        out += ["", f"## {t}", "", "| 球員 | 建議 | NP36 估計(95% 區間) | 勝過換人 | 依據 |", "|---|---|:-:|--:|---|"]
        for _, x in d.iterrows():
            few = x.tier == "樣本不足"
            out.append(f"| {x['name']}({x.name_en}){'※' if x.sensitive and not few else ''}{'' if x.registered else '(已不在名單)'} | {x.tier} | "
                       + ("— | — | " if few else f"{x.est:+.1f}({x.lo:+.1f} ~ {x.hi:+.1f}) | {x.p_beat_new:.0%} | ") + why(x) + " |")
    out += ["", "## 這份建議不知道的事", "",
            "- **防守**:只有抄截、阻攻、籃板,防守型洋將會被低估。",
            "- **薪資、傷勢、陣容搭配、對手強弱**都沒有納入。",
            "- **預測力有限**:洋將的跨季表現目前無法證明可以預測,「不優先」也不等於「不好」。", ""]
    (REP / "續約建議_各隊整合.md").write_text("\n".join(out), "utf-8")


renewal()
validity()
ranking()
teams()
