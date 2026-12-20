"""隨機抽 10 位球員(seed=14,洋將/本土各 5),比對官網個人頁「歷年數據」表與本專案逐場加總。

讀最新一份 data/raw/page_check_<日期>.txt;產生方式見 .claude/skills/import-cp/SKILL.md。"""
import pandas as pd
from build import ROOT

g = pd.read_csv(ROOT / "data/processed/games.csv")
C = {2: "gp", 4: "pts", 5: "fgm", 6: "fga", 11: "tpm", 14: "ftm", 15: "fta", 17: "orb", 18: "drb",
     20: "ast", 21: "stl", 22: "blk", 23: "tov", 24: "pf", 25: "eff", 26: "pm"}
rows = []
for line in max((ROOT / "data/raw").glob("page_check_*.txt")).read_text("utf-8").splitlines():
    pid, body = line.split("|")
    for r in body.split(";"):
        v = r.split(",")
        season = v[0][:4] + "-" + v[0][7:9]
        mm, ss = v[3].split(":")
        page = {n: int(v[i]) for i, n in C.items()} | {"min": int(mm) + int(ss) / 60}
        d = g[(g.player_id == int(pid)) & (g.season == season)].sort_values("date")

        def diff(d):
            mine = d[[c for c in page if c != "gp"]].sum().to_dict() | {"gp": len(d)}
            return {k: round(mine[k] - page[k], 2) for k in page if abs(mine[k] - page[k]) > 0.02}

        full, ex = diff(d), diff(d.iloc[:-1])
        note = "完全相符" if not full else f"相符(個人頁尚未計入 {d.date.iloc[-1]} 該場)" if not ex else f"不符 {full}"
        rows.append({"player_id": pid, "球員": d.name.iloc[0], "身份": d.identity.iloc[0], "賽季": season,
                     "比對欄位數": len(page), "結果": note})
out = pd.DataFrame(rows)
out.to_csv(ROOT / "reports/verify_10players.csv", index=False, encoding="utf-8-sig")
print(out.to_string())
