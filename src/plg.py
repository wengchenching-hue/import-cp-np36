"""P. LEAGUE+ 球季累計的品質檢查與跨聯盟姓名比對(只讀 data/raw/plg/,不連網、不併入 NP36)。"""
import re

import pandas as pd

from build import OUT, RAW

read = lambda f: pd.read_csv(f, sep="|", keep_default_na=False)
key = lambda s: " ".join(sorted(re.sub(r"[^a-z ]", "", re.sub(r"[-,]", " ", str(s).lower())).split()))  # 忽略順序與連字號

d = pd.concat([read(f).assign(season=f.stem[7:]) for f in sorted((RAW / "plg").glob("season_*.txt"))])
d["min"] = d["min"].str.split(":").map(lambda t: int(t[0]) + int(t[1]) / 60)
assert not d.duplicated(["season", "plg_id"]).any()
assert (d.pts == 2 * d.p2m + 3 * d.tpm + d.ftm).all(), "得分算式不成立"
assert ((d.p2m <= d.p2a) & (d.tpm <= d.tpa) & (d.ftm <= d.fta)).all()

st = pd.concat([read(f).assign(season=f.stem[10:]) for f in sorted((RAW / "plg").glob("standings_*.txt"))])
t = d.groupby(["season", "team"])[["pts", "min"]].sum().reset_index()
t["short"] = [next(s for s in st[st.season == y].team if s in n or (s == "方舟" and "洋基工程" in n))
              for y, n in zip(t.season, t.team)]
t = t.merge(st, left_on=["season", "short"], right_on=["season", "team"])
t["pts_gap"] = (t.pts - t.ppg * t.gp).round(1)
t["min_per_game"] = (t["min"] / t.gp).round(1)
print(t[["season", "short", "gp", "pts", "pts_gap", "min_per_game"]].to_string(index=False))

p = read(RAW / "plg" / "players.txt")
tp = pd.read_csv(OUT / "players.csv")
p["k"], tp["k"] = p.name_en.map(key), tp.name_en.fillna("").map(key)
en = p[p.k != ""].merge(tp[tp.k != ""], on="k", suffixes=("", "_tpbl")).assign(match="英文名相同")
rest = p[~p.plg_id.isin(en.plg_id)].merge(tp[~tp.player_id.isin(en.player_id)], how="cross", suffixes=("", "_tpbl"))
same = rest.name == rest.name_tpbl
shared = [len(set(a.split()) & set(b.split())) for a, b in zip(rest.k, rest.k_tpbl)]  # 共同的英文字數
# 本土拼音太常巧合,只有洋將才用「英文名部分相同」找改譯名的人
rest["match"] = ["待確認:中文名相同、英文" + ("有" if n else "無") + "共同字" if s else "待確認:英文名部分相同"
                 for s, n in zip(same, shared)]
m = pd.concat([en, rest[same | ((rest.identity == "Imported") & (pd.Series(shared) >= 2))]])
m = m[["plg_id", "player_id", "name", "name_tpbl", "name_en", "name_en_tpbl", "identity", "match"]]
m.to_csv(OUT / "plg_match.csv", index=False, encoding="utf-8-sig")
print(f"\n球員季 {len(d)} 筆、球員 {d.plg_id.nunique()} 人(名單 {len(p)} 人,缺 {len(set(d.plg_id) - set(p.plg_id))} 人)")
print(m.groupby(["match", "identity"]).size().to_string())
print(m[m.duplicated("plg_id", keep=False) | m.duplicated("player_id", keep=False)].to_string())
