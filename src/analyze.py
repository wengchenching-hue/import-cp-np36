"""主分析:排行與信賴區間、效度、信度、跨季預測。輸出到 reports/。"""
import json
import numpy as np
import pandas as pd
from scipy import stats
from build import ROOT, build, load, SEASONS
from metric import BOX, add_np, boot_ci, fit_prior, league_constants, shrink

REP = ROOT / "reports"
MIN_RANK = 200   # 正式排行門檻(分鐘);未達者列「樣本不足」
MIN_YOY = 200    # 跨季比較兩季都要達到
ID = {"Imported": "洋將", "Local": "本土"}
RES = {}


def corr(x, y, w=None):
    """Pearson r 與 95% CI(重抽列);n 小時 CI 會很寬,這正是要呈現的。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    i = np.random.default_rng(0).integers(0, len(x), (4000, len(x)))
    with np.errstate(all="ignore"):
        b = [np.corrcoef(x[k], y[k])[0, 1] for k in i]
    lo, hi = np.nanpercentile(b, [2.5, 97.5])
    return {"r": round(np.corrcoef(x, y)[0, 1], 3), "lo": round(lo, 3), "hi": round(hi, 3),
            "spearman": round(stats.spearmanr(x, y)[0], 3), "n": len(x)}


def season_table(g):
    """球員×季:指標、對照指標、收縮值、重抽區間。"""
    rows = []
    for (season, ident), d in g.groupby(["season", "identity"]):
        s2, t2, mu = fit_prior(d)
        RES.setdefault("prior", {})[f"{season} {ident}"] = {
            "單場雜訊換算:需幾分鐘才有一半可信度": round(s2 / t2), "球員間真實標準差": round(t2 ** .5, 2), "平均": round(mu, 2)}
        for pid, p in d.groupby("player_id"):
            s = p[BOX + ["np", "min", "pm", "eff", "margin"]].sum()
            x = 36 * s.np / s["min"]
            est, sd = shrink(x, s["min"], s2, t2, mu)
            lo, hi = boot_ci(p) if len(p) >= 5 else (np.nan, np.nan)
            off = p.game_min.sum() - s["min"]
            per36 = lambda v: 36 * v / s["min"]
            gmsc = (s.pts + .4 * s.fgm - .7 * s.fga - .4 * (s.fta - s.ftm) + .7 * s.orb + .3 * s.drb + s.stl
                    + .7 * s.ast + .7 * s.blk - .4 * s.pf - s.tov)
            tsa = s.fga + .44 * s.fta
            rows.append({
                "season": season, "player_id": pid, "name": p.name.iloc[0], "name_en": p.name_en.iloc[0],
                "identity": ident, "team": p.sort_values("date").team.iloc[-1], "gp": len(p), "min": s["min"],
                "np36": x, "boot_lo": lo, "boot_hi": hi, "np36_shrunk": est, "sd": sd,
                "lo": est - 1.96 * sd, "hi": est + 1.96 * sd, "np_total": s.np,
                "ts": s.pts / (2 * tsa) if tsa else np.nan, "tov_pct": s.tov / (tsa + s.tov) if tsa + s.tov else np.nan,
                "pts36": per36(s.pts), "eff36": per36(s.eff), "gmsc36": per36(gmsc), "pm36": per36(s.pm),
                "onoff36": per36(s.pm) - (36 * (s.margin - s.pm) / off if off else np.nan)})
    return pd.DataFrame(rows)


METRICS = ["np36", "gmsc36", "eff36", "pts36", "ts"]


def validity(g, t):
    # 1. 球隊層級:全隊 NP 加總 vs 勝率、淨勝分
    tm = g.groupby(["season", "team_id"]).agg(np=("np", "sum"), m=("min", "sum")).reset_index()
    gm = g.drop_duplicates(["game_id", "team_id"]).assign(w=lambda d: d.margin > 0)
    tm = tm.merge(gm.groupby(["season", "team_id"]).agg(win=("w", "mean"), margin=("margin", "mean"), gp=("w", "size")).reset_index())
    tm["np48"] = 240 * tm.np / tm.m
    full = tm[tm.season != "2026-27"]
    RES["球隊季:NP vs 勝率(兩完整季)"] = corr(full.np48, full.win)
    RES["球隊季:NP vs 場均淨勝分(兩完整季)"] = corr(full.np48, full.margin)
    for who in ID:  # 只看洋將(或本土)的產出,和球隊勝率的關係
        s = g[g.identity == who].groupby(["season", "team_id"]).agg(np_g=("np", "sum"), m_g=("min", "sum")).reset_index().merge(full)
        RES[f"球隊季:{ID[who]} NP36 vs 勝率"] = corr(s.np_g / s.m_g, s.win)
    # 2. 單場層級:本隊 NP - 對手 NP vs 分差
    e = g.groupby(["game_id", "team_id"]).agg(np=("np_raw", "sum"), margin=("margin", "first")).reset_index()
    e["d"] = e.np * 2 - e.groupby("game_id").np.transform("sum")
    e = e.drop_duplicates("game_id")
    RES["單場:兩隊 NP 差 vs 分差"] = corr(e.d, e.margin)
    RES["單場:NP 較高的一隊獲勝比例"] = round(((e.d > 0) == (e.margin > 0)).mean(), 3)
    # 3. 球員層級 vs 正負值
    q = t[(t["min"] >= 400) & (t.season != "2026-27")]
    out = []
    for who, d in [("全部", q)] + [(ID[k], q[q.identity == k]) for k in ID]:
        for m in METRICS:
            for y in ("pm36", "onoff36"):
                out.append({"群體": who, "指標": m, "對象": y, **corr(d[m], d[y])})
    d = q[q.identity == "Imported"]  # np36 是否真的比只看得分/EFF 更貼近正負值:同一批重抽算相關差
    i = np.random.default_rng(0).integers(0, len(d), (4000, len(d)))
    for m in ("pts36", "eff36", "gmsc36"):
        diff = [np.corrcoef(a, y)[0, 1] - np.corrcoef(b, y)[0, 1]
                for a, b, y in ((d.np36.values[k], d[m].values[k], d.pm36.values[k]) for k in i)]
        RES[f"洋將 vs pm36:r(np36)-r({m}) 的 95% CI"] = [round(v, 2) for v in np.percentile(diff, [2.5, 97.5])]
    pd.DataFrame(out).to_csv(REP / "validity_players.csv", index=False, encoding="utf-8-sig")
    tm.to_csv(REP / "teams.csv", index=False, encoding="utf-8-sig")
    return tm


def split_half(g):
    """同季奇數場 vs 偶數場的相關(信度),Spearman-Brown 校正前。"""
    out = []
    for who in ID:
        d = g[(g.identity == who) & (g.season != "2026-27")].sort_values("date").copy()
        d["half"] = d.groupby(["season", "player_id"]).cumcount() % 2
        h = d.groupby(["season", "player_id", "half"])[["np", "pm", "min", "eff", "pts"]].sum().unstack()
        h = h[(h["min"].min(axis=1) >= 150)]
        for c in ("np", "eff", "pts", "pm"):
            out.append({"群體": ID[who], "指標": c + "36", **corr(h[c][0] / h["min"][0], h[c][1] / h["min"][1])})
    pd.DataFrame(out).to_csv(REP / "reliability.csv", index=False, encoding="utf-8-sig")


def predict(t):
    """前一季 -> 下一季。誤差以下一季 np36 為準,比較三種預測。"""
    S = [s for _, s in SEASONS.values()]
    pairs = pd.concat([t[t.season == a].merge(t[t.season == b], on="player_id", suffixes=("_0", "_1"))
                       for a, b in zip(S, S[1:])])
    cov = []
    for a, b in zip(S, S[1:]):
        for who in ID:
            n0 = t[(t.season == a) & (t.identity == who) & (t["min"] >= MIN_YOY)]
            cov.append({"前季": a, "群體": ID[who], "達門檻人數": len(n0),
                        "下季仍出賽": int(n0.player_id.isin(t[t.season == b].player_id).sum())})
    pd.DataFrame(cov).to_csv(REP / "retention.csv", index=False, encoding="utf-8-sig")
    p = pairs[(pairs.min_0 >= MIN_YOY) & (pairs.min_1 >= MIN_YOY)]
    p[["name_0", "identity_0", "season_0", "team_0", "team_1", "min_0", "min_1", "np36_0", "np36_shrunk_0", "np36_1"]].to_csv(
        REP / "yoy_pairs.csv", index=False, encoding="utf-8-sig")
    out = []
    groups = [("全部", p), ("洋將", p[p.identity_0 == "Imported"]), ("本土", p[p.identity_0 == "Local"]),
              ("洋將 2024-25→2025-26", p[(p.identity_0 == "Imported") & (p.season_0 == S[0])])]
    for who, d in groups:
        for m in METRICS + ["pm36"]:
            out.append({"群體": who, "指標": m, **corr(d[m + "_0"], d[m + "_1"])})
        mean = d.identity_0.map(lambda k: RES["prior"][f"{S[0]} {k}"]["平均"])
        RES[f"下季 np36 預測誤差 MAE:{who}"] = {
            "n": len(d), "用前季原始值": round((d.np36_0 - d.np36_1).abs().mean(), 2),
            "用前季收縮值": round((d.np36_shrunk_0 - d.np36_1).abs().mean(), 2),
            "只猜同身份平均": round((mean - d.np36_1).abs().mean(), 2)}
        RES[f"前季 np36 → 下季正負值:{who}"] = corr(d.np36_0, d.pm36_1)
    pd.DataFrame(out).to_csv(REP / "yoy.csv", index=False, encoding="utf-8-sig")
    return p


def renewal(g, t, pairs):
    """本季洋將的續約評估:真實水準估計 vs「換一位新洋將」的平均水準。"""
    cur, prev = "2026-27", "2025-26"
    imp = t[t.identity == "Imported"]
    s2, t2, mu = fit_prior(g[g.identity == "Imported"].assign(player_id=lambda d: d.season + d.player_id.astype(str)))
    seen = imp.groupby("player_id").season.min()
    new = imp[(imp.season != "2024-25") & (imp.player_id.map(seen) == imp.season)]
    repl = np.average(new.np36, weights=new["min"])
    d = pairs[pairs.identity_0 == "Imported"]
    drift = max(((d.np36_1 - d.np36_0) ** 2 - s2 / d.min_0 - s2 / d.min_1).mean(), 0)  # 跨季真實變動的變異數
    RES["續約基準"] = {"新洋將平均 np36": round(repl, 2), "新洋將人次": len(new), "洋將真實差異 SD": round(t2 ** .5, 2),
                   "單場雜訊:幾分鐘才有一半可信度": round(s2 / t2), "跨季變動 SD": round(drift ** .5, 2),
                   "洋將上場時間占比": round(g[g.identity == "Imported"]["min"].sum() / g["min"].sum(), 3)}
    reg = {p["id"] for p in load("roster_3.json") if p["registered"]}
    out = []
    for _, r in imp[imp.season == cur].iterrows():
        old = imp[(imp.season == prev) & (imp.player_id == r.player_id)]
        m0, x0 = (old["min"].iloc[0], old.np36.iloc[0]) if len(old) else (0, 0)
        res = {}
        for w in (0.5, 0, 1):  # shortcut: 前季權重 0.5 是設定值而非估計值,0 與 1 為敏感度;有更多季資料時應改用估計
            m = r["min"] + w * m0
            est, sd = shrink((r.np36 * r["min"] + w * x0 * m0) / m, m, s2, t2, mu)
            res[w] = est, sd, stats.norm.sf(repl, est, np.hypot(sd, drift ** .5))
        est, sd, p = res[0.5]
        ev = r["min"] + 0.5 * m0
        tier_of = lambda q: "優先續約" if q >= .75 else "有條件續約" if q >= .5 else "不優先"
        tier = "樣本不足" if ev < MIN_RANK else tier_of(p)
        out.append({"player_id": r.player_id, "team": r.team, "name": r["name"], "name_en": r.name_en, "registered": r.player_id in reg, "gp": r.gp,
                    "min": r["min"], "np36": r.np36, "boot_lo": r.boot_lo, "boot_hi": r.boot_hi, "prev_np36": x0 if m0 else np.nan,
                    "prev_min": m0, "est": est, "lo": est - 1.96 * sd, "hi": est + 1.96 * sd, "p_beat_new": p,
                    "p_w0": res[0][2], "p_w1": res[1][2], "ts": r.ts, "tov_pct": r.tov_pct, "pm36": r.pm36, "tier": tier,
                    "sensitive": len({tier_of(v[2]) for v in res.values()}) > 1})
    out = pd.DataFrame(out).sort_values("p_beat_new", ascending=False)
    out.round(3).to_csv(REP / "renewal.csv", index=False, encoding="utf-8-sig")
    return out


def main():
    REP.mkdir(exist_ok=True)
    g, players = build()
    g["game_min"] = g.groupby(["game_id", "team_id"])["min"].transform("sum") / 5
    RES["資料"] = {"球員場次": len(g), "球員": len(players), "場次": int(g.game_id.nunique()), "最後比賽日": g.date.max()}
    RES["聯盟常數"] = {s: {k: round(v, 3) for k, v in league_constants(d).items()} for s, d in g.groupby("season")}
    g = add_np(g)
    t = season_table(g)
    t.round(3).to_csv(REP / "player_seasons.csv", index=False, encoding="utf-8-sig")
    validity(g, t); split_half(g)
    renewal(g, t, predict(t))
    (REP / "results.json").write_text(json.dumps(RES, ensure_ascii=False, indent=1, default=float), "utf-8")
    return g, t


if __name__ == "__main__":
    g, t = main()
    print(json.dumps(RES, ensure_ascii=False, indent=1, default=float))
    for f in ("validity_players", "reliability", "yoy", "retention", "renewal"):
        print(f, "\n", pd.read_csv(REP / f"{f}.csv").round(2).to_string())
