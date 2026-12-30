# -*- coding: utf-8 -*-
"""홈페이지에 넣을 소식을 고르고 화면을 만든다. 만들기만 한다. 올리는 일은 하지 않는다.
원칙: 확인된 칸만 옮긴다. 빈 칸이나 어긋난 날짜는 옮기지 않고 「원문에서 확인」으로 적는다."""
import datetime as dt, json, os, re, shutil
from 수집 import ONE, BASE, write, NOAPPLY
from 출처_추가 import region
from 대상 import tags, OLD_SRC, MIDDLE_SRC, SMALL, RENT, OLD, GIVE, FAMILY, GROUP
WIDE = re.compile(ONE.pattern + r'|고립|은둔|고독사|외로움|기지개센터|혼자\s*사는|나홀로|독거')
SOLO = re.compile(r'청년|대학생|기숙사|1\s*인')           # 혼자 사는 사람이 신청하는 유형의 주택
HOLD = re.compile(r'연구\s*참여자|실험|용역|채용|결과|선정자|당첨|종료|마무리|(?<!보)수료|온라인\s*마감|접수\s*마감|모집\s*마감|설문|우선협상|게시요청|맞손|완료|입주기업|홍보단|고령친화도시|위탁|협약|공동생활가정')
PORTAL = ('서울 1인가구 포털', '경기도 1인가구 포털')          # 글 전체가 1인가구 사업인 곳
SITE = os.path.join(BASE, '홈페이지')
def ids(name):
    p = os.path.join(BASE, name)
    if not os.path.exists(p): return set()
    with open(p, encoding='utf-8') as f: return {l.split('#')[0].strip() for l in f if l.split('#')[0].strip()}
def to(x): return tags(x['제목'], x['대상'], x['출처'], x['유형'], x['출처'] in PORTAL or bool(x.get('본문1인')))
def helps(x):
    """1인가구 전용은 아니지만 혼자 사는 사람도 신청할 수 있는 소형가구·청년·중장년·노년 지원"""
    t = x['제목']; return bool(to(x)) and bool(GIVE.search(t) or x['출처'] in ('온통청년',) + OLD_SRC + MIDDLE_SRC) and not (FAMILY.search(t) or GROUP.search(t))
def why_not(x, today, up=(), down=()):
    """올리지 않을 까닭을 돌려준다. 빈 문자열이면 올린다."""
    k = x['출처'] + ':' + x['번호']
    if k in down: return '사람이 내림'
    if x['사라짐']: return '원문이 사라짐'
    if x['접수상태'] == '마감' or x['접수마감'] and x['접수마감'] < today.isoformat(): return '접수 마감'          # 정보게시판에 이미 올린 소식도 이 화면에는 보인다
    if k in up: return ''
    t = x['제목']; w = ' '.join(x['대기사유'])
    if HOLD.search(t): return '모집·안내 글이 아닌 것으로 보임'
    if '제목이 다름' in w: return '목록과 상세의 제목이 다름'
    if '지난 글인지' in w: return '지난 글인지 확인 필요'
    if x['유형'] not in NOAPPLY and x['유형'] != '주거' and not x['접수마감'] and not x.get('상시'):
        if x['게시일'] < (today - dt.timedelta(14)).isoformat(): return '접수 날짜가 없고 게시한 지 14일이 지남'
    m = re.search(r'(?:(?<!\d)(1[0-2]|[1-9])월?\s*[-~∼]\s*)?(?<!\d)(1[0-2]|[1-9])월', t)      # 「1-2월」은 둘 중 하나만 맞아도 된다
    if m and not x['접수마감'] and x['유형'] not in NOAPPLY and not {int(v) for v in m.groups() if v} & {today.month, today.month % 12 + 1}: return '제목의 달이 지남'
    if x['유형'] == '주거':
        if not (SOLO.search(t) or RENT.search(t) or SMALL.search(t) or OLD.search(t)): return '1인가구가 신청할 수 있는지 확인 필요'
        if not x['접수마감'] and x['게시일'] < (today - dt.timedelta(30)).isoformat(): return '게시한 지 30일이 지남'
    elif x['출처'] not in PORTAL and not WIDE.search(t) and not (x['유형'] == '지원' and ONE.search(x['대상'])) and not helps(x): return '1인가구·소형가구·청년·중장년·노년 지원인지 확인 필요'
    if x['유형'] in NOAPPLY and (x['게시일'] or x['처음봄'][:10]) < (today - dt.timedelta(60)).isoformat(): return '게시한 지 60일이 지남'
    return ''
def norm(x): return re.sub(r'\W|_', '', re.sub(r'\[.*?\]|\(.*?\)|<|>', '', x['제목']))
def names():
    try:
        with open(os.path.join(BASE, '화면자료', 'map.js'), encoding='utf-8') as f: m = f.read()
        return {a: {g[0] for g in L} for a, L in json.loads(m[m.index('{'):m.rindex('}') + 1])['sgg'].items()}
    except (OSError, ValueError, KeyError): return {}
SGG = names()
def place(s):
    a, *g = place0(s).split(); a = {'전남': '전남·광주', '광주': '전남·광주'}.get(a, a); g = g[0] if g else ''
    if a == '전남·광주' and g in ('동구', '서구', '남구', '북구', '광산구'): g = '광주' + g
    return a + ' ' + g if g and (not SGG or g in SGG.get(a, ())) else a      # 지도에 없는 이름이면 시·도까지만 쓴다
def area_of(x):
    """청년 정책 목록은 지역 칸이 틀리거나 비어 있을 때가 있다. 제목과 기관 이름에 적힌 시군구를 먼저 쓴다."""
    a = place(x['지역'])
    if x['출처'] not in ('온통청년', '청년몽땅정보통'): return a
    w = re.findall(r'(?<![가-힣])[가-힣]{1,3}[시군구](?=청|\W|\d|_|$)', x['제목'] + ' ' + x['기관']); s = a.split()[0]
    if a.split()[1:] and a.split()[1] in w: return a
    for g in w:
        if g in SGG.get(s, ()): return s + ' ' + g
        h = [k for k, v in SGG.items() if g in v]
        if s == '전국' and len(h) == 1: return h[0] + ' ' + g
    return a
def place0(s):
    w = region(s).split() or ['전국']                     # 「대전 대전시」처럼 겹친 이름은 하나만 쓴다
    return ' '.join(w[:1] + [v for v in w[1:] if v not in (w[0], w[0] + '시') or w[0] == '제주' and v == '제주시'])
def tidy(s): return ' / '.join(v for v in re.split(r'\s*/\s*', s) if v.strip(' -') and v not in ('해당없음', '제한없음') or s == v)
def card(x):
    bad = any('날짜 확인 필요' in r for r in x['대기사유']); a, z = ('', '') if bad else (x['접수시작'], x['접수마감'])
    cut = lambda s, n: s if len(s) <= n else ''          # 자르면 조건이 빠질 수 있어 긴 글은 옮기지 않는다
    return dict(id=re.sub(r'\W', '', x['출처'] + x['번호']), to=to(x), kind=x['유형'], area=area_of(x), title=x['제목'], org=x['기관'] or x['출처'], src=x['출처'], a=a, z=z,
                notice=x['유형'] == '주거' and bool(z) and not a, always=bool(x.get('상시')), day=x['게시일'], who=cut(tidy(x['대상']), 90), cost='' if x['유형'] == '주거' else cut(x['비용'], 40), place=cut(x['장소'], 40), url=x['원문'], seen=x['처음봄'][:10])
def choose(cur, today, up=(), down=()):
    out, no, seen = [], [], {}
    for x in sorted(cur.values(), key=lambda x: (bool(x['접수마감']), x['처음봄'], x['출처'], x['번호']), reverse=True):
        r = why_not(x, today, up, down); n = (norm(x), area_of(x)); k = n + (x['접수마감'],)
        if not r and (k in seen or not x['접수마감'] and n in seen):   # 날짜 없는 글은 날짜 있는 같은 글에 양보한다
            r = '같은 소식이 이미 있음'
        if r: no.append((r, x)); continue
        seen[k] = seen[n] = 1; out.append(card(x))
    return out, no
def standing(always):
    """늘 신청받는 지원: 복지로 공공 사업과 온통청년의 상시 지원. 혼자 사는 사람과 관계없는 사업은 뺀다."""
    out = {}; p = os.path.join(BASE, '복지로.json'); day = ''
    if os.path.exists(p):
        with open(p, encoding='utf-8') as f: d = json.load(f)
        day = d['읽은날']
        for x in d['사업']:
            f = set(x['가구'].split(',')) - {''}; t = x['제목']; life = x['생애'].split(',')
            if x['구분'] not in ('01', '02') or f and '저소득' not in f or FAMILY.search(t) or GROUP.search(t) or HOLD.search(t): continue
            y = re.search(r'(20\d\d)\s*년', t)
            if y and int(y[1]) < int(day[:4]) - (day[5:7] < '03'): continue      # 지난 연도 사업(1~2월에는 전년도까지 둔다)
            if not x['끝'].startswith('1970') and x['끝'] < day.replace('-', ''): continue
            a = place(x['주소']); T = [v for v in tags(t, x['요약']) if v in ('1인가구', '소형가구')] + [v for v in ('청년', '중장년', '노년') if v in life]
            out[(norm(x), a)] = dict(id=x['번호'], area=a, title=t, org=x['기관'].replace(x['주소'], '').strip() or x['기관'], to=T, poor=1 if '저소득' in f else 0, sum=x['요약'] if len(x['요약']) <= 110 else '',
                                      url=f"https://www.bokjiro.go.kr/ssis-tbu/twataa/wlfareInfo/moveTWAT52011M.do?wlfareInfoId={x['번호']}&wlfareInfoReldBztpCd={x['구분']}")
    for c in always: out.setdefault((norm({'제목': c['title']}), c['area']), dict(id=c['id'], area=c['area'], title=c['title'], org=c['org'], to=c['to'], poor=0, sum='', url=c['url']))
    return day, sorted(out.values(), key=lambda c: ('1인가구' not in c['to'], '소형가구' not in c['to'], c['area'], c['title']))
def join(a, b):                                              # 같은 소식은 더 최근에 확인한 쪽을 쓴다
    t = lambda x: max(x.get('확인', ''), x.get('사라짐', ''))
    return {**a, **{k: x for k, x in b.items() if k not in a or t(x) > t(a[k])}}
def build(cur, now, today):
    os.makedirs(SITE, exist_ok=True); p = os.path.join(BASE, '이컴퓨터.json')
    if os.path.exists(p):                                    # 깃허브가 못 읽은 곳을 메우려고 사무국 컴퓨터가 보낸 것을 합친다
        with open(p, encoding='utf-8') as f: cur = join(cur, json.load(f))
    out, no = choose(cur, today, ids('올림.txt'), ids('내림.txt'))
    if os.path.isdir(os.path.join(BASE, '화면자료')): shutil.copytree(os.path.join(BASE, '화면자료'), SITE, dirs_exist_ok=True)   # 지도와 그림
    keep = lambda c: c['always'] and c['kind'] == '지원' and '1인가구' not in c['to']      # 마감이 없는 일반 지원은 「늘 신청받는 지원」으로 옮긴다
    day, P = standing([c for c in out if keep(c)]); out = [c for c in out if not keep(c)]; write(os.path.join(SITE, '지원.json'), json.dumps(dict(day=day, items=P), ensure_ascii=False, separators=(',', ':')))
    data = dict(updated=now, items=out); js = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(BASE, '틀.html'), encoding='utf-8') as f: tpl = f.read()
    write(os.path.join(SITE, '소식.json'), js); write(os.path.join(SITE, 'index.html'), tpl.replace('/*자료*/null', js.replace('<', '\\u003c').replace('\u2028', ' ').replace('\u2029', ' ')))
    return out, no
if __name__ == '__main__':
    c = json.load(open(os.path.join(BASE, '결과', '기록.json'), encoding='utf-8')); n = dt.datetime.now()
    last = max((x['처음봄'] for x in c.values()), default=''); o, no = build(c, f'{n:%Y-%m-%d %H:%M}', n.date()); print('올릴 소식', len(o), '/ 뺀 소식', len(no))
