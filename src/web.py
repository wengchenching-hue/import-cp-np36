"""把分析結果匯出成 web/data.js(本機完整版)與 site/(公開版,只含自行計算的評分)。雙擊 index.html 即可開。"""
import json
import shutil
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


def save(d, folder):
    (ROOT / folder).mkdir(exist_ok=True)
    (ROOT / folder / "data.js").write_text("const DATA = " + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";", "utf-8")


save(data, "web")
# 公開版用白名單:新增欄位時預設不會外流(TPBL 條款第 9 條)
who = ["player_id", "name", "name_en", "team"]
pick = lambda rs, keys: [{k: r[k] for k in keys} for r in rs]
save({"asof": data["asof"], "newAvg": data["newAvg"],
      "players": pick(players, who + ["season", "identity", "min", "np36", "np36_shrunk", "sd", "lo", "hi"]),
      "renewal": pick(data["renewal"], who + ["registered", "tier", "sensitive", "p_beat_new", "est", "lo", "hi",
                                             "np36", "prev_np36", "min"])}, "site")
shutil.copy(ROOT / "web" / "index.html", ROOT / "site" / "index.html")
print(f"web/data.js:{len(players)} 筆球員季,截至 {data['asof']}")
