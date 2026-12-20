"""把分析結果匯出成 web/data.js,給 web/index.html 查詢用(雙擊即可開,不需伺服器)。"""
import json
import pandas as pd
from build import ROOT
from metric import add_np

REP = ROOT / "reports"


def rows(df):
    return json.loads(df.to_json(orient="records", force_ascii=False, double_precision=3))


res = json.loads((REP / "results.json").read_text("utf-8"))
g = add_np(pd.read_csv(ROOT / "data/processed/games.csv"))
opp = g.drop_duplicates(["game_id", "team"])[["game_id", "team"]]
opp = opp.merge(opp, on="game_id", suffixes=("", "_opp")).query("team != team_opp")
g = g.merge(opp, on=["game_id", "team"], validate="many_to_one").sort_values("date")
g["reb"] = g.orb + g.drb
logs = {str(pid): rows(d[["season", "date", "team", "team_opp", "margin", "min", "pts", "reb", "ast", "tov", "np", "pm"]])
        for pid, d in g.groupby("player_id")}
players = rows(pd.read_csv(REP / "player_seasons.csv"))
assert len(players) == g.groupby(["player_id", "season"]).ngroups, "player_seasons.csv 與 games.csv 不一致,請先跑 analyze.py"
data = {"asof": res["資料"]["最後比賽日"], "newAvg": res["續約基準"]["新洋將平均 np36"], "players": players,
        "renewal": rows(pd.read_csv(REP / "renewal.csv")), "logs": logs}
(ROOT / "web" / "data.js").write_text("const DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";", "utf-8")
print(f"web/data.js:{len(players)} 筆球員季,截至 {data['asof']}")
