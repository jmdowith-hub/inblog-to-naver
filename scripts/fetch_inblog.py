#!/usr/bin/env python3
"""인블로그 글 1편을 받아 source.json + source.md로 저장한다.

사용:
  python3 fetch_inblog.py <글 URL 또는 slug> --out <폴더>
  python3 fetch_inblog.py --list [--category 취업-준비-꿀팁] > posts.tsv   # sitemap 기준 발행 글 목록
  python3 fetch_inblog.py --from-html editor.html --title "제목" [--desc "메타 설명"] [--category 산업-아티클] --out <폴더>
      # 초안(미발행) 글: 인블로그 에디터의 .ProseMirror outerHTML을 저장해 넣는다
"""
import sys, re, json, html, argparse, urllib.request, urllib.parse, os
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor

BASE = "https://blog.careermizing.com"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
REPOST_HOSTS = ("blog.naver.com", "m.blog.naver.com", "tistory.com", "brunch.co.kr", "velog.io", "kakaocdn.net")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")


def norm_url(u):
    if not u.startswith("http"):
        u = BASE + "/" + u.lstrip("/")
    p = urllib.parse.urlsplit(u)
    path = urllib.parse.quote(urllib.parse.unquote(p.path))
    return urllib.parse.urlunsplit((p.scheme, p.netloc, path, "", ""))


def meta(h, prop):
    m = re.search(r'<meta[^>]+(?:property|name)="%s"[^>]+content="([^"]*)"' % re.escape(prop), h)
    return html.unescape(m.group(1)) if m else ""


def real_img(src):
    """image.inblog.dev?url=... 프록시를 원본 주소로 푼다."""
    src = html.unescape(src or "")
    q = urllib.parse.urlsplit(src).query
    u = urllib.parse.parse_qs(q).get("url")
    return html.unescape(u[0]) if u else src


class Body(HTMLParser):
    """div.tiptap 안쪽을 블록 목록으로 바꾼다."""
    BLOCK = {"p", "h1", "h2", "h3", "h4", "ul", "ol", "blockquote", "hr", "figure", "table", "pre"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0; self.inbody = False; self.body_depth = None
        self.blocks = []; self.cur = None; self.cur_depth = None
        self.buf = []; self.links = []; self.li = 0; self.in_li = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("br", "img", "hr", "meta", "link", "input", "source", "col", "wbr", "area", "embed", "param", "track"):
            self._void(tag, a); return
        self.depth += 1
        if not self.inbody:
            if tag == "div" and "tiptap" in (a.get("class") or "").split():
                self.inbody = True; self.body_depth = self.depth
            return
        if self.cur is None and tag in self.BLOCK:
            self.cur = {"type": tag, "md": "", "img": None, "caption": "", "rows": []}
            self.cur_depth = self.depth; self.buf = []
            return
        if self.cur is None:
            return
        t = self.cur["type"]
        if tag in ("strong", "b"): self.buf.append("**")
        elif tag == "a": self.links.append(a.get("href", "")); self.buf.append("[")
        elif tag == "li":
            self.li += 1
            self.buf.append("\n" + ("1. " if t == "ol" else "- "))
        elif tag in ("tr",): self.cur["rows"].append([])
        elif tag in ("td", "th"): self.buf = []
        elif tag == "figcaption": self.buf = []

    def handle_endtag(self, tag):
        if not self.inbody:
            self.depth -= 1; return
        if self.cur is not None:
            t = self.cur["type"]
            if tag in ("strong", "b"): self.buf.append("**")
            elif tag == "a":
                href = self.links.pop() if self.links else ""
                self.buf.append("](%s)" % href)
            elif tag in ("td", "th") and self.cur["rows"]:
                self.cur["rows"][-1].append("".join(self.buf).strip()); self.buf = []
            elif tag == "figcaption":
                self.cur["caption"] = "".join(self.buf).strip(); self.buf = []
            elif tag == "p" and t in ("blockquote", "ul", "ol") :
                self.buf.append("\n" if t == "blockquote" else "")
            if self.depth == self.cur_depth:
                self._close()
        if self.depth == self.body_depth:
            self.inbody = False
        self.depth -= 1

    def _void(self, tag, a):
        if not self.inbody: return
        if tag == "br" and self.cur is not None: self.buf.append("\n")
        elif tag == "hr" and self.cur is None: self.blocks.append({"type": "hr", "md": "---"})
        elif tag == "img":
            src = real_img(a.get("src", ""))
            if self.cur is not None: self.cur["img"] = src
            else: self.blocks.append({"type": "figure", "md": "", "img": src, "caption": a.get("alt", "")})

    def handle_data(self, d):
        if self.inbody and self.cur is not None:
            self.buf.append(d.replace("\xa0", " "))

    def _close(self):
        c = self.cur; t = c["type"]
        text = re.sub(r"\*\*\s*\*\*", "", "".join(self.buf)).strip()
        text = re.sub(r"[ \t]+\n", "\n", text)
        if t == "figure" or c.get("img"):
            c["type"] = "figure"; c["md"] = "![%s](%s)" % (c.get("caption", ""), c.get("img") or "")
        elif t == "table":
            rows = [r for r in c["rows"] if any(r)]
            if rows:
                lines = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])]
                lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
                c["md"] = "\n".join(lines)
        elif t in ("h1", "h2", "h3", "h4"):
            lvl = {"h1": 2, "h2": 2, "h3": 3, "h4": 3}[t]
            c["md"] = "#" * lvl + " " + text.replace("**", "")
        elif t == "blockquote":
            c["md"] = "\n".join("> " + l for l in text.split("\n") if l.strip())
        elif t in ("ul", "ol"):
            c["md"] = "\n".join(l for l in text.split("\n") if l.strip())
        else:
            c["md"] = text
        c.pop("rows", None)
        if c["md"].strip() and c["md"].strip() not in ("**", ""):
            self.blocks.append(c)
        self.cur = None; self.cur_depth = None; self.buf = []


def fetch(url, raw=None, title=None, desc="", cat=None):
    if raw is not None:
        h = '<h1 style="word-break:keep-all">%s</h1><meta name="description" content="%s">' % (html.escape(title or ""), html.escape(desc or "")) + raw
        if cat: h += '<a href="/category/%s"></a>' % cat
    else:
        url = norm_url(url)
        h = get(url)
    p = Body(); p.feed(h)
    m = re.search(r"<h1[^>]*>(.*?)</h1>", h[h.find('word-break:keep-all') - 400:], re.S)
    title = html.unescape(re.sub("<[^>]+>", "", m.group(1))).strip() if m else meta(h, "og:title").split(" - ")[0]
    cats = sorted(set(urllib.parse.unquote(c) for c in re.findall(r'href="(?:https://blog\.careermizing\.com)?/category/([^"/?#]+)"', h)))
    body_links = re.findall(r"\]\((https?://[^)]+)\)", "\n".join(b["md"] for b in p.blocks if b["type"] != "figure"))
    imgs = [b.get("img") for b in p.blocks if b["type"] == "figure"]
    flags = []
    ext = [l for l in body_links if any(x in l for x in REPOST_HOSTS) and "careermizing" not in l]
    if ext: flags.append("외부 블로그 링크 있음(남의 글 재게시 가능성): " + ", ".join(ext[:3]))
    txt = "\n".join(b["md"] for b in p.blocks)
    if re.search(r"님께서 남겨주신|출처\s*[:：]|원문\s*[:：]", txt): flags.append("후기 제공자·출처 표기 있음: 같은 글이 다른 블로그에 먼저 올라가 있는지 검색해 확인")
    if any("kakaocdn" in (i or "") or "notion.so" in (i or "") for i in imgs): flags.append("본문 이미지가 만료형 주소(kakaocdn/notion): 원본 파일 필요")
    src = {
        "url": url,
        "title": title,
        "subtitle": meta(h, "description") or meta(h, "og:description"),
        "category_slugs": cats[:3],
        "published": meta(h, "article:published_time"),
        "cover": real_img(meta(h, "og:image")) if "featured_image" in meta(h, "og:image") else "",
        "images": imgs,
        "flags": flags,
        "blocks": [{k: v for k, v in b.items() if v not in (None, "", [])} for b in p.blocks],
    }
    md = "# " + title + "\n\n" + "\n\n".join(b["md"] for b in p.blocks) + "\n"
    return src, md


def list_posts(category=None):
    sm = get(BASE + "/sitemap.xml")
    urls = [u for u in re.findall(r"<loc>([^<]+)</loc>", sm) if "/category/" not in u and "/author/" not in u and u.rstrip("/") != BASE]
    led = {}
    lp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ledger.json")
    if os.path.exists(lp):
        for r in json.load(open(lp)):
            led[norm_url(r["inblog_url"])] = "%s:%s(%s)" % (r["blog"], r["logNo"], r.get("washed") and "워싱" or "원문")

    def one(u):
        try:
            h = get(u)
            cats = re.findall(r'href="(?:https://blog\.careermizing\.com)?/category/([^"/?#]+)"', h)
            cat = urllib.parse.unquote(cats[0]) if cats else "(없음)"
            t = re.sub(r"\s+", " ", meta(h, "og:title").split(" - ")[0]).strip()
            return cat, meta(h, "article:published_time")[:10], led.get(norm_url(u), "-"), t, u
        except Exception as e:
            return "ERR", "", "-", str(e), u
    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(one, urls))
    rows.sort(key=lambda r: (r[0], r[1]))
    print("카테고리\t발행일\t네이버 이전\t제목\tURL")
    for r in rows:
        if category and r[0] != category: continue
        print("\t".join(r))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("url", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--category")
    ap.add_argument("--from-html"); ap.add_argument("--title"); ap.add_argument("--desc", default="")
    a = ap.parse_args()
    if a.list:
        list_posts(a.category); sys.exit()
    if a.from_html:
        src, md = fetch("draft", open(a.from_html).read(), a.title, a.desc, a.category)
    else:
        src, md = fetch(a.url)
    out = a.out or "."
    os.makedirs(out, exist_ok=True)
    json.dump(src, open(os.path.join(out, "source.json"), "w"), ensure_ascii=False, indent=1)
    open(os.path.join(out, "source.md"), "w").write(md)
    print(json.dumps({k: src[k] for k in ("title", "subtitle", "category_slugs", "published", "cover", "flags")}, ensure_ascii=False, indent=1))
    print("blocks:", len(src["blocks"]), "images:", len(src["images"]), "chars:", len(md))
