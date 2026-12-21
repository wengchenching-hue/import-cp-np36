"""raw JSON -> data/processed/games.csv(球員×場次)、players.csv(實體對應表)。"""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
SEASONS = {1: (2, "2024-25"), 2: (9, "2025-26"), 3: (656, "2026-27")}
COLS = {"score": "pts", "field_goals_made": "fgm", "field_goals_attempted": "fga", "three_pointers_made": "tpm",
        "free_throws_made": "ftm", "free_throws_attempted": "fta", "offensive_rebounds": "orb",
        "defensive_rebounds": "drb", "assists": "ast", "steals": "stl", "blocks": "blk", "turnovers": "tov",
        "fouls": "pf", "plus_minus": "pm", "efficiency": "eff"}

# 官網給同一人兩個 ID(姓名、生日、英文名都相同),人工確認後合併;其餘同生日者姓名身高皆不同,不合併
ALIAS = {17244: 8}  # 王律翔

# 官網登錄位置;跨兩個位置的寫成 "PG/SG"
POS = {"PointGuard": "PG", "ShootingGuard": "SG", "SmallForward": "SF", "PowerForward": "PF", "Center": "C"}


def load(name):
    return json.loads((RAW / name).read_text("utf-8"))


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for sid, (div, season) in SEASONS.items():
        for g in load(f"games_{sid}.json"):
            if g["division_id"] != div or g["status"] != "COMPLETED":
                continue
            box = load(f"box_{g['id']}.json")
            for side, other in (("home_team", "away_team"), ("away_team", "home_team")):
                margin = g[side]["won_score"] - g[other]["won_score"]
                for p in box[side]["players"]["total"].values():
                    if not p.get("time_on_court"):  # 未上場
                        continue
                    rows.append({"season": season, "game_id": g["id"], "date": g["game_date"],
                                 "team_id": g[side]["id"], "team": g[side]["name"], "margin": margin,
                                 "player_id": ALIAS.get(p["id"], p["id"]), "name_box": p["name"], "min": p["time_on_court"] / 60,
                                 **{v: p[k] for k, v in COLS.items()}})
    games = pd.DataFrame(rows)

    ids = []
    for pid, d in games.groupby("player_id"):
        m = load(f"player_{pid}.json")
        ids.append({"player_id": pid, "name": m["name"], "name_en": m["meta"]["alt_name"],
                    "birthday": m["meta"]["birthday"], "height": m["meta"]["height"],
                    "position": "/".join(POS[x] for x in m["meta"]["position"].split("And")),
                    "identity": m["meta"]["national_identity"], "names_seen": "|".join(sorted(d.name_box.unique())),
                    "teams_seen": "|".join(f"{s}:{t}" for s, t in d[["season", "team"]].drop_duplicates().values)})
    players = pd.DataFrame(ids)
    games = games.merge(players[["player_id", "name", "name_en", "identity"]], on="player_id")
    games.to_csv(OUT / "games.csv", index=False, encoding="utf-8-sig")
    players.to_csv(OUT / "players.csv", index=False, encoding="utf-8-sig")
    return games, players


if __name__ == "__main__":
    g, p = build()
    print(len(g), "球員場次;", len(p), "位球員;", p.identity.value_counts(dropna=False).to_dict())
    print("同一 ID 多種譯名:\n", p[p.names_seen.str.contains(r"\|")][["player_id", "names_seen"]].to_string())
    for key in (["birthday"], ["name_en"], ["name"]):
        d = p[p.duplicated(key, keep=False) & (p[key[0]] != "")].sort_values(key)
        print(f"不同 ID 但 {key[0]} 相同(疑似同一人,需人工檢查):\n", d[["player_id", "name", "name_en", "birthday", "height", "identity", "teams_seen"]].to_string())
