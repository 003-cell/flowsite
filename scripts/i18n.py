#!/usr/bin/env python3
"""public/index.html(한국어 원본) -> public/en/index.html, public/zh/index.html
번역 사전: content/i18n.json  {"한국어 원문(innerHTML)": {"en": "...", "zh": "..."}}
build.py가 마지막에 호출한다. 원본에 새 한국어 문구가 생기면 '미번역'으로 경고만 하고 계속 진행한다."""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
HAN = re.compile("[가-힣]")

HEAD = {
    "en": {
        "lang": "en", "locale": "en_US",
        "title": "FlowSite 2.0 | The website era is over: a clinic traffic site with a contracted search-click target",
        "desc": "FlowSite 2.0 by CloudHospital combines a clinic homepage, SEO, GEO and messenger consultation, and writes an annual search-click target (5,000 to 13,334) into the contract. If the target is missed, operation continues at no subscription fee until it is reached. Korea-market offering, from KRW 830,000 a month.",
        "kw": "FlowSite, clinic website Korea, hospital SEO, GEO, generative engine optimization, AI search optimization, clinic marketing Korea, CloudHospital",
        "ogt": "The website era is over. This is FlowSite.",
        "ogd": "We write the traffic target into the contract and keep operating free of charge until it is reached.",
        "svc": "A clinic-only traffic site for the Korean market that combines homepage, SEO, GEO and messenger consultation and states an annual search-click target in the contract. If the target is missed, operation continues without subscription fee until it is reached.",
        "aud": "Clinic and hospital owners",
        "aria": {"주 메뉴": "Main menu", "플랜 선택": "Choose a plan"},
        "matrix": "Positioning matrix. Vertical axis: whether a traffic target is in the contract. Horizontal axis: ends at delivery versus ongoing operation. FlowSite 2.0 sits where both a traffic promise and ongoing operation are met; typical clinic websites have no promise and end at delivery; blog agencies and search ads operate without a promise.",
        "font": "",
    },
    "zh": {
        "lang": "zh-Hans", "locale": "zh_CN",
        "title": "FlowSite 2.0 | 网站时代已经结束：把搜索点击目标写进合同的医院引流站点",
        "desc": "CloudHospital 的 FlowSite 2.0 将医院官网、SEO、GEO 与即时通讯咨询整合为一体，并把年度搜索点击目标（5,000~13,334 次）写进合同。未达标则免订阅费继续运营直至达标。面向韩国市场，每月 83 万韩元起。",
        "kw": "FlowSite, 韩国医院官网, 医院SEO, GEO, 生成式引擎优化, AI搜索优化, 韩国医院营销, CloudHospital",
        "ogt": "网站时代已经结束。现在是 FlowSite。",
        "ogd": "把流量目标写进合同，未达标则免费运营直至达标。",
        "svc": "面向韩国市场的医院专用引流站点，整合官网、SEO、GEO 与即时通讯咨询，并在合同中写明年度搜索点击目标。未达标则免订阅费继续运营直至达标。",
        "aud": "医院、诊所院长",
        "aria": {"주 메뉴": "主菜单", "플랜 선택": "选择套餐"},
        "matrix": "定位矩阵。纵轴为流量目标是否写入合同，横轴为交付即结束与持续运营。FlowSite 2.0 位于同时满足流量承诺和持续运营的位置；普通医院官网无承诺且交付即结束；博客代运营和搜索广告有运营但无承诺。",
        "font": '"PingFang SC","Microsoft YaHei","Noto Sans SC",',
    },
}

JS = {
    "en": """var U={n:function(v){return Math.round(v).toLocaleString('en-US')},
won:function(m){return 'KRW '+(m/100).toFixed(m>=1000?1:2)+'M'},x:function(v){return v.toFixed(1)+'\\u00d7'}};""",
    "zh": """var U={n:function(v){return Math.round(v).toLocaleString('zh-CN')},
won:function(m){return m>=10000?(Math.round(m/1000)/10)+'\\u4ebf\\u97e9\\u5143':Math.round(m).toLocaleString('zh-CN')+'\\u4e07\\u97e9\\u5143'},x:function(v){return v.toFixed(1)+' \\u500d'}};""",
}
SCRIPT = """<script>
(function(){
  %s
  var P=[{c:5000,f:996},{c:8823,f:1500},{c:13334,f:1920}],p=0;
  var $=function(i){return document.getElementById(i)};
  function run(){
    var cv=+$('cv').value,vr=+$('vr').value,tk=+$('tk').value;
    $('cvo').textContent=cv.toFixed(1)+'%%';$('vro').textContent=vr+'%%';$('tko').textContent=U.won(tk);
    var inq=P[p].c*cv/100,vis=inq*vr/100,rev=vis*tk;
    $('r1').textContent=U.n(inq);$('r2').textContent=U.n(vis);$('r3').textContent=U.won(rev);
    $('r4').textContent=U.x(rev/P[p].f);$('r5').textContent=vis>0?U.won(Math.ceil(P[p].f/vis)):'-';
  }
  ['cv','vr','tk'].forEach(function(i){$(i).addEventListener('input',run)});
  document.querySelectorAll('.seg button').forEach(function(b){b.addEventListener('click',function(){
    p=+b.dataset.p;document.querySelectorAll('.seg button').forEach(function(x){x.setAttribute('aria-pressed',x===b)});run();});});
  run();
})();
</script>"""


def alt_links(url):
    if not url:
        return ""
    return "".join('\n<link rel="alternate" hreflang="%s" href="%s%s">' % (h, url, p)
                   for h, p in (("ko", "/"), ("en", "/en/"), ("zh-Hans", "/zh/"), ("x-default", "/")))


def main(url=""):
    src = (PUB / "index.html").read_text(encoding="utf-8")
    table = json.loads((ROOT / "content/i18n.json").read_text(encoding="utf-8"))
    keys = sorted(table, key=len, reverse=True)
    for lang, h in HEAD.items():
        html = src
        html = re.sub(r'<section id="insights">.*?</section>\s*', "", html, flags=re.S)
        html = html.replace("10 · FAQ", "09 · FAQ").replace("11 · Next Step", "10 · Next Step")
        head, body = html.split("<body>", 1)
        for k, v in h["aria"].items():
            body = body.replace('aria-label="%s"' % k, 'aria-label="%s"' % v)
        for k in keys:
            body = body.replace(k, table[k][lang])
        body = re.sub(r'(class="mxg" role="img" aria-label=")[^"]*"', lambda m: m.group(1) + h["matrix"] + '"', body)
        body = re.sub(r"<script>\s*\(function\(\)\{.*?</script>", lambda m: SCRIPT % JS[lang], body, flags=re.S)
        head = head.replace('<html lang="ko">', '<html lang="%s">' % h["lang"])
        head = re.sub(r"<title>.*?</title>", "<title>%s</title>" % h["title"], head, flags=re.S)
        for name, val in (("description", h["desc"]), ("keywords", h["kw"])):
            head = re.sub(r'<meta name="%s" content="[^"]*">' % name, '<meta name="%s" content="%s">' % (name, val), head)
        for prop, val in (("og:title", h["ogt"]), ("og:description", h["ogd"]), ("og:locale", h["locale"])):
            head = re.sub(r'<meta property="%s" content="[^"]*">' % prop, '<meta property="%s" content="%s">' % (prop, val), head)
        ld = {"@context": "https://schema.org", "@type": "Service", "name": "FlowSite 2.0", "inLanguage": h["lang"],
              "description": h["svc"], "areaServed": "KR", "audience": {"@type": "Audience", "audienceType": h["aud"]},
              "provider": {"@type": "Organization", "name": "CloudHospital", "url": "https://icloudhospital.com"},
              "offers": [{"@type": "Offer", "name": n, "price": p, "priceCurrency": "KRW"} for n, p in
                         (("Economy-KR", "830000"), ("Standard-KR", "1250000"), ("Premium-KR", "1600000"))]}
        head = re.sub(r'<script type="application/ld\+json">.*?</script>',
                      lambda m: '<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False), head, flags=re.S)
        canon = ('<link rel="canonical" href="%s/%s/"><meta property="og:url" content="%s/%s/">' % (url, lang, url, lang)) if url else ""
        head = re.sub(r"<!--CANONICAL-->[^\n]*", lambda m: "<!--CANONICAL-->" + canon + alt_links(url), head)
        if h["font"]:
            head = head.replace('body{font-family:"Pretendard Variable",Pretendard,', 'body{font-family:"Pretendard Variable",Pretendard,' + h["font"])
        out = head + "<body>" + body
        left = sorted(set(re.findall(r">([^<>]*[가-힣][^<>]*)<", out)))
        if left:
            print("[i18n:%s] 미번역 %d건: %s" % (lang, len(left), " | ".join(s.strip()[:30] for s in left[:8])))
        d = PUB / lang
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(out, encoding="utf-8")
    # 한국어 원본에도 hreflang
    if url:
        ko = re.sub(r"(<!--CANONICAL-->[^\n]*)", lambda m: re.sub(r'\n?<link rel="alternate"[^>]*>', "", m.group(1)) + alt_links(url).replace("\n", ""), src, count=1)
        (PUB / "index.html").write_text(ko, encoding="utf-8")
    print("i18n: en, zh 생성")


if __name__ == "__main__":
    main(json.loads((ROOT / "site.json").read_text(encoding="utf-8")).get("url", "").rstrip("/"))
