"""판정표 '값' 칸: 지표 기록의 최근 시계열 5개를 줄바꿈으로 만든다.

우선순위: ① 정기 수집된 공식 통계(data/factbase.sqlite, data/indicator_map.json에 대응이 있는 기록)
          ② 기록의 extra.series(보고서·조사에서 옮긴 시계열)
행(row)에서 series=[(라벨, 기록ID[, extra 키[, 단위]])]로 지정한다. 라벨이 둘 이상이면 같은 연도끼리 '·'로 잇는다.
"""
import json, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
_RECS, _CONN, _MAP = {}, None, None


def _load():
    global _RECS, _CONN, _MAP
    if _RECS:
        return
    for f in ROOT.glob("*/*/records.jsonl"):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                _RECS[r["id"]] = r
    _MAP = json.loads((ROOT / "data" / "indicator_map.json").read_text(encoding="utf-8"))["records"]
    _CONN = sqlite3.connect(f"file:{ROOT / 'data' / 'factbase.sqlite'}?mode=ro", uri=True)


def _unit(u):
    u = (u or "").strip()
    head = u.split("(")[0].split("/")[0].strip()
    return {"지수": "", "분/일": "분"}.get(u, head if head not in ("지수",) else "")


def _fmt(v, unit):
    if unit == "%":
        s = f"{round(v, 2):.2f}".rstrip("0")
        s = s + "0" if s.endswith(".") else s
        return s + "%"
    if isinstance(v, float) and v.is_integer() and abs(v) >= 1000:
        v = int(v)
    if isinstance(v, int):
        s = f"{v:,}"
    else:
        s = f"{round(v, 2):.2f}".rstrip("0")
        s = s + "0" if s.endswith(".") else s
        if s.endswith(".0") and unit not in ("세", "시간", "㎡", "배"):
            s = s[:-2]
    return f"{s}{unit}"


def get(rid, key="series"):
    """{연도: 값}, 단위, 출처('DB'|'기록')"""
    _load()
    r = _RECS[rid]
    if key == "series" and rid in _MAP:
        import factbase_sync as fs
        vals = fs.compute(_CONN, _MAP[rid])
        if vals:
            return {str(y): v for y, v in vals.items()}, r.get("unit", ""), "DB"
    s = (r.get("extra") or {}).get(key)
    if not isinstance(s, dict):
        raise KeyError(f"{rid}.{key} 시계열 없음")
    return {str(y): v for y, v in s.items()}, r.get("unit", ""), "기록"


def lines(spec, n=5):
    """spec: [(라벨, 기록ID[, 키[, 단위]])] → [(연도, '문자열')] 최근 n개"""
    parts = []
    for item in spec:
        label, rid = item[0], item[1]
        key = item[2] if len(item) > 2 and item[2] else "series"
        data, unit, _ = get(rid, key)
        parts.append((label, data, item[3] if len(item) > 3 and item[3] else _unit(unit)))
    years = sorted(set.intersection(*(set(d) for _, d, _ in parts)), key=lambda y: int(str(y)[:4]))[-n:]
    out = []
    for y in years:
        txt = " · ".join((f"{lb} " if lb else "") + _fmt(d[y], u) for lb, d, u in parts)
        out.append((y, txt))
    return out
