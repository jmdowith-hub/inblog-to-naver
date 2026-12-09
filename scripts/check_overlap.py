#!/usr/bin/env python3
"""원문(source.md)과 네이버용 재작성본(naver.md)의 겹침을 잰다. 네이버 유사문서 판정 로직은 비공개라 이 수치는 대리 지표다.

사용: python3 check_overlap.py source.md naver.md [--json]
기준(전부 통과해야 PASS):
  제목    : 글자 2-gram 유사도 < 0.5, 원문 제목과 같은 구절(10자 이상) 없음
  도입부  : 첫 300자의 원문 재사용률 <= 25%
  본문    : 문장 변형률(새 문장마다 가장 비슷한 원문 문장과의 차이 평균) >= 30%, 전체 변형률(글 전체 글자 diff) >= 30%
            참고: 어미만 바꾸면 5% 안팎, 문장·구성을 함께 바꾸면 50~60%. 70%를 넘으면 사실상 새 글이므로 수치·사실 누락만 다시 확인
  통문장  : 원문과 똑같은 문장(20자 이상) 비율 <= 10%
  연속일치: 원문과 60자 이상 연속으로 같은 구간 0개
  소제목  : 원문 소제목과 똑같은 소제목 비율 <= 30%
"""
import re, sys, json
from difflib import SequenceMatcher

N = 5


def parse(md):
    lines = md.strip().splitlines()
    title = ""
    if lines and lines[0].startswith("# "):
        title = lines[0][2:].strip(); lines = lines[1:]
    body = "\n".join(lines)
    body = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", body)            # 이미지
    body = re.sub(r"\[\[[^\]]*\]\]", "", body)                  # [[IMAGE]] 등 자리표시
    body = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", body)        # 링크 → 텍스트
    heads = [re.sub(r"^#+\s*", "", l).strip() for l in body.splitlines() if re.match(r"^#{2,4}\s", l)]
    return title, body, heads


def clean(s):
    return re.sub(r"[^0-9A-Za-z가-힣]", "", s)


def grams(s, n=N):
    s = clean(s)
    return [s[i:i + n] for i in range(max(0, len(s) - n + 1))]


def reuse(new, src_set):
    g = grams(new)
    return sum(1 for x in g if x in src_set) / len(g) if g else 0.0


def sentences(s):
    s = re.sub(r"^[#>\-\d\.\s|*]+", "", s, flags=re.M)
    parts = re.split(r"(?<=[.!?])\s+|\n+", s)
    return [p.strip() for p in parts if len(clean(p)) >= 20]


def bigram_sim(a, b):
    A = set(grams(a, 2)); B = set(grams(b, 2))
    return len(A & B) / len(A | B) if A | B else 0.0


def long_runs(a, b, k=60):
    a, b = clean(a), clean(b)
    sm = SequenceMatcher(None, a, b, autojunk=False)
    return [a[m.a:m.a + m.size] for m in sm.get_matching_blocks() if m.size >= k]


def main():
    src_md, new_md = open(sys.argv[1]).read(), open(sys.argv[2]).read()
    st, sb, sh = parse(src_md); nt, nb, nh = parse(new_md)
    src_set = set(grams(sb + st))
    r = {}
    # 제목
    common = SequenceMatcher(None, clean(st), clean(nt), autojunk=False).find_longest_match(0, len(clean(st)), 0, len(clean(nt)))
    r["title_sim"] = round(bigram_sim(st, nt), 2)
    r["title_common"] = clean(st)[common.a:common.a + common.size]
    # 도입부: 첫 소제목 전까지, 최대 300자
    intro = re.split(r"\n#{2,4}\s|\n---", nb, maxsplit=1)[0][:300]
    r["intro_reuse"] = round(reuse(intro, src_set), 2)
    # 본문
    ss_list = [clean(x) for x in sentences(sb)]
    ss = set(ss_list)
    ns = sentences(nb)
    best = []
    for x in ns:
        cx = clean(x)
        best.append(max((SequenceMatcher(None, cx, y, autojunk=False).ratio() for y in ss_list), default=0))
    r["sent_change"] = round(1 - sum(best) / len(best), 2) if best else 1.0
    r["near_copies"] = sum(1 for b in best if b >= 0.85)     # 거의 그대로인 문장 수
    r["body_change"] = round(1 - SequenceMatcher(None, clean(sb), clean(nb), autojunk=False).ratio(), 2)
    same = [x for x in ns if clean(x) in ss]
    r["same_sentences"] = len(same); r["sentences"] = len(ns)
    r["same_sentence_ratio"] = round(len(same) / len(ns), 2) if ns else 0
    runs = long_runs(sb, nb)
    r["long_runs"] = len(runs)
    sh_set = set(clean(h) for h in sh)
    r["same_heads"] = round(sum(1 for h in nh if clean(h) in sh_set) / len(nh), 2) if nh else 0
    r["chars_src"] = len(clean(sb)); r["chars_new"] = len(clean(nb))
    checks = {
        "제목": r["title_sim"] < 0.5 and len(r["title_common"]) < 10,
        "도입부": r["intro_reuse"] <= 0.25,
        "본문 변형률>=30%": r["sent_change"] >= 0.30 and r["body_change"] >= 0.30,
        "통문장<=10%": r["same_sentence_ratio"] <= 0.10,
        "60자 연속일치 0": r["long_runs"] == 0,
        "소제목 동일<=30%": r["same_heads"] <= 0.30,
    }
    r["checks"] = checks; r["pass"] = all(checks.values())
    if "--json" in sys.argv:
        print(json.dumps(r, ensure_ascii=False, indent=1)); sys.exit(0 if r["pass"] else 1)
    ok = lambda b: "OK " if b else "FAIL"
    print(f"[{ok(checks['제목'])}] 제목 유사도 {r['title_sim']} / 최장 공통구절 '{r['title_common']}'")
    print(f"[{ok(checks['도입부'])}] 도입부 원문 재사용 {r['intro_reuse']:.0%}")
    print(f"[{ok(checks['본문 변형률>=30%'])}] 문장 변형률 {r['sent_change']:.0%} / 전체 변형률 {r['body_change']:.0%} (목표 30% 이상)  글자수 {r['chars_src']}→{r['chars_new']}")
    print(f"       원문과 85% 이상 비슷한 문장 {r['near_copies']}개 (많으면 그 문장부터 고침)")
    print(f"[{ok(checks['통문장<=10%'])}] 원문과 같은 문장 {r['same_sentences']}/{r['sentences']} ({r['same_sentence_ratio']:.0%})")
    print(f"[{ok(checks['60자 연속일치 0'])}] 60자 이상 연속 일치 {r['long_runs']}곳")
    print(f"[{ok(checks['소제목 동일<=30%'])}] 원문과 같은 소제목 {r['same_heads']:.0%}")
    for x in same[:8]: print("   같은 문장:", x.replace("**", "")[:80])
    for x in runs[:5]: print("   연속 일치:", x[:80])
    print("PASS" if r["pass"] else "FAIL: 위 항목을 고친 뒤 다시 실행")
    sys.exit(0 if r["pass"] else 1)


if __name__ == "__main__":
    main()
