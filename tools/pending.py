#!/usr/bin/env python3
"""열람 승인 큐. 승인 없이 열 수 없는 원문 주소를 모았다가 주 1회 한 번에 승인받는다.
AX Signals·KR Appliance Signals·Life Signals 세 저장소가 같은 파일을 쓴다. 고칠 때는 세 곳을 함께 고친다.

왜 필요한가
  Claude 앱 세션의 WebFetch는 주소가 '어디서 왔는지'로 승인 여부를 정한다. 저장소의 .claude/settings.json은 이 승인에 영향이 없다.
  승인 없이 열림: 사용자가 채팅에 붙여 넣은 주소(메시지당 100개까지), 이 세션의 WebSearch 결과에 나온 주소, 이미 연 페이지와 같은 사이트의 링크.
  승인 필요: 파일에서 읽은 주소(레지스트리·기록·후보 파일), 기억해 내거나 직접 만든 주소.
  그래서 뒤의 주소는 바로 열지 않고 여기에 쌓고, 사용자가 링크 묶음을 붙여 넣으면 그 메시지 하나로 전부 승인된다.
  (문서: https://claude.com/docs/cowork/guide/web-links)

사용
  python3 tools/pending.py add <질문> <URL> --reason '왜 열어야 하는지' [--id <기록 ID>]
  python3 tools/pending.py list
  python3 tools/pending.py card [--repos ../kr_electronics_market ../crplatform] [--max 80]   # 주간 승인 카드
  python3 tools/pending.py done <URL> 확인|열리지않음 [--note '..']
  python3 tools/pending.py test

저장: state/pending_urls.jsonl (한 줄 = {q, added, status 대기|확인|열리지 않음, id, url, reason, checked_on, note})
"""
import argparse, datetime, json, re, sys, tempfile
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
REL = "state/pending_urls.jsonl"
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()
PER_MESSAGE = 100  # 메시지 하나에서 승인되는 링크 상한
BLOCKED = re.compile(r"robots|403|봇 차단|유료|로그인")  # 승인해도 열리지 않는 사유. 우회하지 않는다


def load(root):
    p = Path(root) / REL
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def save(root, rows):
    p = Path(root) / REL
    p.parent.mkdir(exist_ok=True)
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def bad(url):
    """붙여 넣을 묶음에 넣지 않을 주소와 그 이유."""
    u = urlparse(url)
    if u.scheme not in ("http", "https") or "." not in (u.hostname or "") or re.search(r"\s", url):
        return "주소 형식 오류"
    if "@" in u.netloc:
        return "계정 정보가 든 주소"
    if len(u.query) > 200:
        return "쿼리가 너무 긴 주소"
    return None


def add(root, q, url, reason, rid=None):
    why = bad(url)
    if why:
        return f"넣지 않음: {why}"
    rows = load(root)
    for r in rows:
        if r["url"] == url:
            if r["status"] != "확인":
                return f"이미 있음({r['status']})"
            r.update(status="대기", added=TODAY, reason=reason, q=q)  # 목록 페이지처럼 다시 봐야 하는 주소
            if rid:
                r["id"] = rid
            save(root, rows)
            return "다시 대기로 바꿈"
    rows.append({"q": q, "added": TODAY, "status": "대기", "id": rid, "url": url, "reason": reason})
    save(root, rows)
    return "추가"


def done(root, url, status, note=None):
    rows, n = load(root), 0
    for r in rows:
        if r["url"] == url:
            r.update(status=status, checked_on=TODAY); n += 1
            if note:
                r["note"] = note
    if n:
        save(root, rows)
    return n


def card(roots, cap):
    cap = min(cap, PER_MESSAGE)
    picked, left_out, seen = [], [], set()
    for root in roots:
        for r in load(root):
            if r["status"] != "대기" or r["url"] in seen:
                continue
            seen.add(r["url"])
            why = bad(r["url"]) or ("사이트가 막음" if BLOCKED.search(r.get("reason") or "") else None)
            (left_out if why else picked).append((Path(root).resolve().name, r, why))
    picked.sort(key=lambda x: x[1]["added"])  # 오래 기다린 것부터
    rest, picked = len(picked[cap:]), picked[:cap]
    out = [f"승인 대기 {len(picked) + rest}건, 이번 묶음 {len(picked)}건" + (f", 다음 주로 {rest}건" if rest else "")]
    if picked:
        out += ["", "| 번호 | 저장소 | 기록 | 사이트 | 사유 |", "|---|---|---|---|---|"]
        for i, (name, r, _) in enumerate(picked, 1):
            reason = (r.get("reason") or "").replace("|", "/")[:60]
            out.append(f"| {i} | {name} | {r.get('id') or r['q']} | {urlparse(r['url']).hostname} | {reason} |")
        out += ["", "아래 묶음을 복사해 이 대화에 붙여 넣으면 전부 승인됩니다. 원하지 않는 줄은 지우고 보내세요.", "", "```"]
        out += [r["url"] for _, r, _ in picked] + ["```"]
    if left_out:
        out += ["", "묶음에서 뺀 것(승인해도 열 수 없거나 확인이 필요한 주소):"]
        out += [f"- {name} {r.get('id') or r['q']}: {why}, {r['url'][:120]}" for name, r, why in left_out]
    return "\n".join(out)


def test():
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        assert add(a, "C1", "https://ex.com/1", "레지스트리") == "추가"
        assert add(a, "C1", "https://ex.com/1", "레지스트리").startswith("이미 있음")
        assert add(b, "S1", "https://ex.com/1", "중복") == "추가"
        assert add(b, "S1", "https://ex.com/2", "http 403") == "추가"
        assert add(b, "S1", "https://u:p@ex.com/3", "x").startswith("넣지 않음")
        assert add(b, "S1", "ftp://ex.com/3", "x").startswith("넣지 않음")
        c = card([a, b], 80)
        block = c.split("```")[1].split()
        assert block == ["https://ex.com/1"] and "사이트가 막음" in c, c
        for i in range(150):
            add(a, "C2", f"https://ex.com/n{i}", "많음")
        c = card([a, b], 500)
        assert len(c.split("```")[1].split()) == 100 and "다음 주로 51건" in c, c[:80]
        assert done(a, "https://ex.com/1", "확인") == 1 and done(a, "https://none", "확인") == 0
        assert add(a, "C1", "https://ex.com/1", "새 발표") == "다시 대기로 바꿈"
        done(a, "https://ex.com/1", "열리지 않음")
        assert add(a, "C1", "https://ex.com/1", "또") == "이미 있음(열리지 않음)"
    print("OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("add"); p.add_argument("q"); p.add_argument("url"); p.add_argument("--reason", required=True); p.add_argument("--id")
    s.add_parser("list")
    p = s.add_parser("card"); p.add_argument("--repos", nargs="*", default=[]); p.add_argument("--max", type=int, default=80)
    p = s.add_parser("done"); p.add_argument("url"); p.add_argument("status", choices=["확인", "열리지않음"]); p.add_argument("--note")
    s.add_parser("test")
    x = ap.parse_args()
    if x.cmd == "add":
        print(add(ROOT, x.q, x.url, x.reason, x.id))
    elif x.cmd == "list":
        for r in load(ROOT):
            if r["status"] == "대기":
                print(r["added"], r["q"], r.get("id") or "", r["url"], "|", r.get("reason") or "")
    elif x.cmd == "card":
        missing = [r for r in x.repos if not Path(r).is_dir()]
        if missing:
            sys.exit(f"저장소 폴더 없음: {', '.join(missing)}")
        print(card([ROOT, *x.repos], x.max))
    elif x.cmd == "done":
        n = done(ROOT, x.url, x.status.replace("않음", " 않음"), x.note)
        print(f"{n}건 갱신"); sys.exit(0 if n else 1)
    else:
        test()
