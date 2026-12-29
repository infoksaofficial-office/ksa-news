# -*- coding: utf-8 -*-
"""추가 출처(2026-12-29): 공사·부처·연구기관·청년기관·지자체. 수집.py가 불러 쓴다.
목록 제목에 1인가구·고립 같은 낱말이 있는 글만 가져온다. 주거 공고는 모집 공고만 가져온다."""
import datetime as dt, html, json, re, urllib.parse as up
from 수집 import item, clean, lines, day, period, ONE, COND
from 대상 import who_of, Support, FAMILY, GROUP, GIVE
WIDE = re.compile(ONE.pattern + r'|고립|은둔|고독사|외로움|기지개센터|혼자\s*사는|나홀로|독거|자취')
SUP = Support(WIDE)                                      # 소형가구·청년·중장년·노년 지원 글까지 고른다
MOJIP = re.compile(r'모집|공급'); NOT = re.compile(r'신혼|미리내집|일자리|신생아|다자녀|당첨|발표|결과|계약\s*안내|서류\s*제출|선정자|취소|상가|직원|채용|위탁|운영기관\s*모집|사업자|매각|전산추첨|경쟁률')
SIDO = [('서울', '서울'), ('부산', '부산'), ('대구', '대구'), ('인천', '인천'), ('전남광주', '전남·광주'), ('광주', '광주'), ('대전', '대전'), ('울산', '울산'), ('세종', '세종'), ('경기', '경기'), ('강원', '강원'), ('충청북|충북', '충북'), ('충청남|충남', '충남'),
        ('전라북|전북', '전북'), ('전라남|전남', '전남'), ('경상북|경북', '경북'), ('경상남|경남', '경남'), ('제주', '제주')]
def region(names):
    """시·군·구 이름 목록을 짧은 지역 이름으로 바꾼다. 여러 시·도면 전국, 한 시·도 안에서 여럿이면 시·도(또는 시)만 쓴다."""
    L = [n.split() for n in (x.strip() for x in re.split(r'[|,]', names)) if n]
    if not L: return ''
    if len({n[0] for n in L}) > 1: return '전국'
    s = next((v for k, v in SIDO if re.match(k, L[0][0])), L[0][0])
    if len(L) == 1: return ' '.join([s] + L[0][1:])
    c = {n[1] for n in L if len(n) > 1}
    return s + (' ' + c.pop() if len(c) == 1 else '')
def blocks(h, tag='tr'):
    """날짜와 링크가 함께 있는 표 줄(또는 목록 칸)을 돌려준다."""
    h = re.sub(r'<!--.*?-->|<(script|style)\b.*?</\1>', '', h, flags=re.S | re.I)
    for b in re.findall(rf'<{tag}\b[^>]*>(.*?)</{tag}>', re.sub(r'\s+', ' ', h), re.S):
        a = re.search(r'<a\b[^>]*>', b); x = clean(b)
        if a and day(x.replace(' ', '')): yield b, a[0], x
def title(b):
    t = [clean(x) for x in re.findall(r'<a\b[^>]*>(.*?)</a>', b, re.S)]
    return re.sub(r'\s*(?:NEW|새글|새 글)$|^(?:NEW|새글)\s*', '', max(t, key=len)) if t else ''
def date(x):
    m = re.findall(r'20\d\d[-.]\s?\d{1,2}[-.]\s?\d{1,2}', x); return day(m[-1].replace(' ', '')) if m else ''
def old(d, today, n=60): return bool(d) and d < (today - dt.timedelta(n)).isoformat()

# ---------- 주거 공고: 제목·지역·게시일만 옮기고 자격은 공고문에서 확인하게 한다 ----------
HW = '신청 자격과 접수 날짜는 공고문에서 확인'
def house(src, org, area, rows, today):
    out = []
    for no, t, d, url in rows:
        if t and MOJIP.search(t) and not NOT.search(t) and not old(d, today, 45):
            out.append(item(src, no, 유형='주거', 지역=area, 제목=t, 기관=org, 게시일=d, 원문=url, 대기사유=[HW]))
    return out
def sh(w, today):
    B = 'https://www.i-sh.co.kr/app/lay2/program/S48T1581C563/www/brd/m_247/'; r = []
    for n in (1, 2, 3):
        for b, a, x in blocks(w.get(B + f'list.do?page={n}')):
            m = re.search(r"getDetailView\('(\d+)'", a)
            if m: r.append((m[1], title(b), date(re.sub(re.escape(title(b)), '', x)), B + 'view.do?seq=' + m[1]))
    return house('서울주택도시공사(SH)', '서울주택도시공사(SH)', '서울', list(dict.fromkeys(r)), today)
def gh(w, today):
    B = 'https://apply.gh.or.kr/sb/sr/'; out = []
    for p in ('sr7150', 'sr7155'):
        h = re.sub(r'\s+', ' ', w.get(f'{B}{p}/selectPbancRentHouseList.do'))
        for b in re.findall(r'<tr>.*?</tr>', h, re.S):
            m = re.search(r'data-pbancNo="(\d+)" data-pbancKndCd="(\d+)"[^>]*>(.*?)</a>', b, re.S)
            if not m: continue
            x = clean(b); d = re.findall(r'20\d\d-\d\d-\d\d', x); t = clean(m[3]); g = re.search(r'</a>\s*</td>\s*<td>\s*([가-힣]+)', b)
            if '접수마감' in x or not MOJIP.search(t) or NOT.search(t) or not d or old(d[0], today, 45): continue
            out.append(item('경기주택도시공사(GH)', m[1], 유형='주거', 지역='경기' + (' ' + g[1] if g and g[1] != '경기도' else ''), 제목=t, 기관='경기주택도시공사(GH)', 게시일=d[0],
                            접수마감=d[1] if len(d) > 1 else '', 원문=f'{B}sr7150/selectPbancDetailView.do?pbancNo={m[1]}&pbancKndCd={m[2]}', 대기사유=[HW]))
    return list({x['번호']: x for x in out}.values())
def simple_house(src, area, url, base, pat, no):
    def f(w, today):
        r = []
        for tag in ('tr', 'li'):
            for b, a, x in blocks(w.get(url) if tag == 'tr' else keep[0], tag):
                m = re.search(r'href="([^"]*' + pat + r'[^"]*)"', b)
                if m: u = html.unescape(m[1]); r.append((re.search(no, u)[1], title(b), date(x), up.urljoin(base, u).replace(' ', '%20')))
            if r: break
        return house(src, src, area, r, today)
    keep = ['']
    def g(w, today):
        class C:
            def get(s, u): keep[0] = w.get(u); return keep[0]
        return f(C(), today)
    return g
ih = simple_house('인천도시공사(iH)', '인천', 'https://www.ih.co.kr/main/sale_lease/board/house_notice.jsp', 'https://www.ih.co.kr/', 'bbsMsgDetail', r'msg_seq=(\d+)')
bmc = simple_house('부산도시공사(BMC)', '부산', 'https://www.bmc.busan.kr/index.do?menuCd=DOM_000000101001003000', 'https://www.bmc.busan.kr/', 'dataSid', r'dataSid=(\d+)')
dudc = simple_house('대구도시개발공사', '대구', 'https://www.dudc.or.kr/ko/page.do?mnu_uid=101&appId=sale', 'https://www.dudc.or.kr/ko/page.do', 'board_idx', r'board_idx=(\d+)')

# ---------- 게시판: 제목에 찾는 낱말이 있는 글만 ----------
def board(src, area, kind, urls, link, tag='tr', days=60, pat=WIDE):
    """link(블록, 첫 링크) → (번호, 원문 주소)"""
    def f(w, today):
        got = {}
        for u in urls:
            n = 0
            for b, a, x in blocks(w.get(u), tag):
                n += 1; t = title(b); k = link(b, a, u)
                if not k or not pat.search(t) or old(date(x.replace(t, '')), today, days): continue
                got[k[0]] = item(src, k[0], 유형=kind, 지역=area, 제목=t, 기관=src, 게시일=date(x.replace(t, '')), 원문=k[1])
            if not n: raise RuntimeError('목록에서 글을 한 건도 읽지 못함: ' + u.split('?')[0])
        return list(got.values())
    return f
def js(fn, tpl):
    def f(b, a, u):
        m = re.search(fn + r"\('([^']+)'(?:\s*,\s*'([^']+)')?", html.unescape(b)); return (m[1], tpl.format(m[1], m[2])) if m else None
    return f
def href(no):
    def f(b, a, u):
        for h in re.findall(r'href="([^"]+)"', b):
            m = re.search(no, html.unescape(h))
            if m: return m[1], up.urljoin(u, html.unescape(h)).replace(' ', '%20')
    return f
M = 'https://www.mogef.go.kr/nw/'
def mogef(w, today):
    a = board('성평등가족부', '전국', '정책·통계', [M + 'ntc/nw_ntc_s001.do?div1=16', M + 'ntc/nw_ntc_s001.do?div1=13&div3=10'], js('fn_selectView', M + 'ntc/nw_ntc_s001d.do?mid=news400&bbtSn={0}'), pat=SUP)
    b = board('성평등가족부', '전국', '정책·통계', [M + 'rpd/nw_rpd_s001.do?mid=news405'], js('fn_selectView', M + 'rpd/nw_rpd_s001d.do?mid=news405&bbtSn={0}'), pat=SUP)
    return a(w, today) + b(w, today)
kihasa = board('한국보건사회연구원', '전국', '연구·행사', ['https://www.kihasa.re.kr/news/event', 'https://www.kihasa.re.kr/news/notice'], href(r'view\?seq=(\d+)'), 'li')
def kihasa_all(w, today):
    out = kihasa(w, today); h = w.get('https://www.kihasa.re.kr/publish/report/all'); n = 0
    for b in re.split(r'<li class="rpt-thumb-li', h)[1:]:
        m = re.search(r'<span class="title">\s*<a href="([^"]+seq=(\d+))"[^>]*>(.*?)</a>', b, re.S)
        if m:
            n += 1
            if WIDE.search(clean(m[3])): out.append(item('한국보건사회연구원', '보고서' + m[2], 유형='연구·행사', 지역='전국', 제목=clean(m[3]), 기관='한국보건사회연구원', 원문='https://www.kihasa.re.kr' + m[1]))
    if not n: raise RuntimeError('보고서 목록을 읽지 못함')
    return out
def nafi(w, today):
    h = w.get('https://www.nafi.re.kr/new/index.do'); got = {}; n = 0
    for u, no, b in re.findall(r'<a href="(/home/kor/board\.do\?menuPos=\d+&(?:amp;)?act=detail&(?:amp;)?idx=(\d+))"[^>]*>(.*?)</a>', h, re.S):
        n += 1; t = max([clean(x) for x in re.findall(r'<div class="[^"]*ellip[^"]*">(.*?)</div>', b, re.S)] or [clean(b)], key=len)
        if WIDE.search(t) and not old(date(clean(b).replace(t, '')), today): got[no] = item('국회미래연구원', no, 유형='연구·행사', 지역='전국', 제목=t, 기관='국회미래연구원', 게시일=date(clean(b).replace(t, '')), 원문='https://www.nafi.re.kr' + html.unescape(u))
    if not n: raise RuntimeError('첫 화면에서 글을 읽지 못함')
    return list(got.values())
def nypi(w, today):
    h = w.get('https://www.nypi.re.kr/mps/rpstr/rep/list?menuId=MENU002040301010000'); L = re.split(r'<div class="repository-item">', h)[1:]; out = []
    if not L: raise RuntimeError('보고서 목록을 읽지 못함')
    for b in L:
        t = re.search(r'item-title">(.*?)</h3>', b, re.S); u = re.search(r'(https://www\.nypi\.re\.kr/repository/handle/[\d.a-z]+/(\d+))', b)
        if t and u and WIDE.search(clean(t[1])): out.append(item('한국청소년정책연구원', u[2], 유형='연구·행사', 지역='전국', 제목=clean(t[1]), 기관='한국청소년정책연구원', 원문=u[1]))
    return out
def gri(w, today):
    h = w.get('https://www.gri.re.kr/web/contents/resreport.do'); L = re.findall(r"fn_goView\('(\d+)', '(\d+)'\)[^>]*>\s*<p class=\"tit\">(.*?)</p>", h, re.S)
    if not L: raise RuntimeError('보고서 목록을 읽지 못함')
    return [item('경기연구원', b, 유형='연구·행사', 지역='경기', 제목=clean(t), 기관='경기연구원', 원문=f'https://www.gri.re.kr/web/contents/resreport.do?schM=view&schProjectNo={a}&schBookResultNo={b}') for a, b, t in L if WIDE.search(clean(t))]
def krihs(w, today):
    h = w.get('https://www.krihs.re.kr/menu.es?mid=a10102000000'); L = re.findall(r"viewCntAdd\('RPT','([\w-]+)','(/library/[^']+)'\)[^>]*>\s*<strong class=\"title\">(.*?)</strong>", h, re.S)
    if not L: raise RuntimeError('보고서 목록을 읽지 못함')
    return [item('국토연구원', a, 유형='연구·행사', 지역='전국', 제목=clean(t), 기관='국토연구원', 원문='https://www.krihs.re.kr' + u) for a, u, t in L if WIDE.search(clean(t))]
kwdi = board('한국여성정책연구원', '전국', '연구·행사', ['https://www.kwdi.re.kr/publications/report.do', 'https://www.kwdi.re.kr/plaza/event.do'], href(r'idx=(\d+)'))
mods = board('국가데이터처', '전국', '정책·통계', ['https://mods.go.kr/menu.es?mid=a10301010000'],
             lambda b, a, u: (lambda m: (m[1], f'https://mods.go.kr/board.es?mid=a10301010000&bid=246&act=view&list_no={m[1]}') if m else None)(re.search(r'list_no=(\d+)', b)), 'li')
kihf = board('한국건강가정진흥원', '전국', '정책·통계', ['https://www.kihf.or.kr/web/lay1/bbs/S1T838C97/A/3/list.do?rows=10&cpage=1'], href(r'article_seq=(\d+)'))
def mohw(w, today):
    out = []
    for u in ('mid=a10501010000&bid=0003&cg_code=C01', 'mid=a10503000000&bid=0027'):
        L = re.findall(r'<item>(.*?)</item>', w.get('https://www.mohw.go.kr/rss/board.es?' + u), re.S)
        if not L: raise RuntimeError('새 글 목록을 읽지 못함')
        for b in L:
            g = lambda k: html.unescape(re.sub(r'<!\[CDATA\[|\]\]>', '', (re.search(rf'<{k}>(.*?)</{k}>', b, re.S) or ['', ''])[1])).strip()
            t = clean(g('title')); no = re.search(r'list_no=(\d+)', g('link'))
            try: d = dt.datetime.strptime(g('pubDate')[5:16], '%d %b %Y').date().isoformat()
            except ValueError: d = ''
            if no and SUP.search(t) and not old(d, today): out.append(item('보건복지부', no[1], 유형='정책·통계', 지역='전국', 제목=t, 기관='보건복지부', 게시일=d, 원문=g('link')))
    return out
welfare = board('서울시복지재단', '서울', '정책·통계', ['https://www.welfare.seoul.kr/web/contents/archive1-6.do'], js('fn_goView', 'https://www.welfare.seoul.kr/web/contents/archive1-6.do?schM=view&id={0}'), pat=SUP)
housing_se = board('서울주거포털', '서울', '정책·통계', ['https://housing.seoul.go.kr/site/main/board/notice/list'],
                   lambda b, a, u: (lambda m: (m[1], 'https://housing.seoul.go.kr/site/main/board/notice/' + m[1]) if m else None)(re.search(r'board/notice/(\d+)', b)), pat=Support(re.compile(WIDE.pattern + '|청년월세|이사비')))
housing_gg = board('경기주거복지포털', '경기', '정책·통계', ['https://housing.gg.go.kr/board/20041300000001/list'], lambda b, a, u: (lambda m: (m[0], u) if m else None)(re.search(r'SYS[\d-]+', b)), pat=SUP)
incheon_y = board('인천청년포털', '인천', '정책·통계', ['https://youth.incheon.go.kr/policy/notice.jsp'], href(r'msg_seq=(\d+)'), pat=SUP)
kyf = lambda w, today: _kyf(w, today)
def _kyf(w, today):
    h = w.get('https://kyf.or.kr/user/board.do?boardType=notice'); L = re.findall(r"fn_detail\('(\d+)','(\w+)'\)\"?>(.*?)</a>", h, re.S); out = []
    if not L: raise RuntimeError('공지 목록을 읽지 못함')
    for no, bb, b in L:
        t = clean((re.search(r'<strong>(.*?)</strong>', b, re.S) or ['', ''])[1]); t = re.sub(r'\s*첨부$', '', t); d = date(clean(b).replace(t, ''))
        if SUP.search(t) and not old(d, today): out.append(item('청년재단', no, 유형='정책·통계', 지역='전국', 제목=t, 기관='청년재단', 게시일=d, 원문=f'https://kyf.or.kr/user/boardDetail.do?nttNo={no}&bbsId={bb}'))
    return out

# ---------- 온통청년(전국 청년정책 검색) ----------
WORKS = re.compile(r'건립|조성|구축|설치|배치|개최|대회|채용|위원회|네트워크|협의체|산업단지|농공단지|복합개발|클러스터|센터\s*운영|인력\s*지원|연구|창업|벤처|스타트업|친화적?\s*기업|기업\s*(?:인증|육성)|크리에이터|웹툰')
SELF = re.compile(r'월세|이사|주거비|주거\s*급여|보증금|보증료|임차|대출|이자|임대료|수당|응시료|면접|정장|자격증|구직|취업\s*(?:지원금|장려금|준비)|근속|통장|저축|공제|바우처|치료비|검진|심리|상담|임대\s*주택|매입\s*임대|[쉐셰]어|도전\s*지원|교통비|통학|식사|아침밥|반찬|정착금|생활용품|진단서|패스|상해보험|복지\s*포인트|입주')
ORG = re.compile(r'대학(?!생)|산업|혁신|양성|캠퍼스|운영\s*(?:비|지원)|학사\s*운영|플랫폼|상권|상인|귀어|귀농|영농|어촌|농지|4-H|예술|콘텐츠|창작|모니터링|개발\s*추진|산림|확대$')
def youth_ok(t, cat, wed):
    """혼자 사는 청년이 신청할 수 있는 지원인지 제목과 분야로 가린다."""
    return '참여' not in cat and wed != '기혼' and bool(SELF.search(t)) and not (ORG.search(t) or WORKS.search(t) or FAMILY.search(t) or GROUP.search(t))
def ontong(w, today):
    got = {}; t0 = today.strftime('%Y%m%d'); s = lambda v: re.sub(r'<[^>]+>', '', html.unescape(str(v or ''))).strip()
    ymd = lambda v: day(f'{v[:4]}-{v[4:6]}-{v[6:8]}') if re.fullmatch(r'20\d{6}', s(v)) else ''
    for q in ('',):                                       # 전체를 1,000건씩 읽는다
        for n in range(1, 12):
            j = json.loads(w.get('https://www.youthcenter.go.kr/pubot/search/portalPolicySearch', json.dumps(dict(query=q, pageNum=n, listCount=1000, searchFields='all', sortFields='DATE/DESC')).encode(),
                                 {'Content-Type': 'application/json', 'X-Requested-With': 'XMLHttpRequest'}))
            L = (j.get('searchResult') or {}).get('youthpolicy') or []
            for r in L:
                t = clean(s(r.get('PLCY_NM'))); body = ' '.join(s(r.get(k)) for k in ('PLCY_EXPLN_CN', 'PLCY_SPRT_CN', 'ADD_APLY_QLFC_CND_CN', 'PTCP_PRP_TRGT_CN')); a, z = ymd(r.get('APLY_PRD_BGNG_YMD')), ymd(r.get('APLY_PRD_END_YMD')); e = ymd(r.get('BIZ_PRD_END_YMD'))
                if not (WIDE.search(t + body) or youth_ok(t, s(r.get('USER_LCLSF_NM')), s(r.get('MRG_STTS_NM')))) or '마감' in s(r.get('APLY_PRD_SE_CD')) or (z or e or '9') < today.isoformat(): continue
                x = item('온통청년', r['DOCID'], 유형='지원', 지역=region(s(r.get('STDG_NM'))) or '전국', 제목=t, 기관=clean(s(r.get('SPRVSN_INST_CD_NM'))), 접수시작=a, 접수마감=z,
                         진행시작=ymd(r.get('BIZ_PRD_BGNG_YMD')), 진행끝=e, 문의=s(r.get('SPRVSN_INST_PIC_TELNO')) or s(r.get('OPER_INST_PIC_TELNO')), 대상=clean(' / '.join(v for v in (s(r.get('ADD_APLY_QLFC_CND_CN')), s(r.get('PTCP_PRP_TRGT_CN')), s(r.get('EARN_ETC_CN'))) if v))[:300],
                         원문='https://www.youthcenter.go.kr/youthPolicy/ythPlcyTotalSearch/ythPlcyDetail/' + r['DOCID'])
                lo, hi = s(r.get('SPRT_TRGT_MIN_AGE')), s(r.get('SPRT_TRGT_MAX_AGE'))
                if lo.isdigit() and hi.isdigit() and 0 < int(lo) < int(hi) < 100: x['대상'] = f'{lo}~{hi}세' + (' / ' + x['대상'] if x['대상'] else '')
                x['상시'] = '상시' in s(r.get('APLY_PRD_SE_CD')); x['본문1인'] = bool(ONE.search(who_of(body))); got[r['DOCID']] = x
            if len(L) < 1000: break
    return list(got.values())

# ---------- 청년몽땅정보통·서울청년센터(기지개센터 프로그램 포함) ----------
YS = 'https://youth.seoul.go.kr/'
MONEY = re.compile(r'지원금|지원\s*사업|지원\s*신청|지원\s*대상|비\s*지원|수당|바우처|월세|이사비|보증금|보증료|이자|응시료|장려금|통장|저축|임대|주택|입주')
def youth_list(h):
    out = {}
    for no, b in re.findall(r"goView\('(\d+)'\);?\"[^>]*>(.*?)(?=goView\('|<div class=\"pag|$)", re.sub(r'<!--.*?-->', '', h, flags=re.S), re.S):
        t = re.search(r'<(?:div class="name[^"]*"|strong class="ti[^"]*")>(.*?)</(?:div|strong)>', b, re.S); st = re.search(r'class="(?:state|cate1)[^"]*">(.*?)</span>', b, re.S)
        if t: out[no] = (clean(t[1]), clean(st[1]) if st else '')
    return out
def youth(w, today):
    got = {}
    for path, key in (('infoData/sprtInfo/', '2309130006'), ('orang/infoData/sprtInfo/', '2309210005')):
        for q in ('1인가구', '고립', '은둔', '기지개센터', '자취', '혼자'):
            for no, (t, st) in youth_list(w.get(f'{YS}{path}list.do?key={key}&sw={up.quote(q)}')).items():
                if '마감' not in st and WIDE.search(t): got.setdefault(no, item('청년몽땅정보통', no, 유형='행사·강좌', 지역='서울', 제목=t, 원문=f'{YS}infoData/sprtInfo/view.do?key=2309130006&sprtInfoId={no}'))
    for n in range(1, 4):                                    # 자치구와 서울시가 낸, 지금 모집 중인 청년 지원
        L = youth_list(w.get(f"{YS}infoData/sprtInfo/list.do?key=2309130006&pageIndex={n}&recordCountPerPage=50&sc_rcritCurentSitu={up.quote('모집중')}"))
        for no, (t, st) in L.items():
            if re.match(r'\W*(?:서울(?:특별시|시|청년센터|주택)|[가-힣]{2,3}구(?:청|\s*보건소)|[가-힣]{2,3}보건소)', t) and MONEY.search(t) and not (FAMILY.search(t) or GROUP.search(t) or WORKS.search(t)):
                got.setdefault(no, item('청년몽땅정보통', no, 유형='지원', 지역='서울', 제목=t, 원문=f'{YS}infoData/sprtInfo/view.do?key=2309130006&sprtInfoId={no}'))
        if len(L) < 50: break
    for x in list(got.values()):
        h = w.get(x['원문']); F = {clean(a): clean(b) for a, b in re.findall(r'<li>\s*<em>(.*?)</em>(.*?)</li>', h, re.S)}
        if '신청기간' not in F: x['대기사유'].append('상세 화면에서 신청기간 칸을 찾지 못함'); continue
        x['접수시작'], x['접수마감'] = period(F['신청기간']); x['대상'] = F.get('대상', ''); x['기관'] = re.sub(r'^기타 \((.*)\)$', r'\1', F.get('담당기관', ''))
        if not x['접수마감']: x['대기사유'].append('접수 날짜가 없어 지난 글인지 확인 필요')
        m = re.search(r'<strong class="tit1">상세정보</strong>(.*?)(?:<div class="btn|</form>|$)', h, re.S); x['조건'] = [l for l in lines(m[1]) if COND.search(l)][:12] if m else []
    return [x for x in got.values() if not x['접수마감'] or x['접수마감'] >= today.isoformat()]

# ---------- 인천 1인가구 포털 ----------
IC = 'https://www.incheon.go.kr/1in/OHH020109'
def incheon_list(h):
    out = []; h = re.sub(r'\s+', ' ', h)
    for b in re.split(r'<article class="item">', h)[1:]:
        m = re.search(r'oneHouseHoldId=(\w+)" class="tit">\s*<span>(.*?)</span>', b, re.S)
        if not m: continue
        g = lambda p: clean((re.search(p, b, re.S) or ['', ''])[1])
        a, z = period(g(r'<strong>신청\s*:\s*</strong>\s*<span>(.*?)</span>')); st = g(r'class="state">(.*?)</span>')
        out.append(item('인천 1인가구 포털', m[1], 유형='행사·강좌', 지역=('인천 ' + g(r'class="location">(.*?)</span>')).replace('인천 인천', '인천'), 제목=clean(m[2]), 접수시작=a, 접수마감=z, 원문=f'{IC}/view?oneHouseHoldId={m[1]}', 상태=st))
    return out
def incheon(w, today):
    got = {}
    for n in range(1, 25):
        new = [x for x in incheon_list(w.get(f'{IC}?curPage={n}')) if x['번호'] not in got]
        if not new: break
        got.update({x['번호']: x for x in new})
    if not got: raise RuntimeError('사업 목록을 읽지 못함')
    return [x for x in got.values() if '마감' not in x['상태'] and (not x['접수마감'] or x['접수마감'] >= today.isoformat())]
def seoul_news(w, today):
    h = w.get('https://news.seoul.go.kr/welfare/archives/category/family-news_c1/one_person_household'); got = {}
    for no, t in re.findall(r'<a href="https://news\.seoul\.go\.kr/welfare/archives/(\d+)"[^>]*>(.*?)</a>', h, re.S):
        t = clean(t)
        if len(t) > 6: got.setdefault(no, t)
    if not got: raise RuntimeError('글 목록을 읽지 못함')
    out = []
    for no, t in got.items():
        u = 'https://news.seoul.go.kr/welfare/archives/' + no; m = re.search(r'"datePublished": "(20[\d-]{8})', w.get(u)); d = m[1] if m else ''
        if not old(d, today): out.append(item('서울시 복지 누리집', no, 유형='정책·통계', 지역='서울', 제목=t, 기관='서울특별시', 게시일=d, 원문=u))
    return out
# ---------- 서울시50플러스재단(중장년) ----------
def plus50(w, today):
    B = 'https://50plus.or.kr'; h = w.get(B + '/'); out = {}; n = 0
    for u, b in re.findall(r'<a\b[^>]*href="(/(?:in_appView|appView|education-detail)\.do\?[^"]+)"[^>]*>(.*?)</a>', h, re.S):
        x = clean(b); m = re.search(r'모집기간\s*:\s*(20\d\d-\d\d-\d\d)\s*[-~]\s*(20\d\d-\d\d-\d\d)', x); n += 1
        t = re.split(r'\s*(?:활동비|운영기관|모집인원)\s*:', x)[0]; t = re.sub(r'\s+(?:선착순|추첨|면접|서류)?\s*(?:무료|유료|계약직|정규직|파트타임|기타)(?:\s+경력(?:무관)?)?$', '', t).strip()
        if not m or m[2] < today.isoformat() or re.search(r'민간채용공고|채용설명회|테스트|채용공고', t): continue
        k = re.search(r'(?:ANN_NO|id)=(\d+)', u)[1]
        out[k] = item('서울시50플러스재단', k, 유형='지원' if 'education' not in u else '행사·강좌', 지역='서울', 제목=re.sub(r'^(?:가치동행일자리|경력인재지원|취업훈련|시니어 특화|[가-힣]{2}캠퍼스)\s+(?=\S)', '', t), 기관='서울시50플러스재단', 접수시작=m[1], 접수마감=m[2], 원문=B + html.unescape(u))
    if not n: raise RuntimeError('첫 화면에서 모집 글을 읽지 못함')
    return list(out.values())
# ---------- 중장년·노년 출처(2026-12-30 추가) ----------
STAFF = re.compile(r'채용|근무자|담당자|강사|직원|봉사|발표|명단|결과|근로자|세척|실습생|종료|휴장|휴관|대관|입찰|마감|폐강|취소|위탁|수행기관|참여\s*기관|동아리')
JOIN = re.compile(r'모집|수강|신청|접수|참여자')
class Senior:
    """노인복지 기관의 게시판: 어르신이 신청하는 글만 고른다. 직원·강사·봉사자 모집과 결과 발표는 뺀다."""
    pattern = JOIN.pattern
    def search(s, t): return bool(JOIN.search(t)) and not STAFF.search(t)
YMD = r"(?:(20\d\d|'?\d\d)\s*[.년/-]\s*)?(\d{1,2})\s*[.월/-]\s*(\d{1,2})(?!\d|:)\s*[.일]?"
WHEN = re.compile(r'(?:접수|신청|모집)\s*(?:기간|일시|일정|기한|일자|일)\s*[:：]?\s*' + YMD + r'\s*(?:\(\s*[월화수목금토일]\s*\))?(?:\s*\d{1,2}\s*[:시]\s*(?:\d\d분?)?)?(\s*부터)?(?:\s*[,~∼-]+\s*(?:' + YMD + r'|(\d{1,2})\s*(?:[.일]|\()))?')
def span(text, posted):
    """본문의 「접수기간: 1. 6.(수) ~ 1. 8.(금)」을 날짜 두 개로 바꾼다. 해가 없으면 게시일로 정한다. 애매하면 빈칸으로 둔다."""
    m = WHEN.search(text)
    if not m or not posted: return '', ''
    p = dt.date.fromisoformat(posted)
    def mk(y, mo, d, low):
        try:
            if y: return dt.date(int(y[-2:]) + 2000, int(mo), int(d))
            v = dt.date(p.year, int(mo), int(d)); return v if v >= low else dt.date(p.year + 1, int(mo), int(d))
        except ValueError: return None
    y1, m1, d1, since, y2, m2, d2, only = m.groups(); a = mk(y1, m1, d1, p - dt.timedelta(31))
    if not a: return '', ''
    z = mk(y2, m2, d2, a) if m2 else mk(str(a.year), a.month, only, a) if only else None if since else a
    if z is None and (m2 or only): return '', ''
    if a < p - dt.timedelta(120) or (z or a) < a or (z or a) > p + dt.timedelta(200): return '', ''
    return a.isoformat(), z.isoformat() if z else ''
def senior(src, area, url, link, tag='tr', kind='행사·강좌'):
    f = board(src, area, kind, [url], link, tag, 30, Senior())
    def g(w, today):
        out = []
        for x in f(w, today):
            m = re.search(r'\s*(20\d\d-\d\d-\d\d)$', x['제목'])
            if m: x['제목'] = x['제목'][:m.start()]; x['게시일'] = x['게시일'] or m[1]
            x['제목'] = re.sub(r'^(?:공지사항|\[공지\]|\[[가-힣]+팀\])\s*', '', x['제목']); x['원문'] = x['원문'].split('&p=1&')[0]
            if old(x['게시일'], today, 30): continue
            x['접수시작'], x['접수마감'] = span(clean(w.get(x['원문'])), x['게시일'])
            m = re.match(r'\W*(\d{1,2})/(\d{1,2})\s*[~∼-]\s*(?:(\d{1,2})/)?(\d{1,2})\s*', x['제목'])      # 「12/29~30 추가 신청 안내」
            if m:
                if not x['접수마감']: x['접수시작'], x['접수마감'] = span(f'접수기간 {m[1]}.{m[2]}. ~ {m[3] or m[1]}.{m[4]}.', x['게시일'])
                x['제목'] = x['제목'][m.end():]
            if not x['접수마감'] or x['접수마감'] >= today.isoformat(): out.append(x)
        return out
    return g
SR = [('대한노인회 서울시연합회', senior('대한노인회 서울시연합회', '서울', 'https://seoulsenior.or.kr/bbs/board.php?bo_table=1101', href(r'wr_id=(\d+)'), kind='지원')),
      ('서울노인복지센터', senior('서울노인복지센터', '서울 종로구', 'https://www.seoulnoin.or.kr/story/notice.asp?tn=tblNotice', href(r'notice_view\.asp\?idx=(\d+)'))),
      ('강남노인종합복지관', senior('강남노인종합복지관', '서울 강남구', 'https://www.gangnam.go.kr/office/gnsw/board/gnsw_www7/list.do?mid=gnsw_notice', href(r'gnsw_www7/(\d+)/view'))),
      ('논현노인종합복지관', senior('논현노인종합복지관', '서울 강남구', 'https://www.gangnam.go.kr/office/nonhyunsenior/board/nonhyunsenior_notice/list.do', href(r'nonhyunsenior_notice/(\d+)/view'))),
      ('압구정노인복지관', senior('압구정노인복지관', '서울 강남구', 'https://www.gangnam.go.kr/board/happyapgu_notice/list.do?mid=happyapgu_notice', href(r'happyapgu_notice/(\d+)/view'))),
      ('역삼노인복지관', senior('역삼노인복지관', '서울 강남구', 'https://www.gangnam.go.kr/office/ysenior/board/ysenior_notice/list.do?mid=ysenior_notice', href(r'ysenior_notice/(\d+)/view'))),
      ('강남시니어플라자', senior('강남시니어플라자', '서울 강남구', 'https://www.gangnam.go.kr/office/seniorplaza/board/seniorplaza0501/list.do', href(r'seniorplaza0501/(\d+)/view'))),
      ('인천노인종합문화회관', senior('인천노인종합문화회관', '인천', 'https://www.insiseol.or.kr/culture/silver/board/notice.jsp', href(r'msg_seq=(\d+)'), 'li')),
      ('포항시노인복지회관', senior('포항시노인복지회관', '경북 포항시', 'https://www.phsisul.org/sisul_19/main.do', href(r'notice_view\.do\?.*prcValue=(\w+)'), 'li'))]
def center50(w, today):
    """자치구 50플러스센터 강좌. 지금 접수하거나 곧 접수할 강좌만 읽는다."""
    B = 'https://50plus.or.kr/'; got = {}; t0 = today.strftime('%y%m%d'); ymd = lambda v: day(f'20{v[:2]}-{v[2:4]}-{v[4:6]}') if re.fullmatch(r'\d{6}', v or '') else ''
    for n in range(1, 11):
        L = json.loads(w.get(f'{B}api/lectures/list?type=&term=&cost=&state=&orgCode=&educationKind=centerEducation&page={n}', None, {'X-Requested-With': 'XMLHttpRequest'})).get('content')
        if L is None: raise RuntimeError('강좌 목록을 읽지 못함')
        for r in L:
            if r['status'] not in ('OPEN', 'WAITING') or (r.get('registEndDate') or '') < t0: continue
            if r['status'] == 'OPEN' and not r['type'].endswith('CONFIRM') and r.get('personnel') and (r.get('registerCnt') or 0) >= r['personnel']: continue      # 선착순 강좌의 자리가 찼다
            g = re.sub(r'센터$', '구', r['orgName']); c = r.get('cost') or 0
            got[str(r['id'])] = item('서울시50플러스재단', r['id'], 유형='행사·강좌', 지역='서울' + (' ' + g if g.endswith('구') else ''), 제목=re.sub(r'^\s*\[(?:ANCHOR|모음교실|인생설계|일활동)\]\s*', '', r['title']).strip(), 기관='서울시50플러스재단 ' + r['orgName'],
                접수시작=ymd(r['registStartDate']), 접수마감=ymd(r['registEndDate']), 진행시작=ymd(r.get('courseStartDate')), 진행끝=ymd(r.get('courseEndDate')), 비용=f'{c:,}원' if c else '무료', 원문=f"{B}education-detail.do?id={r['id']}&educationKind=centerEducation")
        if not any((r.get('registEndDate') or '') >= t0 for r in L): break
    for x in got.values(): lecture(x, clean(w.get(x['원문'])))
    return list(got.values())
def lecture(x, t):
    """상세 화면의 모집기간·추가비용과 맞춰 본다. 마감일이 다르면 날짜를 옮기지 않는다."""
    m = re.search(r'모집기간\s*(20\d\d-\d\d-\d\d)[ \d:]*~\s*(20\d\d-\d\d-\d\d)', t); e = re.search(r'추가비용\s*(.*?)\s*강좌\s*타입', t)
    if m and (m[1], m[2]) != (x['접수시작'], x['접수마감']): x['대기사유'].append(f'날짜 확인 필요: 목록은 {x["접수시작"]}~{x["접수마감"]}, 상세는 {m[1]}~{m[2]}')
    if e and re.search(r'\d', e[1]): x['비용'] += ' (추가 비용 있음)'
def plus50_all(w, today): return list({x['번호']: x for x in plus50(w, today) + center50(w, today)}.values())
def work24(w, today):
    """고용24 중장년내일센터 교육. 지금 모집하거나 곧 모집할 교육만 읽는다."""
    B = 'https://m.work24.go.kr/wk/u/b/1000/'; out = []; d = lambda v: day((v or '').replace('.', '-'))
    j = json.loads(w.get(B + 'eduListAjax.do', dict(currentPageNo=1, recordCountPerPage=100, pageIndex=1, srchYn='Y', srchEduGbcd='', srchRecrStatus=''), {'X-Requested-With': 'XMLHttpRequest'}))
    if not j.get('chgList'): raise RuntimeError('교육 목록을 읽지 못함')
    for r in j['chgList']:
        z = d(r.get('eduEndStdt'))
        if r.get('recrStatus') == 'N' or not z or z < today.isoformat(): continue
        out.append(item('고용24 중장년내일센터', f"{r['eduSeqno']}-{r['eduSchdSeqno']}", 유형='행사·강좌', 지역=region(r.get('eduRegionNm') or '') or '전국', 제목=clean(r['eduSchdNm']), 기관=clean(r.get('eduOrgnm') or '중장년내일센터'),
                        접수시작=d(r.get('eduRcptStdt')), 접수마감=z, 진행시작=d(r.get('eduStdt')), 진행끝=d(r.get('eduEndt')), 장소=clean(r.get('eduPlcNm') or ''), 원문='https://www.work24.go.kr/wk/u/b/1000/seniorAgainJumpPgm.do'))
    return out
def seoul_age(w, today):
    """서울시 복지 누리집의 중장년·어르신 소식"""
    B = 'https://news.seoul.go.kr/welfare/archives/category/family-news_c1/'; out = {}
    for u in ('senior-c1/middle_age-news-n1', 'senior_c1/senior-news-n1'):
        L = re.findall(r'<h3 class="tit">\s*<a href="[^"]*/archives/(\d+)[^"]*"[^>]*>(.*?)</a>.*?등록일\s*:\s*(20\d\d-\d\d-\d\d)', w.get(B + u), re.S)
        if not L: raise RuntimeError('글 목록을 읽지 못함: ' + u)
        for no, t, d in L:
            if SUP.search(clean(t)) and not old(d, today): out[no] = item('서울시 복지 누리집', no, 유형='정책·통계', 지역='서울', 제목=clean(t), 기관='서울특별시', 게시일=d, 원문='https://news.seoul.go.kr/welfare/archives/' + no)
    return list(out.values())
def seoul_all(w, today): return list({x['번호']: x for x in seoul_news(w, today) + seoul_age(w, today)}.values())
def yeyak(w, today):
    """서울시 공공서비스예약의 어르신 교육강좌"""
    h = w.get('https://yeyak.seoul.go.kr/web/search/selectPageListDetailSearchImg.do', dict(code='T000', dCode='', sch_view_type='1', sch_order='1', currentPage='1', sch_user_type='RA07')); out = []
    if 'fnDetailPage' not in h: raise RuntimeError('강좌 목록을 읽지 못함')
    for no in dict.fromkeys(re.findall(r"fnDetailPage\('(S\d+)'", h)):
        u = 'https://yeyak.seoul.go.kr/web/reservation/selectReservView.do?rsv_svc_id=' + no; x = clean(w.get(u)); D = r'(20\d\d)\.(\d\d)\.(\d\d)'
        m = re.search(r'공유하기\s*(?:창\s*닫기\s*)?(\S*접수\S*|\S*마감\S*|\S*종료\S*)\s+(.{4,90}?)\s*\(\s*\d+\s*건', x); z = re.search(r'접수기간\s*' + D + r'\s*\S*\s*~?\s*' + D, x); p = re.search(r'이용기간\s*' + D + r'\s*~?\s*' + D, x); f = re.search(r'장소\s+(.{2,40}?)\s+이용기간', x)
        if not m or m[1] not in ('접수중', '안내중', '접수예정') or not z or '-'.join(z.groups()[3:]) < today.isoformat(): continue
        out.append(item('서울시 공공서비스예약', no, 유형='행사·강좌', 지역='서울', 제목=m[2], 기관=f[1] if f else '서울특별시', 접수시작='-'.join(z.groups()[:3]), 접수마감='-'.join(z.groups()[3:]), 진행시작='-'.join(p.groups()[:3]) if p else '', 진행끝='-'.join(p.groups()[3:]) if p else '', 대상='어르신', 장소=f[1] if f else '', 원문=u))
    return out
# ---------- 시·도 공지 ----------
def pages(u): return [u.format(n) for n in (1, 2, 3)]
def sido(*a, **k):
    f = board(*a, **k)
    def g(w, today):
        out = f(w, today)
        for x in out:
            if re.search(r'입주자|임대\s*주택', x['제목']): x['유형'] = '주거'; x['대기사유'] = [HW]
        return [x for x in out if x['유형'] != '주거' or MOJIP.search(x['제목']) and not NOT.search(x['제목'])]
    return g
daegu = sido('대구광역시', '대구', '정책·통계', pages('https://www.daegu.go.kr/index.do?menu_id=00000854&pageIndex={}'), 
              (lambda b, a, u: (lambda m: (m[1], 'https://www.daegu.go.kr/index.do?menu_id=00000854&menu_link=/icms/bbs/selectBoardArticle.do&bbsId=BBS_00029&nttId=' + m[1]) if m else None)(re.search(r"fn_icms_navi_common\('view',\s*'(\d+)'", b))), pat=SUP)
ulsan = sido('울산광역시', '울산', '정책·통계', pages('https://www.ulsan.go.kr/u/rep/bbs/list.ulsan?bbsId=BBS_0000000000000003&mId=001004001001000000&page={}'), href(r'dataId=(\d+)'), pat=SUP)
gangwon = sido('강원특별자치도', '강원', '정책·통계', pages('https://state.gwd.go.kr/portal/bulletin/notice?pageIndex={}'), 
                (lambda b, a, u: (lambda m: (m[1], 'https://state.gwd.go.kr/portal/bulletin/notice?articleSeq=%s&mode=readForm' % m[1]) if m else None)(re.search(r'goPage\((\d+)\)', b))), pat=SUP)
def daejeon(w, today):
    """대전시와 5개 자치구의 공지를 모은 목록"""
    got = {}
    for u in pages('https://www.daejeon.go.kr/drh/MediaList.do?notiType=NOTI_01&menuSeq=2559&pageIndex={}'):
        n = 0
        for b, a, x in blocks(w.get(u)):
            m = re.search(r'<td class="org">\s*\[?([가-힣]+)', b); t = title(b); h = html.unescape((re.search(r'href="(http[^"]+)"', b) or ['', ''])[1]); n += 1; d = date(x.replace(t, ''))
            if h and SUP.search(t) and not old(d, today): got[h] = item('대전광역시', re.sub(r'\W', '', h)[-24:], 유형='정책·통계', 지역='대전' + (' ' + m[1] if m and m[1].endswith('구') else ''), 제목=t, 기관='대전 ' + m[1] if m and m[1].endswith('구') else '대전광역시', 게시일=d, 원문=h)
        if not n: raise RuntimeError('목록에서 글을 한 건도 읽지 못함')
    return list(got.values())
# ---------- 경기도 통합접수(잡아바) ----------
def jobaba(w, today):
    B = 'https://apply.jobaba.net/bsns/'; out = []; P = dict(statusCd='', newSortTarget='01', listBlock='300', schLocation=['4100000000'], schBsnsType=[])
    j = json.loads(w.get(B + 'getBsnsList.do?_REQ_DATA_TYPE_=json&_USE_WRAPPED_OBJECT_=true', {'_REQ_JSON_OBJECT_': json.dumps(P)}, {'X-Requested-With': 'XMLHttpRequest'})); L = (j.get('data') or {}).get('list')
    if not L: raise RuntimeError('사업 목록을 읽지 못함')
    for r in L:
        t = clean(html.unescape(r['bsnsTitle'])); g = re.match(r'\[([가-힣]{2,4}[시군])\]', t); z = day(r.get('bsnsEndDate') or '')
        if r.get('statusNm') != '진행' or not z or z < today.isoformat() or not SUP.search(t) or re.search(r'참여\s*기[관업]|강사', t): continue
        out.append(item('경기도 통합접수', r['bsnsSeq'], 유형='지원', 지역='경기' + (' ' + g[1] if g else ''), 제목=t, 기관=g[1] if g else '경기도', 접수시작=day(r.get('bsnsStartDate') or ''), 접수마감=z, 원문=f"{B}bsnsDetailView.do?bsnsSeq={r['bsnsSeq']}"))
    return out
MORE = [('서울주택도시공사(SH)', sh), ('경기주택도시공사(GH)', gh), ('인천도시공사(iH)', ih), ('부산도시공사(BMC)', bmc), ('대구도시개발공사', dudc), ('성평등가족부', mogef), ('보건복지부', mohw), ('국가데이터처', mods),
        ('국회미래연구원', nafi), ('한국보건사회연구원', kihasa_all), ('국토연구원', krihs), ('한국여성정책연구원', kwdi), ('한국청소년정책연구원', nypi), ('경기연구원', gri), ('한국건강가정진흥원', kihf),
        ('온통청년', ontong), ('서울시50플러스재단', plus50_all), ('고용24 중장년내일센터', work24), ('청년몽땅정보통', youth), ('청년재단', kyf), ('인천청년포털', incheon_y), ('인천 1인가구 포털', incheon), ('서울시 복지 누리집', seoul_all), ('서울시 공공서비스예약', yeyak), ('경기도 통합접수', jobaba), ('대구광역시', daegu), ('대전광역시', daejeon), ('울산광역시', ulsan), ('강원특별자치도', gangwon), ('서울시복지재단', welfare), ('서울주거포털', housing_se), ('경기주거복지포털', housing_gg)] + SR
