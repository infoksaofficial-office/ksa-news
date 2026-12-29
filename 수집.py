# -*- coding: utf-8 -*-
"""1인가구 소식 후보 수집기 (1단계). 게시하지 않는다. 결과 폴더에 후보 목록만 쓴다.
실행: python -X utf8 수집.py          추가 설치 없음(표준 라이브러리만 사용)"""
import datetime as dt, html, http.cookiejar, json, os, re, sys, time, traceback
import urllib.parse as up, urllib.request as ur
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, '결과')
UA = 'Mozilla/5.0 (compatible; PublicNoticeReader/1.0)'   # 자동 수집기임을 밝힌다
ONE = re.compile(r'1\s*인\s*가\s*구|일인\s*가구')
COND = re.compile(r'회원|(?<!주민)등록|재료비|유료|보증금|예치금|노쇼|자부담|본인\s*부담|대\s*상\s*[:：자]|자격|요건|제한|우선|필수|증빙|거주')
MAXDAYS = 90

# ---------- 공통 ----------
def clean(s):
    s = re.sub(r'<!--.*?-->|<(script|style)\b.*?</\1>', ' ', s or '', flags=re.S | re.I)
    s = re.sub(r'</?[a-zA-Z][^<>]*>', ' ', s)
    return re.sub(r'\s+', ' ', html.unescape(s).replace('\u200b', '')).strip()
def lines(s):
    s = re.sub(r'<!--.*?-->|<(script|style)\b.*?</\1>', ' ', s or '', flags=re.S | re.I)
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r'<(br|/p|/div|/li|/tr|/h\d)\b[^>]*>', '\n', s, flags=re.I)
    return [x for x in (clean(l) for l in s.split('\n')) if x]
def day(s):
    m = re.search(r'(20\d\d)[.\-/](\d{1,2})[.\-/](\d{1,2})', s or '')
    if not m: return ''
    try: return dt.date(int(m[1]), int(m[2]), int(m[3])).isoformat()
    except ValueError: return ''
def period(s):
    p = re.split(r'~', s or '')
    return (day(p[0]), day(p[1])) if len(p) == 2 else (day(s), '')
def item(src, no, **k):
    d = dict(출처=src, 번호=str(no), 유형='', 지역='', 제목='', 기관='', 접수시작='', 접수마감='', 진행시작='', 진행끝='',
             대상='', 비용='', 장소='', 문의='', 원문='', 게시일='', 조건=[], 대기사유=[])
    d.update(k); return d

def allowed(robots, path):
    """수집 규칙 파일 해석: 모든 로봇(*) 묶음에서 가장 긴 규칙이 이긴다. 길이가 같으면 허용."""
    groups, agents, rules, in_rules = [], [], [], False
    for l in robots.splitlines():
        l = l.split('#')[0].strip()
        if ':' not in l: continue
        k, v = [x.strip() for x in l.split(':', 1)]; k = k.lower()
        if k == 'user-agent':
            if in_rules: groups.append((agents, rules)); agents, rules, in_rules = [], [], False
            agents.append(v)
        elif k in ('allow', 'disallow'):
            in_rules = True
            if v: rules.append((k == 'allow', v))
    groups.append((agents, rules)); best = (-1, True)
    for a, rs in groups:
        if '*' not in a: continue
        for ok, v in rs:
            pat = re.escape(v).replace(r'\*', '.*')
            pat = pat[:-2] + '$' if pat.endswith(r'\$') else pat
            if re.match(pat, path): best = max(best, (len(v), ok))
    return best[1]

WAIT = int(os.environ.get('WAIT', '30'))                       # 깃허브에서는 짧게 기다린다. 못 읽은 곳은 사무국 컴퓨터 기록이 메운다
class Web:
    def __init__(s, gap=1.0):
        s.gap, s.last, s.rob = gap, 0, {}
        s.op = ur.build_opener(ur.HTTPCookieProcessor(http.cookiejar.CookieJar())); s.op.addheaders = [('User-Agent', UA)]
    def raw(s, url, data=None, head=None):
        for n in (1, 2, 3):
            time.sleep(max(0, s.gap - (time.time() - s.last))); s.last = time.time()
            try:
                body = data if isinstance(data, bytes) else up.urlencode(data).encode() if data is not None else None
                with s.op.open(ur.Request(url, body, head or {}), timeout=WAIT) as r: return r.read().decode('utf-8', 'replace')
            except Exception as e:
                if getattr(e, 'code', 0) in (400, 401, 403, 404) or n >= (3 if WAIT == 30 else 2): raise
                time.sleep(5 * n)
    def get(s, url, data=None, head=None):
        u = up.urlsplit(url); root = f'{u.scheme}://{u.netloc}'
        if root not in s.rob:
            try: s.rob[root] = s.raw(root + '/robots.txt')
            except Exception as e:
                if getattr(e, 'code', 0) not in (400, 404): raise   # 규칙 파일이 없는 곳은 표준(RFC 9309)대로 허용으로 본다
                s.rob[root] = ''
        path = u.path + ('?' + u.query if u.query else '')
        if not allowed(s.rob[root], path): raise RuntimeError(f'수집 규칙이 막은 주소: {path}')
        return s.raw(url, data, head)

# ---------- 서울 ----------
SE = 'https://1in.seoul.go.kr/front/partcptn/'
def seoul_list(h):
    out = {}
    for b in re.split(r"(?=<a href=\"javascript:partcptnView\(')", h)[1:]:
        no = re.match(r".*?partcptnView\('([0-9a-f]+)'", b, re.S)[1]
        t = re.search(r'<strong>(.*?)</strong>', b, re.S); d = re.search(r'class="date">(.*?)</span>', b, re.S)
        g = re.search(r'badge-white">(.*?)</i>', b, re.S)
        a, z = period(clean(d[1]) if d else '')
        out[no] = item('서울 1인가구 포털', no, 유형='행사·강좌', 지역='서울 ' + clean(g[1]) if g else '서울', 제목=clean(t[1]) if t else '',
                       접수시작=a, 접수마감=z, 원문=SE + 'partcptnView.do?partcptn_id=' + no)
    return list(out.values())
def seoul_detail(it, h):
    F = {clean(a): clean(re.sub(r'<a\b.*?</a>', '', b, flags=re.S)) for a, b in re.findall(r'<dt>(.*?)</dt>\s*<dd>(.*?)</dd>', h, re.S)}
    if '접수기간' not in F: raise ValueError('상세 화면에서 접수기간 칸을 찾지 못함')
    was = (it['접수시작'], it['접수마감'])
    it['접수시작'], it['접수마감'] = period(F['접수기간'])
    if any(was) and was != (it['접수시작'], it['접수마감']): it['대기사유'].append(f'날짜 확인 필요: 목록은 {was[0]} ~ {was[1]}, 상세는 다름')
    it['진행시작'], it['진행끝'] = period(F.get('진행기간', ''))
    it.update(기관=F.get('기관명', ''), 비용=F.get('참가비', ''), 대상=F.get('참여대상', ''), 문의=F.get('진행문의', ''),
              장소=F.get('진행장소', '') or F.get('진행방법', ''))
    m = re.search(r'<div class="article-body">(.*?)(?:</article>|첨부파일 목록)', h, re.S)
    body = lines(m[1]) if m else []
    it['조건'] = [l for l in body if COND.search(l)]
    if sum(map(len, body)) < 30: it['대기사유'].append('본문이 그림뿐이라 조건을 읽지 못함')
    return it
def seoul(w, today):
    p = w.get(SE + 'partcptnListPage.do'); tok = re.search(r'name="CSRF_TOKEN" value="([^"]+)"', p)[1]; got = {}
    for st in ('ING', 'YET'):
        for n in range(1, 15):
            h = w.get(SE + 'partcptnList.do', {'CSRF_TOKEN': tok, 'miv_pageNo': n, 'p_stts': st, 'btn_search_yn': 'Y' if n == 1 else 'N'},
                      {'X-Requested-With': 'XMLHttpRequest', 'Referer': SE + 'partcptnListPage.do'})
            new = [x for x in seoul_list(h) if x['번호'] not in got]
            if not new: break
            got.update({x['번호']: x for x in new})
    for x in got.values():
        try: seoul_detail(x, w.get(x['원문']))
        except Exception as e: x['대기사유'].append(f'상세 화면을 읽지 못함({e})')
    return list(got.values())

# ---------- 경기 ----------
GG = 'https://www.gg.go.kr/1ingg/bbs/'
def gg_list(j):
    out = []
    for r in j.get('resultList') or []:
        body = lines(r.get('REMARK')); txt = '\n'.join(body)
        x = item('경기도 1인가구 포털', r['B_IDX'], 유형='행사·강좌', 지역='경기 ' + (r.get('WRITER') or ''), 제목=clean(r.get('SUBJECT')), 기관=r.get('WRITER') or '',
                 문의=clean(r.get('ADD_COLUMN07')), 게시일=day(r.get('WRITE_DATE2')), 상태=r.get('ADD_COLUMN09') or '',
                 원문=GG + f"boardView.do?bsIdx=873&bIdx={r['B_IDX']}&page=1&menuId=4112&bcIdx=0")
        x['조건'] = [l for l in body if COND.search(l)]
        for k, pat in (('대상', r'대\s*상\s*[:：]\s*(.+)'), ('장소', r'장\s*소\s*[:：]\s*(.+)'), ('비용', r'(?:참가비|비\s*용)\s*[:：]\s*(.+)')):
            m = re.search(pat, txt); x[k] = m[1].strip()[:150] if m else ''
        out.append(x)
    return out
def gg(w, today):
    w.get(GG + 'board.do?bsIdx=873&menuId=4112'); out = []
    for n in range(1, 9):
        rows = gg_list(json.loads(w.get(GG + 'ajax/boardList.do', dict(menuId=4112, bsIdx=873, page=n, bcIdx=0, searchCondition='TITLE', searchKeyword='', categoryAllYn='Y'), {'X-Requested-With': 'XMLHttpRequest'})))
        out += rows
        if not rows or min(x['게시일'] for x in rows) < (today - dt.timedelta(60)).isoformat(): break
    return [x for x in out if '마감' not in x['상태'] and x['게시일'] >= (today - dt.timedelta(60)).isoformat()]

# ---------- 전국 가족센터 ----------
FN = 'https://www.familynet.or.kr/web/lay1/program/S1T304C450/recruitReceipt/list.do'
def fam_list(h):
    out = []
    for b in re.split(r'<li class="clearfix">', h)[1:]:
        m = re.search(r"showProgramView\w*\('(\d+)'[^>]*>(.*?)</a>", b, re.S)
        if not m: continue
        f = {clean(a): clean(re.sub(r'<a\b.*?</a>', '', v, flags=re.S)) for a, v in re.findall(r'<b>(.*?)</b>(.*?)</p>', b, re.S)}
        loc = re.search(r'<div class="loc">(.*?)</div>', b, re.S); a, z = period(f.get('접수기간', '')); s, e = period(f.get('행사기간', ''))
        out.append(item('전국 가족센터', m[1], 유형='행사·강좌', 지역=clean(loc[1]).replace(' > ', ' ') if loc else '', 제목=clean(m[2]),
                        접수시작=a, 접수마감=z, 진행시작=s, 진행끝=e, 장소=f.get('진행장소', ''), 원문=FN + '?keyword=' + up.quote('1인가구'),
                        ))
    return out
FD = 'https://www.familynet.or.kr/recruitReceipt/getView.do'; FMAX = 40   # 요청 사이 10초라 한 번에 40건까지만 상세를 읽는다
def fam_detail(it, v):
    a, z = period(v.get('reception_date_time') or ''); g = ' '.join(str(v.get(k) or '') for k in ('program_conts', 'program_detail', 'program_guide_conts'))
    if v.get('title') and clean(v['title']) != it['제목']: it['대기사유'].append('목록과 상세의 제목이 다름')
    if (a, z) != (it['접수시작'], it['접수마감']): it['대기사유'].append(f"날짜 확인 필요: 목록은 {it['접수시작']} ~ {it['접수마감']}, 상세는 {a} ~ {z}")
    it['대상'] = clean(v.get('participation_target') or '')[:300]
    if v.get('area_detail_nm'): it['기관'] = (v['area_detail_nm'] + ' ' + (v.get('center_type_nm') or '')).strip()
    it['조건'] = list(dict.fromkeys(l for l in lines(g) if COND.search(l)))[:12]
    it['대기사유'].append('원문에 비용 칸이 없음')
    return it
def fam(w, today):
    got = {}
    for n in range(1, 13):
        new = [x for x in fam_list(w.get(f'{FN}?keyword={up.quote("1인가구")}&cpage={n}')) if x['번호'] not in got]
        if not new: break
        got.update({x['번호']: x for x in new})
    h = w.get(f'{FN}?keyword={up.quote("1인가구")}') if got else ''; t = re.search(r'name="_csrf" (?:value|content)="([^"]+)"', h)
    for n, x in enumerate(sorted(got.values(), key=lambda x: -int(x['번호']))):
        if n >= FMAX or not t: x['대기사유'].append('상세를 읽지 않음'); continue
        try: fam_detail(x, json.loads(w.get(FD, json.dumps({'seq': x['번호']}).encode(), {'Content-Type': 'application/json', 'X-Requested-With': 'XMLHttpRequest', 'X-CSRF-TOKEN': t[1], 'Referer': FN}))['view'])
        except Exception as e: x['대기사유'].append(f'상세를 읽지 못함({type(e).__name__})')
    return list(got.values())

# ---------- LH ----------
LH = 'https://apply.lh.or.kr/lhapply/apply/wt/wrtanc/'
def lh_list(h):
    out = []
    for r in re.findall(r'<tr>.*?</tr>', h, re.S):
        d = [clean(x) for x in re.findall(r'<td.*?</td>', r, re.S)]
        a = re.search(r'data-id1="(\d+)" data-id2="(\d+)" data-id3="(\d+)" data-id4="(\d+)" class="wrtancInfoBtn"', r)
        if not a or len(d) < 8: continue
        t = re.sub(r'\s*\d+일전$', '', d[2])
        out.append(item('LH 청약플러스', a[1], 유형='주거', 지역=d[3], 제목=t, 기관='한국토지주택공사(LH)', 게시일=day(d[5]), 접수마감=day(d[6]),
                        원문=f'{LH}selectWrtancInfo.do?panId={a[1]}&ccrCnntSysDsCd={a[2]}&uppAisTpCd={a[3]}&aisTpCd={a[4]}&mi=1026'))
    return out
def lh_detail(it, h):
    x = clean(h); m = re.search(r'공급일정(.*?)(?:임대기간|접수처정보|신청자격)', x); s = m[1] if m else ''
    it['문의'] = '1600-1004' if '1600-1004' in x else ''
    for name, a, z in re.findall(r'(서류접수기간|접수기간) : (20[\d.]+) ~ (20[\d.]+)', s):
        a, z = day(a), day(z)
        if name == '접수기간': it['접수시작'], it['접수마감'] = a, z or it['접수마감']
        if a and z and (dt.date.fromisoformat(z) - dt.date.fromisoformat(a)).days > MAXDAYS: it['대기사유'].append(f'날짜 확인 필요: {name} {a} ~ {z}')
    m = re.search(r'공통신청자격 (.*?)(?: \* | 1순위)', x); it['대상'] = m[1][:300] if m else ''
    m = re.search(r'임대조건 (.*?)(?:신청자격|기타사항|\(자세한)', x); it['비용'] = m[1][:150].strip() if m else ''
    it['장소'] = it['지역']
    if not it['대상']: it['대기사유'].append('신청 자격이 첨부 공고문에만 있음')
    return it
def lh(w, today):
    rows = lh_list(w.get(LH + 'selectWrtancList.do?mi=1026'))
    if len(rows) >= 50: raise RuntimeError('LH 목록이 50건에 닿음. 다음 쪽 읽기를 넣어야 함')
    rows = [x for x in rows if not re.search('신혼|신생아|다자녀', x['제목'])]
    for x in rows:
        try: lh_detail(x, w.get(x['원문']))
        except Exception as e: x['대기사유'].append(f'상세 화면을 읽지 못함({e})')
    return rows

# ---------- 정책브리핑 ----------
KR = 'https://www.korea.kr/briefing/'
def kr_list(h):
    out = []
    for no, b in re.findall(r'<a href="/briefing/pressReleaseView\.do\?newsId=(\d+)[^"]*">(.*?)</a>', h, re.S):
        g = lambda c: (lambda m: html.unescape(re.sub(r'<[^>]+>', '', m[1])) if m else '')(re.search(c, b, re.S))
        t, lead = clean(g(r'<strong>(.*?)</strong>')), clean(g(r'<span class="lead">(.*?)</span>\s*<span class="source"'))
        s = re.search(r'class="source">\s*<span>(.*?)</span>\s*<span>(.*?)</span>', b, re.S)
        if t and s and ONE.search(t + ' ' + lead):
            out.append(item('정책브리핑', no, 유형='정책·통계', 지역='전국', 제목=t, 기관=clean(s[2]), 게시일=day(s[1]), 요약=lead[:300],
                            원문=KR + 'pressReleaseView.do?newsId=' + no, 대기사유=['보도자료는 사람이 본문을 읽고 정함']))
    return out
def kr(w, today):
    got = {}
    for n in range(1, 8):
        h = w.get(f'{KR}pressReleaseList.do?startDate={today - dt.timedelta(7)}&endDate={today}&srchWord={up.quote("1인가구")}&pageIndex={n}')
        ids = set(re.findall(r'pressReleaseView\.do\?newsId=(\d+)', h)); new = [x for x in kr_list(h) if x['번호'] not in got]
        if n > 1 and ids <= seen: break
        seen = ids if n == 1 else seen | ids
        got.update({x['번호']: x for x in new})
    return list(got.values())

# ---------- 판정 ----------
NOAPPLY = ('정책·통계', '연구·행사')   # 신청을 받는 글이 아니다
NEED = ('제목', '기관', '접수시작', '접수마감', '대상', '비용', '장소', '문의', '원문')
def judge(x, today, posted=''):
    t = today.isoformat(); why = list(x['대기사유']); D = dt.date.fromisoformat
    if x['유형'] not in NOAPPLY:
        miss = [k for k in NEED if not x[k]]
        if miss: why.append('빈 칸: ' + ', '.join(miss))
        a, z = x['접수시작'], x['접수마감']
        if a and z and a > z: why.append(f'날짜 확인 필요: 접수 시작 {a}이 마감 {z}보다 늦음')
        if a and z and (D(z) - D(a)).days > MAXDAYS: why.append(f'접수 기간이 {MAXDAYS}일을 넘음(연중 모집인지 확인)')
        if x['진행끝'] and z and z > x['진행끝']: why.append(f'날짜 확인 필요: 접수 마감 {z}이 행사 끝 {x["진행끝"]}보다 늦음')
        if x['출처'] != '서울 1인가구 포털' and not ONE.search(x['제목'] + x['대상']): why.append('1인가구 대상인지 확인 필요')
    x['이미게시'] = bool(posted) and re.search(r'(?<![0-9a-f])' + re.escape(x['번호']) + r'(?![0-9a-f])', posted) is not None
    z = x['접수마감']
    x['접수상태'] = '' if x['유형'] in NOAPPLY else '마감' if z and z < t else '접수 예정' if x['접수시작'] > t else '오늘 마감' if z == t else '접수 중'
    x['대기사유'] = list(dict.fromkeys(why))
    x['판정'] = '제외(이미 게시)' if x['이미게시'] else '제외(마감)' if x['접수상태'] == '마감' else '승인 대기' if why else '자동 가능'
    return x
def similar(items):
    """출처가 다르고 제목·마감일이 같은 소식을 표시한다. 합치지는 않는다."""
    k = {}
    for x in items: k.setdefault((re.sub(r'\W|_', '', re.sub(r'\[.*?\]', '', x['제목'])), x['접수마감'], x['지역'][:2]), []).append(x)
    for g in k.values():
        if len(g) > 1 and g[0]['접수마감']:
            for x in g:
                x['대기사유'].append('제목과 마감일이 같은 글이 ' + str(len(g)) + '건 있음')
                if x['판정'] == '자동 가능': x['판정'] = '승인 대기'
    return items

WATCH = ('제목', '접수시작', '접수마감', '진행시작', '진행끝', '대상', '비용', '장소', '문의', '조건')
def merge(old, items, ok, now):
    """지난 기록과 견줘 새 소식·바뀐 소식·사라진 소식을 가린다. 읽기에 실패한 출처는 사라짐으로 보지 않는다."""
    cur = {}; first = (dt.date.fromisoformat(now[:10]) - dt.timedelta(6)).isoformat() if re.match(r'\d{4}-', now) else ''
    for x in items:
        k = x['출처'] + ':' + x['번호']; o = old.get(k); x['처음봄'] = o['처음봄'] if o else now
        x['새소식'] = o is None and (bool(old) or (x['게시일'] or x['접수시작']) >= first)   # 첫 실행은 최근 7일만 새 소식으로 본다
        x['바뀜'] = [f'{f}: {o.get(f)} → {x[f]}' for f in WATCH if o and o.get(f) != x[f]]
        x['새소식날'] = now if x['새소식'] else (o or {}).get('새소식날', '')
        x['사라짐'] = ''; x['확인'] = now; cur[k] = x
    for k, o in old.items():
        if k in cur: continue
        o = dict(o, 새소식=False, 바뀜=[])
        if o['출처'] in ok and not o.get('사라짐') and not (now[:2] == '20' and o['접수마감'] and o['접수마감'] <= now[:10]): o['사라짐'] = now   # 마감일이 되어 목록에서 빠진 글은 사라짐이 아니다
        cur[k] = o
    return cur

# ---------- 목록 화면 ----------
CSS = '''body{font-family:Pretendard,"Malgun Gothic",sans-serif;color:#1c2526;line-height:1.55;max-width:1080px;margin:0 auto;padding:18px;word-break:keep-all;overflow-wrap:anywhere}h1{font-size:24px;margin:0}h2{font-size:18px;border-bottom:2px solid #0f6b66;margin-top:26px}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #c5d0cf;padding:6px 8px;text-align:left;vertical-align:top}th{background:#e8f1f0}.n{color:#54615f;font-size:14px}.w{background:#fdf0e2;border-left:4px solid #b85c00;padding:8px 12px}.c{background:#fff7dc}td:nth-child(1){min-width:92px}td:nth-child(2){min-width:240px}td:nth-child(3){min-width:104px}td:nth-child(5){min-width:170px}a{color:#0b5f8a}@media(max-width:640px){table{display:block;overflow-x:auto}}'''
def page(cur, health, now, today):
    E = html.escape; L = list(cur.values()); live = [x for x in L if not x['사라짐'] and not x['판정'].startswith('제외')]
    def row(x):
        lim = 99 if x['판정'] == '자동 가능' else 4
        c = ''.join(f'<div class="c">조건 원문: {E(l[:220])}</div>' for l in x['조건'][:lim]) + (f'<div class="c">조건 문장이 {len(x["조건"])-lim}개 더 있음</div>' if len(x['조건']) > lim else '')
        w = ''.join(f'<div>· {E(l)}</div>' for l in x['대기사유']); b = ''.join(f'<div class="c">바뀜 {E(l[:200])}</div>' for l in x['바뀜'])
        when = f"{x['접수시작'] or '시작일 적혀 있지 않음'} ~<br>{x['접수마감'] or '마감일 적혀 있지 않음'}" if x['유형'] not in NOAPPLY else (x['게시일'] or '날짜 적혀 있지 않음') + ' 게시'
        return (f"<tr><td>{E(x['유형'])}<br>{E(x['지역'])}</td><td><a href=\"{E(x['원문'])}\">{E(x['제목'])}</a><div class=\"n\">{E(x['출처'])}{' · ' + E(x['기관']) if x['기관'] else ''}</div>{c}{b}<div class=\"n\">처음 본 때 {x['처음봄']}</div></td>"
                f"<td>{when}<br><b>{x['접수상태']}</b></td><td>{E(x['대상'][:200]) or '대상: 적혀 있지 않음'}<div class=\"n\">비용: {E(x['비용'][:90]) or '적혀 있지 않음'}</div></td><td>{w}</td></tr>")
    def tb(rows):
        rows = sorted(rows, key=lambda x: (x['접수마감'] or '9999', x['제목']))
        return '<table><tr><th>유형·지역</th><th>소식</th><th>접수</th><th>대상·비용</th><th>확인할 것</th></tr>' + ''.join(map(row, rows)) + '</table>' if rows else '<p>없음</p>'
    since = (today - dt.timedelta(2)).isoformat(); fresh = lambda x: x.get('새소식날', '') >= since   # 처음 본 날부터 3일 동안 새 소식으로 보인다
    new = [x for x in live if fresh(x)]; au = [x for x in new if x['판정'] == '자동 가능']; wt = [x for x in new if x['판정'] == '승인 대기']
    rest = [x for x in live if not fresh(x)]; chg = [x for x in live if x['바뀜']]; gone = [x for x in L if x['사라짐'] == now and x['접수상태'] != '마감' and x['접수마감'] >= today.isoformat()]
    bad = [h for h in health if h['상태'] != '정상']
    H = [f'<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>1인가구 소식 후보 목록</title><style>{CSS}</style>',
         f'<h1>1인가구 소식 후보 목록</h1><p class="n">{now} 수집 · 시험 운영 · 게시하지 않음</p>']
    if bad: H.append('<div class="w"><b>확인 필요:</b> ' + ' / '.join(E(f"{h['출처']}: {h['설명']}") for h in bad) + '</div>')
    H.append(f'<p>최근 3일 새 소식 <b>{len(new)}건</b> (자동 가능 {len(au)}건, 승인 대기 {len(wt)}건) · 바뀐 소식 {len(chg)}건 · 원문이 사라진 소식 {len(gone)}건 · 접수 중인 기존 소식 {len(rest)}건</p>')
    H += [f'<h2>새 소식: 자동 가능 {len(au)}건</h2><p class="n">필수 칸이 모두 찼습니다. 조건 원문이 있으면 게시할 때 그대로 붙입니다.</p>', tb(au), f'<h2>새 소식: 승인 대기 {len(wt)}건</h2>', tb(wt)]
    if chg: H += [f'<h2>바뀐 소식 {len(chg)}건</h2>', tb(chg)]
    if gone: H += [f'<h2>원문이 사라진 소식 {len(gone)}건</h2>', tb(gone)]
    H += [f'<h2>접수 중인 기존 소식 {len(rest)}건</h2>', tb(rest), '<h2>출처 상태</h2><table><tr><th>출처</th><th>상태</th><th>읽은 건수</th><th>설명</th></tr>',
          ''.join(f"<tr><td>{h['출처']}</td><td>{h['상태']}</td><td>{h['건수']}</td><td>{E(h['설명'])}</td></tr>" for h in health), '</table></html>']
    return ''.join(H)

SRC = [('서울 1인가구 포털', seoul, 1.0), ('경기도 1인가구 포털', gg, 1.0), ('전국 가족센터', fam, 10.5), ('LH 청약플러스', lh, 1.0), ('정책브리핑', kr, 1.0)]
def write(p, s):
    with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f: f.write(s)
    os.replace(p + '.tmp', p)
def run():
    n0 = dt.datetime.now(); now = n0.strftime('%Y-%m-%d %H:%M'); today = n0.date(); os.makedirs(OUT, exist_ok=True)
    sp = os.path.join(OUT, '기록.json'); old = json.load(open(sp, encoding='utf-8')) if os.path.exists(sp) else {}
    from concurrent.futures import ThreadPoolExecutor
    def one(s):
        name, fn, gap = s
        try:
            r = fn(Web(gap), today); had = sum(1 for o in old.values() if o['출처'] == name and not o['사라짐'])
            if not r and name in ('서울 1인가구 포털', 'LH 청약플러스', '전국 가족센터', '온통청년', '청년몽땅정보통') and had: return r, dict(출처=name, 상태='의심', 건수=0, 설명='0건. 화면 구조가 바뀌었는지 확인해야 함')
            return r, dict(출처=name, 상태='정상', 건수=len(r), 설명='')
        except Exception as e:
            return [], dict(출처=name, 상태='실패', 건수=0, 설명=f'{type(e).__name__}: {e}'[:200])
    from 출처_추가 import MORE
    skip = os.environ.get('SKIP_SRC', '').split(',')
    with ThreadPoolExecutor(10) as ex: res = list(ex.map(one, [s for s in SRC + [(n, f, 1.0) for n, f in MORE] if s[0] not in skip]))
    items = [x for r, _ in res for x in r]; health = [h for _, h in res]
    try: posted = html.unescape(html.unescape(Web().get('https://ksaofficial.imweb.me/rss')))
    except Exception as e: posted = ''; health.append(dict(출처='협회 홈페이지 새 글 목록', 상태='실패', 건수=0, 설명=f'이미 올린 글과 대조하지 못함: {e}'[:200]))
    items = similar([judge(x, today, posted) for x in items])
    ok = {h['출처'] for h in health if h['상태'] == '정상'}
    cur = merge(old, items, ok, now)
    for x in cur.values():
        if x['접수마감'] and x['접수마감'] < today.isoformat(): x['접수상태'] = '마감'; x['판정'] = '제외(마감)' if not x['판정'].startswith('제외') else x['판정']
    pg = page(cur, health, now, today)
    write(sp, json.dumps(cur, ensure_ascii=False, indent=1)); write(os.path.join(OUT, '후보목록.html'), pg); write(os.path.join(OUT, f'후보목록_{n0:%Y%m%d_%H%M}.html'), pg)
    import 공개; 공개.build(cur, now, today)
    new = [x for x in cur.values() if x['새소식'] and not x['판정'].startswith('제외')]
    with open(os.path.join(OUT, '실행기록.txt'), 'a', encoding='utf-8') as f:
        f.write(f"{now} 새 소식 {len(new)} 자동가능 {sum(x['판정']=='자동 가능' for x in new)} | " + ' '.join(f"{h['출처']}={h['상태']}({h['건수']})" for h in health) + '\n' + ''.join(f"  실패 {h['출처']}: {h['설명']}\n" for h in health if h['상태'] != '정상'))
    return 0 if all(h['상태'] == '정상' for h in health) else 2
if __name__ == '__main__':
    try: sys.exit(run())
    except Exception:
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, '실행기록.txt'), 'a', encoding='utf-8') as f: f.write(f'{dt.datetime.now():%Y-%m-%d %H:%M} 전체 실패\n{traceback.format_exc()}\n')
        sys.exit(1)
