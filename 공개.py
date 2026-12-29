# -*- coding: utf-8 -*-
"""홈페이지에 넣을 소식을 고르고 화면을 만든다. 만들기만 한다. 올리는 일은 하지 않는다.
원칙: 확인된 칸만 옮긴다. 빈 칸이나 어긋난 날짜는 옮기지 않고 「원문에서 확인」으로 적는다."""
import datetime as dt, json, os, re, shutil
from 수집 import ONE, BASE, write, NOAPPLY
from 출처_추가 import region
WIDE = re.compile(ONE.pattern + r'|고립|은둔|고독사|외로움|기지개센터|혼자\s*사는|나홀로|독거')
SOLO = re.compile(r'청년|대학생|기숙사|1\s*인')           # 혼자 사는 사람이 신청하는 유형의 주택
HOLD = re.compile(r'연구\s*참여자|실험|용역|채용|결과|선정자|당첨|종료|마무리|(?<!보)수료|온라인\s*마감|접수\s*마감|모집\s*마감|설문|우선협상|게시요청')
PORTAL = ('서울 1인가구 포털', '경기도 1인가구 포털')          # 글 전체가 1인가구 사업인 곳
SITE = os.path.join(BASE, '홈페이지')
def ids(name):
    p = os.path.join(BASE, name)
    if not os.path.exists(p): return set()
    with open(p, encoding='utf-8') as f: return {l.split('#')[0].strip() for l in f if l.split('#')[0].strip()}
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
    m = re.search(r'(?<!\d)(1[0-2]|[1-9])월', t)
    if m and not x['접수마감'] and x['유형'] not in NOAPPLY and int(m[1]) not in (today.month, today.month % 12 + 1): return '제목의 달이 지남'
    if x['유형'] == '주거':
        if not SOLO.search(t): return '1인가구가 신청할 수 있는지 확인 필요'
        if not x['접수마감'] and x['게시일'] < (today - dt.timedelta(30)).isoformat(): return '게시한 지 30일이 지남'
    elif x['출처'] not in PORTAL and not WIDE.search(t) and not (x['유형'] == '지원' and ONE.search(x['대상'])): return '1인가구 소식인지 확인 필요'
    if x['유형'] in NOAPPLY and (x['게시일'] or x['처음봄'][:10]) < (today - dt.timedelta(60)).isoformat(): return '게시한 지 60일이 지남'
    return ''
def norm(x): return re.sub(r'\W|_', '', re.sub(r'\[.*?\]|\(.*?\)|<|>', '', x['제목']))
def place(s):
    w = region(s).split() or ['전국']                     # 「대전 대전시」처럼 겹친 이름은 하나만 쓴다
    return ' '.join(w[:1] + [v for v in w[1:] if v not in (w[0], w[0] + '시')])
def tidy(s): return ' / '.join(v for v in re.split(r'\s*/\s*', s) if v.strip(' -') and v not in ('해당없음', '제한없음') or s == v)
def card(x):
    bad = any('날짜 확인 필요' in r for r in x['대기사유']); a, z = ('', '') if bad else (x['접수시작'], x['접수마감'])
    cut = lambda s, n: s if len(s) <= n else ''          # 자르면 조건이 빠질 수 있어 긴 글은 옮기지 않는다
    return dict(id=re.sub(r'\W', '', x['출처'] + x['번호']), kind=x['유형'], area=place(x['지역']), title=x['제목'], org=x['기관'] or x['출처'], src=x['출처'], a=a, z=z,
                notice=x['유형'] == '주거' and bool(z) and not a, always=bool(x.get('상시')), day=x['게시일'], who=cut(tidy(x['대상']), 90), cost='' if x['유형'] == '주거' else cut(x['비용'], 40), place=cut(x['장소'], 40), url=x['원문'], seen=x['처음봄'][:10])
def choose(cur, today, up=(), down=()):
    out, no, seen = [], [], {}
    for x in sorted(cur.values(), key=lambda x: (bool(x['접수마감']), x['처음봄'], x['출처'], x['번호']), reverse=True):
        r = why_not(x, today, up, down); n = (norm(x), place(x['지역'])); k = n + (x['접수마감'],)
        if not r and (k in seen or not x['접수마감'] and n in seen):   # 날짜 없는 글은 날짜 있는 같은 글에 양보한다
            r = '같은 소식이 이미 있음'
        if r: no.append((r, x)); continue
        seen[k] = seen[n] = 1; out.append(card(x))
    return out, no
def join(a, b):                                              # 같은 소식은 더 최근에 확인한 쪽을 쓴다
    t = lambda x: max(x.get('확인', ''), x.get('사라짐', ''))
    return {**a, **{k: x for k, x in b.items() if k not in a or t(x) > t(a[k])}}
def build(cur, now, today):
    os.makedirs(SITE, exist_ok=True); p = os.path.join(BASE, '이컴퓨터.json')
    if os.path.exists(p):                                    # 깃허브가 못 읽은 곳을 메우려고 사무국 컴퓨터가 보낸 것을 합친다
        with open(p, encoding='utf-8') as f: cur = join(cur, json.load(f))
    out, no = choose(cur, today, ids('올림.txt'), ids('내림.txt'))
    if os.path.isdir(os.path.join(BASE, '화면자료')): shutil.copytree(os.path.join(BASE, '화면자료'), SITE, dirs_exist_ok=True)   # 지도와 그림
    data = dict(updated=now, items=out); js = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(BASE, '틀.html'), encoding='utf-8') as f: tpl = f.read()
    write(os.path.join(SITE, '소식.json'), js); write(os.path.join(SITE, 'index.html'), tpl.replace('/*자료*/null', js.replace('<', '\\u003c').replace('\u2028', ' ').replace('\u2029', ' ')))
    return out, no
if __name__ == '__main__':
    c = json.load(open(os.path.join(BASE, '결과', '기록.json'), encoding='utf-8')); n = dt.datetime.now()
    last = max((x['처음봄'] for x in c.values()), default=''); o, no = build(c, f'{n:%Y-%m-%d %H:%M}', n.date()); print('올릴 소식', len(o), '/ 뺀 소식', len(no))
