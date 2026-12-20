"""NP36:每 36 分鐘淨得分貢獻(相對聯盟平均)。公式與理由見 docs/指標設計文件.md。"""
import numpy as np
import pandas as pd

BOX = ["pts", "fgm", "fga", "tpm", "ftm", "fta", "orb", "drb", "ast", "stl", "blk", "tov", "pf"]


def league_constants(g):
    """由整季全聯盟數據算權重,不用勝負調參。"""
    s = g[BOX].sum()
    vop = s.pts / (s.fga - s.orb + s.tov + 0.44 * s.fta)
    return {"VOP": vop, "DRBp": s.drb / (s.drb + s.orb), "AR": s.ast / s.fgm,
            "PFcost": s.ftm / s.pf - 0.44 * s.fta / s.pf * vop}


def net_points(d, c):
    """把每項數據換算成「分」。d 可以是單場、整季或單一球員的 Series。"""
    v, r = c["VOP"], c["DRBp"]
    return (d.pts - v * (d.fgm + r * (d.fga - d.fgm) + 0.44 * d.fta)       # 得分 - 用掉的球權
            + 2 / 3 * d.ast - 2 / 3 * c["AR"] * d.fgm                      # 助攻與進球者分帳(全聯盟合計為 0)
            + v * (r * d.orb + (1 - r) * d.drb + d.stl + r * d.blk - d.tov)
            - c["PFcost"] * d.pf)


def add_np(games):
    """逐場加上 np(淨得分貢獻,已扣該季聯盟平均,所以 0 = 聯盟平均)。"""
    out = []
    for _, g in games.groupby("season"):
        raw = net_points(g, league_constants(g))
        out.append(g.assign(np_raw=raw, np=raw - raw.sum() / g["min"].sum() * g["min"]))
    return pd.concat(out)


def shrink(x, minutes, sigma2, tau2, mu):
    """經驗貝氏收縮:上場越少,越往同身份球員的平均靠。回傳 (估計值, 標準差)。"""
    v = sigma2 / minutes
    w = tau2 / (tau2 + v)
    return w * x + (1 - w) * mu, np.sqrt(w * v)


def fit_prior(g, col="np"):
    """由逐場資料估單場雜訊 sigma2(每分鐘尺度 x36)、球員間真實差異 tau2、群體平均 mu。"""
    t = g.groupby("player_id").agg(y=(col, "sum"), m=("min", "sum"), n=("min", "size"))
    t["x"] = 36 * t.y / t.m
    d = g.merge(t[["x"]], left_on="player_id", right_index=True)
    resid = (36 * d[col] - d.x * d["min"]) ** 2 / d["min"]
    sigma2 = resid.sum() / (t.n - 1).sum()
    mu = np.average(t.x, weights=t.m)
    # 動差法:加權離差平方和的期望值 = sigma2*(k-1) + tau2*(M - sum(m^2)/M)
    q = (t.m * (t.x - mu) ** 2).sum()
    tau2 = max((q - sigma2 * (len(t) - 1)) / (t.m.sum() - (t.m ** 2).sum() / t.m.sum()), 1e-6)
    return sigma2, tau2, mu


def boot_ci(g, col="np", n=2000, seed=0):
    """以「場」為單位重抽的 95% 信賴區間(每 36 分鐘尺度)。"""
    i = np.random.default_rng(seed).integers(0, len(g), (n, len(g)))
    return np.percentile(36 * g[col].values[i].sum(1) / g["min"].values[i].sum(1), [2.5, 97.5])


if __name__ == "__main__":  # 自我檢查:手算可驗證的小例子 + 模擬資料
    c = {"VOP": 1.0, "DRBp": 0.7, "AR": 0.6, "PFcost": 0.3}
    one = pd.Series(dict(pts=20, fgm=8, fga=15, tpm=2, ftm=2, fta=4, orb=2, drb=6, ast=3, stl=1, blk=1, tov=2, pf=3))
    # 20-(8+4.9+1.76) +2-3.2 +(1.4+1.8+1+0.7-2) -0.9 = 6.14
    assert abs(net_points(one, c) - 6.14) < 1e-9
    assert net_points(one + pd.Series({"tov": 1}).reindex(one.index, fill_value=0), c) < net_points(one, c)
    rng = np.random.default_rng(1)
    true = rng.normal(0, 3, 300)
    sim = pd.DataFrame([(p, 20.0, t / 36 * 20 + rng.normal(0, 5)) for p, t in enumerate(true) for _ in range(20)],
                       columns=["player_id", "min", "np"])
    s2, t2, mu = fit_prior(sim)
    assert abs(t2 ** .5 - 3) < 0.5, t2
    x = 36 * sim.groupby("player_id").np.sum() / 400
    assert ((shrink(x, 400, s2, t2, mu)[0] - true) ** 2).mean() < ((x - true) ** 2).mean()
    print("metric self-check OK")
