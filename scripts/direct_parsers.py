"""firecrawl 없이 받은 화면(HTML)에서 행사 목록을 직접 뽑는 읽기 코드 (크레딧 0).

각 함수는 (html, 목록주소) -> firecrawl 추출 결과와 같은 모양의 dict 목록을 돌려준다.
(title, start_date, end_date, location, detail_url, kind, host, fee ...)
0건이 나오면 collect.py가 firecrawl로 되돌아가므로, 화면 모양이 바뀌어도 수집은 끊기지 않는다.
"""
import html as htmllib
import re
import urllib.parse


def _t(s):
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", htmllib.unescape(s)).strip()


def _dates(s):
    return re.findall(r"20\d{2}[-./]\s*\d{1,2}[-./]\s*\d{1,2}", s)


def _item(title, dates, place="", url="", kind="", host=""):
    return {"title": title, "start_date": dates[0] if dates else "",
            "end_date": dates[-1] if dates else "", "registration_deadline": "",
            "location": place, "online": "", "host": host, "fee": "",
            "detail_url": url, "kind": kind}


def etnews(h, base):
    out = []
    for li in re.findall(r"(?s)<li>(.*?)</li>", h):
        m = re.search(r'<span class="date">(.*?)</span>.*?<strong><a href="([^"]+)"[^>]*>(.*?)</a>', li, re.S)
        if not m:
            continue
        cat = re.search(r'<span class="category">(.*?)</span>', li, re.S)
        out.append(_item(_t(m.group(3)), _dates(m.group(1)), "", urllib.parse.urljoin(base, m.group(2)),
                         _t(cat.group(1)) if cat else ""))
    return out


def kiot(h, base):
    out = []
    for tr in re.findall(r"(?s)<tr onclick=\"window\.location\.href='([^']+)'\"[^>]*>(.*?)</tr>", h):
        href, body = tr
        tds = re.findall(r"(?s)<td[^>]*>(.*?)</td>", body)
        if len(tds) < 4:
            continue
        out.append(_item(_t(tds[1]), _dates(_t(tds[2])), _t(tds[3]),
                         urllib.parse.urljoin(base, htmllib.unescape(href))))
    return out


def ksme(h, base):
    out = []
    for tr in re.findall(r'(?s)<tr bgcolor="#FFFFFF" class="basic">(.*?)</tr>', h):
        a = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', tr, re.S)
        d = re.search(r'<div class="style3">(.*?)</div>', tr, re.S)
        if not (a and d):
            continue
        tds = re.findall(r"(?s)<td[^>]*>(.*?)</td>", tr)
        place = _t(re.sub(r"(?s)<!--.*?-->", "", tds[2])) if len(tds) > 2 else ""
        out.append(_item(_t(a.group(2)), _dates(d.group(1)), place,
                         urllib.parse.urljoin(base, htmllib.unescape(a.group(1)))))
    return out


def ksae_schedule(h, base):
    out = []
    for tr in re.findall(r"(?s)<tr id=\"\d+\">(.*?)</tr>", h):
        tds = re.findall(r"(?s)<td[^>]*>(.*?)</td>", tr)
        if len(tds) < 3 or not _t(tds[0]):
            continue
        a = re.search(r'<a href="([^"]+)"', tds[0])  # 링크 없는 행도 있다(닫는 태그만 있음)
        out.append(_item(_t(tds[0]), _dates(_t(tds[1])), _t(tds[2]),
                         urllib.parse.urljoin(base, a.group(1)) if a else base))
    return out


def korcham(h, base):
    out = []
    for tr in re.findall(r"(?s)<tr>(.*?)</tr>", h):
        a = re.search(r'<td class="tl"><a href="([^"]+)"[^>]*>(.*?)</a>', tr, re.S)
        d = re.search(r'<p class="date">(.*?)</p>', tr, re.S)
        if not (a and d):
            continue
        link = re.search(r"'(https?://[^']+)'", a.group(1))
        out.append(_item(_t(a.group(2)), _dates(_t(d.group(1))), "",
                         link.group(1) if link else base, host="대한상공회의소"))
    return out


def coex(h, base):
    out, seen = [], set()
    for blk in re.findall(r"(?s)<div class='BlogEventItem'>(.*?)</a>", h):
        link = re.search(r"href='([^']+)'", blk)
        tit = re.search(r"<h4 class='BlogEventItemCont-tit'>(.*?)</h4>", blk, re.S)
        dt = re.search(r"<div class='BlogEventItemCont-date'>(.*?)</div>", blk, re.S)
        if not (tit and dt):
            continue
        hall = re.search(r"<div class='BlogEventItemCont-hall'>(.*?)</div>", blk, re.S)
        cate = re.search(r"<p class='BlogEventItemCont-cate[^']*'>(.*?)</p>", blk, re.S)
        title, dates = _t(tit.group(1)), _dates(_t(dt.group(1)))
        if (title, dates[:1] and dates[0]) in seen:  # 목록형·달력형이 같은 행사를 두 번 보여준다
            continue
        seen.add((title, dates[:1] and dates[0]))
        url = htmllib.unescape(link.group(1)).split("?")[0] if link else base
        out.append(_item(title, dates, ("코엑스 " + _t(hall.group(1))).strip() if hall else "코엑스", url,
                         _t(cate.group(1)) if cate else "", host="코엑스"))
    return out


def exco(h, base):
    out = []
    for tr in re.findall(r"(?s)<tr>(.*?)</tr>", h):
        tds = re.findall(r"(?s)<td[^>]*>(.*?)</td>", tr)
        if len(tds) < 6 or not _t(tds[2]):
            continue
        out.append(_item(_t(tds[2]), _dates(_t(tds[5])), "엑스코", base, _t(tds[1]),
                         host=_t(tds[3]) or "엑스코"))
    return out



def ceco(h, base):
    """창원컨벤션센터 행사안내 카드 목록 (제목·기간·전시장·분류가 카드 안에 있다)."""
    out = []
    for li in re.findall(r"(?s)<li class=\"gall_li[^\"]*\">(.*?)</li>", h):
        a = re.search(r'<a href="([^"]+)"', li)
        t = re.search(r'<div class="bo_tit">(.*?)</div>', li, re.S)
        d = re.search(r'<div class="gall_ev_date">(.*?)</div>', li, re.S)
        if not (a and t and d):
            continue
        place = re.search(r'<div class="gall_place">(.*?)</div>', li, re.S)
        cate = re.search(r'<span class="evct\d bo_cate_link">(.*?)</span>', li, re.S)
        out.append(_item(_t(t.group(1)), _dates(_t(d.group(1))), "창원컨벤션센터 " + (_t(place.group(1)) if place else "").strip(),
                         urllib.parse.urljoin(base, htmllib.unescape(a.group(1))), _t(cate.group(1)) if cate else ""))
    return out


def kaica_calendar(h, base):
    """KAICA 행사일정은 달력이 자바스크립트로 그려져서 화면에는 행사가 없다. 달력이 부르는 주소를 직접 불러 JSON으로 받는다."""
    import json
    import urllib.request
    from datetime import date, timedelta
    today = date.today()
    body = urllib.parse.urlencode({
        "bo_table": "schedule", "sca": "", "timeZone": "KST",
        "start": today.isoformat() + "T00:00:00+09:00",
        "end": (today + timedelta(days=150)).isoformat() + "T00:00:00+09:00"}).encode()
    req = urllib.request.Request(
        "https://www.kaica.or.kr/theme/kaica/skin/board/calendar/get-events.php?bo_table=schedule&sca=",
        data=body, headers={"User-Agent": "Mozilla/5.0"})
    rows = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8")).get("rows", [])
    out = []
    for r in rows:
        title = re.sub(r"^\[KAICA\]\s*", "", r.get("title", "")).strip()
        s, e = (r.get("start") or "")[:10], (r.get("end") or "")[:10]
        if title and s:
            out.append(_item(title, [s, e or s], "자동차산업회관", r.get("url") or "https://www.kaica.or.kr/schedule", "세미나", "한국자동차산업협동조합"))
    return out


DIRECT_PARSERS = {
    "코엑스": coex,
    "엑스코": exco,
    "전자신문": etnews,
    "KIoT": kiot,
    "대한기계학회": ksme,
    "KSAE 연간일정": ksae_schedule,
    "대한상공회의소": korcham,
    "CECO 창원컨벤션센터": ceco,
    "KAICA 행사일정": kaica_calendar,
}
