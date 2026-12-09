#!/usr/bin/env python3
"""네이버용 마크다운(naver.md)을 스마트에디터 붙여넣기용 HTML로 바꾸고, 하단 CTA를 붙인다.

사용: python3 build_naver_html.py naver.md --campaign <utm_campaign> [--out-dir 폴더] [--disclosure "문구"] [--no-cta] [--edit]
출력: paste.html(본문+CTA 텍스트), images.json(올릴 이미지 순서), meta.json(제목, CTA 링크)

마크다운 규칙
  # 제목(첫 줄)          → 발행 제목(본문에는 넣지 않음)
  ## 소제목               → 24px 굵게 #10205C
  ### 작은 소제목         → 19px 굵게
  **굵게**, [글](URL), - 목록, 1. 목록, > 인용, --- 구분선
  ![설명](파일경로)       → [[IMAGE n]] 자리표시. 붙여넣은 뒤 이 자리에 사진 추가로 업로드
  - [ ] 항목              → □ 항목
  본문 맨 앞에는 [[THUMBNAIL]], CTA에는 [[CTA_IMAGE]] 자리표시가 들어간다. 썸네일을 가장 먼저 올려야 대표 이미지가 된다
  | 표 |                  → 스마트에디터 표(se-table)로 붙음(2026-12-09 확인). 첫 행은 굵게. --table-list면 "항목: 값" 목록
"""
import re, sys, json, html, argparse, os

CTA_URL = "https://www.careermizing.com/?utm_source=naver_blog&utm_medium=blog&utm_campaign={c}"
H2 = '<p><span style="font-size:24px;color:#10205C"><b>{}</b></span></p>'
H3 = '<p><span style="font-size:19px"><b>{}</b></span></p>'


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", lambda m: '<a href="%s">%s</a>' % (html.unescape(m.group(2)).replace('"', "%22"), m.group(1)), s)
    return s


def build(md, campaign, disclosure=None, cta=True, thumb=True, table_mode="table"):
    lines = md.strip().splitlines()
    title = lines[0][2:].strip() if lines and lines[0].startswith("# ") else ""
    if title: lines = lines[1:]
    lines = [re.sub(r"^(\s*)[-*]\s+\[[ xX]?\]\s*", r"\1- □ ", l) for l in lines]   # 체크박스 → □
    out, images, i = (["<p>[[THUMBNAIL]]</p>"] if thumb else []), [], 0
    if disclosure:
        out.append('<p><span style="color:#5F6870">%s</span></p>' % inline(disclosure))
    while i < len(lines):
        l = lines[i].rstrip()
        if not l.strip(): i += 1; continue
        if l.startswith("### "): out.append(H3.format(inline(l[4:]))); i += 1; continue
        if l.startswith("## "): out.append(H2.format(inline(l[3:]))); i += 1; continue
        if re.match(r"^-{3,}$", l.strip()): out.append("<hr>"); i += 1; continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)]*)\)", l.strip())
        if m:
            images.append({"n": len(images) + 1, "caption": m.group(1), "file": m.group(2)})
            out.append("<p>[[IMAGE %d]]</p>" % len(images)); i += 1; continue
        if l.startswith(">"):
            q = []
            while i < len(lines) and lines[i].startswith(">"):
                q.append(inline(lines[i].lstrip("> ").strip())); i += 1
            out.append("<blockquote>%s</blockquote>" % "".join("<p>%s</p>" % x for x in q if x)); continue
        if re.match(r"^\s*([-*]|\d+\.)\s", l):
            tag = "ol" if re.match(r"^\s*\d+\.", l) else "ul"; items = []
            while i < len(lines) and re.match(r"^\s*([-*]|\d+\.)\s", lines[i]):
                items.append(inline(re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i]))); i += 1
            out.append("<%s>%s</%s>" % (tag, "".join("<li><p>%s</p></li>" % x for x in items), tag)); continue
        if l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.match(r"^:?-+:?$", c) for c in cells): rows.append(cells)
                i += 1
            if table_mode == "list":
                head, body = rows[0], rows[1:]
                items = ["<b>%s</b> · %s" % (inline(r[0]), " / ".join("%s: %s" % (inline(h), inline(c)) for h, c in zip(head[1:], r[1:]))) for r in body]
                out.append("<ul>%s</ul>" % "".join("<li><p>%s</p></li>" % x for x in items)); continue
            trs = []
            for k, r in enumerate(rows):
                cell = (lambda x: "<p><b>%s</b></p>" % inline(x.replace("**", ""))) if k == 0 else (lambda x: "<p>%s</p>" % inline(x))
                trs.append("<tr>%s</tr>" % "".join("<td>%s</td>" % cell(c) for c in r))
            out.append("<table><tbody>%s</tbody></table>" % "".join(trs)); continue
        para = [l.strip()]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|>|-{3}|[-*]\s|\d+\.\s|!\[|\|)", lines[i]):
            para.append(lines[i].strip()); i += 1
        out.append("<p>%s</p>" % "<br>".join(inline(x) for x in para))
    url = CTA_URL.format(c=campaign)
    if cta:
        out += ["<hr>",
                '<p><span style="font-size:19px"><b>경험정리부터 자소서, 면접까지 한 번에</b></span></p>',
                "<p>1.5만 건의 실제 합격 데이터로 서류부터 면접까지 완성하세요.</p>",
                "<p>[[CTA_IMAGE]]</p>",
                '<p><a href="%s"><b>커리어마이징 무료로 시작하기 →</b></a></p>' % url]
    return title, "".join(out), images, url


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("md"); ap.add_argument("--campaign", required=True)
    ap.add_argument("--out-dir", default="."); ap.add_argument("--disclosure"); ap.add_argument("--no-cta", action="store_true")
    ap.add_argument("--table-list", action="store_true")
    ap.add_argument("--edit", action="store_true", help="기존 글 수정용: 썸네일·CTA 자리 없이 본문만")
    a = ap.parse_args()
    if not re.match(r"^[a-z0-9_]+$", a.campaign): sys.exit("utm_campaign은 영문 소문자·숫자·밑줄만: " + a.campaign)
    title, body, images, url = build(open(a.md).read(), a.campaign, a.disclosure, not (a.no_cta or a.edit), not a.edit, "list" if a.table_list else "table")
    os.makedirs(a.out_dir, exist_ok=True)
    open(os.path.join(a.out_dir, "paste.html"), "w").write(body)
    json.dump(images, open(os.path.join(a.out_dir, "images.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({"title": title, "cta_url": url, "title_len": len(title)}, open(os.path.join(a.out_dir, "meta.json"), "w"), ensure_ascii=False, indent=1)
    print("제목(%d자): %s" % (len(title), title)); print("CTA:", url)
    print("본문 HTML %d자, 이미지 자리 %d개" % (len(body), len(images)))
    if len(title) > 40: print("경고: 제목이 40자를 넘음. 모바일 검색 결과에서 잘림")
