#!/usr/bin/env python3
"""FlowSite 인사이트 빌드: content/posts/*.md -> public/insights/, 홈 최신글, sitemap, llms.txt.
사용: python3 scripts/build.py  (저장소 루트에서 실행, 표준 라이브러리만 사용)"""
import html, json, re, sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
URL = SITE.get("url", "").rstrip("/")
E = html.escape


def inline(s):
    s = E(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', s)
    return s


def md(body):
    out, faq, buf, lst, q = [], [], [], None, None

    def flush():
        nonlocal buf, lst
        if buf:
            out.append("<p>" + inline(" ".join(buf)) + "</p>")
            buf = []
        if lst:
            out.append("<%s>%s</%s>" % (lst[0], "".join("<li>%s</li>" % inline(i) for i in lst[1]), lst[0]))
            lst = None

    in_faq = False
    tbl = []

    def flush_tbl():
        rows = [[c.strip() for c in r.strip("|").split("|")] for r in tbl if not re.match(r"^\|[\s:\-|]+\|$", r)]
        if rows:
            out.append('<div class="tw"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
                "".join("<th>%s</th>" % inline(c) for c in rows[0]),
                "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in rows[1:])))
        tbl.clear()

    for line in body.splitlines() + [""]:
        t = line.strip()
        if t.startswith("|") and t.endswith("|"):
            if buf or lst:
                flush()
            tbl.append(t)
            continue
        if tbl:
            flush_tbl()
        if not t:
            if q and buf:
                faq.append((q, " ".join(buf)))
                q = None
            flush()
        elif t.startswith("## "):
            flush()
            in_faq = "자주 묻는 질문" in t
            out.append("<h2>%s</h2>" % inline(t[3:]))
        elif t.startswith("### "):
            flush()
            out.append("<h3>%s</h3>" % inline(t[4:]))
            q = t[4:] if in_faq else None
        elif t.startswith("> "):
            flush()
            out.append('<p class="answer">%s</p>' % inline(t[2:]))
        elif t.startswith("- "):
            if buf:
                flush()
            if not lst or lst[0] != "ul":
                flush()
                lst = ("ul", [])
            lst[1].append(t[2:])
        elif re.match(r"\d+\. ", t):
            if not lst or lst[0] != "ol":
                flush()
                lst = ("ol", [])
            lst[1].append(re.sub(r"^\d+\. ", "", t))
        else:
            buf.append(t)
    return "\n".join(out), faq


def parse(p):
    raw = p.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    if not m:
        sys.exit("frontmatter 없음: %s" % p)
    meta = dict(l.split(":", 1) for l in m.group(1).splitlines() if ":" in l)
    meta = {k.strip(): v.strip() for k, v in meta.items()}
    for k in ("title", "description", "date", "slug"):
        if not meta.get(k):
            sys.exit("%s 누락: %s" % (k, p))
    meta["html"], meta["faq"] = md(m.group(2))
    return meta


HEAD = """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | FlowSite 2.0</title>
<meta name="description" content="{desc}">
<meta property="og:type" content="{ogtype}"><meta property="og:locale" content="ko_KR">
<meta property="og:site_name" content="FlowSite 2.0 by CloudHospital">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
{ogimg}<meta name="theme-color" content="#031A65">{canon}
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/outfit@5/800.css">
<link rel="stylesheet" href="/assets/article.css">
<link rel="alternate" type="application/rss+xml" title="FlowSite 인사이트" href="/rss.xml">{ld}
</head><body>
<nav><div class="wrap"><a class="brand" href="/"><span class="en">Flow<i>Site</i> 2.0</span><span>by CloudHospital</span></a><a class="btn" href="/#contact">무료 진단 신청</a></div></nav>
"""
FOOT = """<aside class="cta"><div class="wrap"><h2>계약 전에 숫자부터 보십시오.</h2><p>병원명과 진료과만 보내주시면 현재 검색 노출과 AI 인식 상태를 확인해 회신드립니다.</p><a class="btn" href="/#contact">우리 병원 검색·AI 노출 무료 진단</a> <a class="btn line" href="/#price">가격과 클릭 목표 보기</a></div></aside>
<footer><div class="wrap"><p>FlowSite 2.0 by CloudHospital · 클라우드호스피탈 주식회사 · icloudhospital.com</p><p>© 2026 CloudHospital. All rights reserved.</p></div></footer>
</body></html>
"""


def ogimg():
    if not URL:
        return ""
    return ('<meta property="og:image" content="%s/assets/og.png"><meta property="og:image:width" content="1200">'
            '<meta property="og:image:height" content="630"><meta property="og:image:alt" content="FlowSite 2.0 by CloudHospital">'
            '<meta name="twitter:card" content="summary_large_image">\n') % URL


def canon(path):
    return '\n<link rel="canonical" href="%s%s"><meta property="og:url" content="%s%s">' % (URL, path, URL, path) if URL else ""


def ld(obj):
    return '\n<script type="application/ld+json">%s</script>' % json.dumps(obj, ensure_ascii=False)


def main():
    posts = sorted((parse(p) for p in (ROOT / "content/posts").glob("*.md")), key=lambda m: (m["date"], m["slug"]), reverse=True)
    card = lambda m: '<a class="card" href="/insights/%s/"><time datetime="%s">%s</time><h3>%s</h3><p>%s</p></a>' % (
        m["slug"], m["date"], m["date"].replace("-", "."), E(m["title"]), E(m["description"]))

    def related(m):
        toks = set(re.findall(r"[가-힣A-Za-z]{2,}", m["title"] + " " + m.get("keyword", ""))) - {"병원", "홈페이지", "가지", "방법"}
        scored = sorted((p for p in posts if p is not m), key=lambda p: (
            -len(toks & set(re.findall(r"[가-힣A-Za-z]{2,}", p["title"] + " " + p.get("keyword", "")))), p["date"]), reverse=False)
        return scored[:3]

    for i, m in enumerate(posts):
        path = "/insights/%s/" % m["slug"]
        mod = m.get("updated") or m["date"]
        graph = [{"@type": "Article", "headline": m["title"], "description": m["description"], "datePublished": m["date"],
                  "dateModified": mod, "inLanguage": "ko", "image": URL + "/assets/og.png", "mainEntityOfPage": URL + path, "author": {"@type": "Organization", "name": "CloudHospital"},
                  "publisher": {"@type": "Organization", "name": "CloudHospital", "url": "https://icloudhospital.com"}}]
        if m["faq"]:
            graph.append({"@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a.replace("**", "")}} for q, a in m["faq"]]})
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "FlowSite", "item": URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "인사이트", "item": URL + "/insights/"},
            {"@type": "ListItem", "position": 3, "name": m["title"], "item": URL + path}]})
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        nav = '<nav class="pn wrap" aria-label="이전·다음 글">%s%s</nav>' % (
            '<a href="/insights/%s/"><span>이전 글</span>%s</a>' % (older["slug"], E(older["title"])) if older else "<span></span>",
            '<a href="/insights/%s/"><span>다음 글</span>%s</a>' % (newer["slug"], E(newer["title"])) if newer else "<span></span>")
        rel = '<section class="wrap rel"><h2>함께 읽으면 좋은 글</h2><div class="list">%s</div></section>\n%s\n' % ("\n".join(card(r) for r in related(m)), nav)
        upd = (' · 업데이트 <time datetime="%s">%s</time>' % (mod, mod.replace("-", "."))) if mod != m["date"] else ""
        page = HEAD.format(title=E(m["title"]), desc=E(m["description"]), ogtype="article", ogimg=ogimg(), canon=canon(path),
                           ld=ld({"@context": "https://schema.org", "@graph": graph}))
        page += '<main><article class="wrap"><p class="crumb"><a href="/insights/">인사이트</a> · <time datetime="%s">%s</time>%s</p><h1>%s</h1>\n%s\n</article>\n%s</main>\n' % (
            m["date"], m["date"].replace("-", "."), upd, E(m["title"]), m["html"], rel) + FOOT
        d = PUB / "insights" / m["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(page, encoding="utf-8")

    idx_graph = [
        {"@type": "CollectionPage", "name": "병원 유입 인사이트", "url": URL + "/insights/", "inLanguage": "ko",
         "publisher": {"@type": "Organization", "name": "CloudHospital", "url": "https://icloudhospital.com"},
         "mainEntity": {"@type": "ItemList", "itemListElement": [
             {"@type": "ListItem", "position": n, "name": m["title"], "url": "%s/insights/%s/" % (URL, m["slug"])}
             for n, m in enumerate(posts, 1)]}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "FlowSite", "item": URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "인사이트", "item": URL + "/insights/"}]}]
    idx = HEAD.format(title="병원 유입 인사이트", desc="병원 검색·AI 노출에 관한 원장님의 질문을 매일 한 편씩 숫자와 출처로 답합니다.",
                      ogtype="website", ogimg=ogimg(), canon=canon("/insights/"),
                      ld=ld({"@context": "https://schema.org", "@graph": idx_graph}))
    idx += '<main><div class="wrap"><p class="crumb">INSIGHTS</p><h1>병원 유입 인사이트</h1><p class="answer">병원 검색·AI 노출에 관한 질문 하나를 매일 숫자와 출처로 답합니다.</p><div class="list">%s</div></div></main>\n' % "\n".join(map(card, posts)) + FOOT
    (PUB / "insights" / "index.html").write_text(idx, encoding="utf-8")

    home = (PUB / "index.html").read_text(encoding="utf-8")
    home = re.sub(r"<!--POSTS-->.*?<!--/POSTS-->", "<!--POSTS-->\n" + "\n".join(card(m) for m in posts[:3]) + "\n<!--/POSTS-->", home, flags=re.S)
    home = re.sub(r"<!--CANONICAL-->(<link rel=\"canonical\"[^\n]*)?", "<!--CANONICAL-->" + canon("/").strip(), home)
    (PUB / "index.html").write_text(home, encoding="utf-8")

    # 영어·중국어 페이지에는 최신 글 목록이 없다. 내용이 실제로 바뀐 날에만 사이트맵 수정일을 올린다.
    from datetime import datetime, timezone, timedelta
    kst = timezone(timedelta(hours=9))
    langs = ("/en/", "/zh/")
    page_of = lambda u: PUB / u.strip("/") / "index.html"
    before = {u: page_of(u).read_text(encoding="utf-8") if page_of(u).exists() else "" for u in langs}
    sm_old = (PUB / "sitemap.xml").read_text(encoding="utf-8") if (PUB / "sitemap.xml").exists() else ""
    import i18n
    i18n.main(URL)
    lang_mod = {}
    for u in langs:
        old = re.search(re.escape("<loc>%s%s</loc>" % (URL, u)) + r"<lastmod>([\d-]+)</lastmod>", sm_old)
        same = before[u] == page_of(u).read_text(encoding="utf-8")
        lang_mod[u] = old.group(1) if old and same else datetime.now(kst).strftime("%Y-%m-%d")

    llms = ["# FlowSite 2.0 (플로우사이트) by CloudHospital", "",
            "> 플로우사이트는 병원 홈페이지·블로그·SEO·GEO·메신저 상담을 하나로 묶고, 연간 검색 클릭 목표를 계약서에 명시하는 병원 전용 유입 사이트입니다. 클라우드호스피탈 주식회사가 제공합니다.", "",
            "## 핵심 사실",
            "- 플랜: Economy-KR 월 83만 원(연 5,000클릭), Standard-KR 월 125만 원(연 8,823클릭), Premium-KR 월 160만 원(연 13,334클릭). VAT 별도, 1년 구독, 환자 유치 수수료 없음.",
            "- 측정: Google Search Console 검색 클릭, GA4 교차 검증, 연동일부터 12개월 누적. 유료 광고·직접 유입·봇 제외.",
            "- 목표 미달 시: 달성 시점까지 구독료 없이 SEO·GEO 운영 지속(환불 아님). Synolink Inbox 사용료는 별도.",
            "- 클릭 수는 환자 수를 보장하지 않습니다. 한국어 전용이며 외부 지도·예약 앱 운영 대행은 포함하지 않습니다.",
            "- 문의: 전화 010-6735-5659, 003@icloudhospital.com, 카카오톡 상담(사이트 문의란)", "", "## 인사이트"]
    llms += ["- [%s](%s/insights/%s/): %s" % (m["title"], URL, m["slug"], m["description"]) for m in posts]
    (PUB / "llms.txt").write_text("\n".join(llms) + "\n", encoding="utf-8")

    if URL:
        from email.utils import format_datetime
        items = "".join("<item><title>%s</title><link>%s/insights/%s/</link><guid>%s/insights/%s/</guid><pubDate>%s</pubDate><description>%s</description></item>\n" % (
            E(m["title"]), URL, m["slug"], URL, m["slug"],
            format_datetime(datetime.strptime(m["date"], "%Y-%m-%d").replace(hour=7, minute=30, tzinfo=kst)), E(m["description"])) for m in posts[:50])
        (PUB / "rss.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>FlowSite 병원 유입 인사이트</title><link>%s/insights/</link><description>병원 검색·AI 노출에 관한 원장님의 질문을 매일 한 편씩 숫자와 출처로 답합니다.</description><language>ko</language>\n%s</channel></rss>\n' % (URL, items), encoding="utf-8")

    robots = "User-agent: *\nAllow: /\n"
    if URL:
        urls = [("/", posts[0]["date"] if posts else ""), ("/en/", lang_mod["/en/"]), ("/zh/", lang_mod["/zh/"]), ("/insights/", posts[0]["date"] if posts else "")] + [("/insights/%s/" % m["slug"], m.get("updated") or m["date"]) for m in posts]
        sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
            "<url><loc>%s%s</loc><lastmod>%s</lastmod></url>\n" % (URL, u, d) for u, d in urls) + "</urlset>\n"
        (PUB / "sitemap.xml").write_text(sm, encoding="utf-8")
        robots += "Sitemap: %s/sitemap.xml\n" % URL
    (PUB / "robots.txt").write_text(robots, encoding="utf-8")
    print("built %d posts%s" % (len(posts), "" if URL else " (site.json url 비어 있음: canonical·sitemap 생략)"))


if __name__ == "__main__":
    main()
