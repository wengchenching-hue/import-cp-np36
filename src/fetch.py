"""擷取 TPBL 例行賽資料到 data/raw/。已存在的檔不重抓;要更新本季請加 --refresh。

合規:只抓官網頁面本身會呼叫的公開端點,每次間隔 3 秒,遇 429 依伺服器指示等待,不登入、不繞過任何阻擋。
"""
import json, sys, time, urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
API = "https://api.tpbl.basketball/api"
SEASONS = {1: 2, 2: 9, 3: 656}  # season_id -> 例行賽 division_id


def get(path, name, refresh=False):
    f = RAW / name
    if f.exists() and not refresh:
        return json.loads(f.read_text("utf-8"))
    for attempt in range(3):
        try:
            req = urllib.request.Request(f"{API}/{path}", headers={"User-Agent": "course-research-script/1.0"})
            data = json.load(urllib.request.urlopen(req, timeout=40))
            break
        except OSError as e:
            if attempt == 2:
                raise
            retry = getattr(e, "headers", None) and e.headers.get("Retry-After")
            time.sleep(int(retry) if retry and retry.isdigit() else 60)
    f.write_text(json.dumps(data, ensure_ascii=False), "utf-8")
    time.sleep(3)
    return data


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    refresh = "--refresh" in sys.argv
    ids = set()
    for sid, div in SEASONS.items():
        r = refresh and sid == max(SEASONS)
        games = get(f"seasons/{sid}/games", f"games_{sid}.json", r)
        ids |= {p["id"] for p in get(f"divisions/{div}/players", f"roster_{sid}.json", r)}
        ids |= {p["player"]["id"] for p in get(f"games/stats/players?division_id={div}", f"players_{sid}.json", r)}
        get(f"games/stats/teams?division_id={div}", f"teams_{sid}.json", r)
        done = [g for g in games if g["division_id"] == div and g["status"] == "COMPLETED"]
        for g in done:
            get(f"games/{g['id']}/stats", f"box_{g['id']}.json")
        print(f"season {sid}: {len(done)} 場完賽")
    for i in sorted(ids):  # 個人頁資料:身份(Local/Imported…)與英文名只有這裡有
        get(f"players/{i}", f"player_{i}.json")
    print(f"{len(ids)} 位球員")
