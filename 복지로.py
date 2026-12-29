# -*- coding: utf-8 -*-
"""복지로에 올라온 청년·중장년·노년 지원사업(늘 신청받는 사업)을 읽어 복지로.json에 적는다.
한 주에 한 번만 읽는다. 로그인이 필요 없는 공개 목록만 읽는다. 자격 판정은 하지 않는다. 제목·기관·링크만 옮긴다."""
import datetime as dt, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from 수집 import BASE, Web, write, clean
FILE = os.path.join(BASE, '복지로.json')
URL = 'https://www.bokjiro.go.kr/ssis-tbu/TWAT52005M/twataa/wlfareInfo/selectWlfareInfo.do'
def page(w, n, **k):
    d = dict(page=str(n), onlineYn='', searchTerm='', tabId='1', orderBy='date', bkjrLftmCycCd='', daesang='', period='청년,중장년,노년', age='', region='', jjim='', subject='', favoriteKeyword='Y', sido='', gungu='', endYn='N'); d.update(k)
    return json.loads(w.get(URL, json.dumps({'dmSearchParam': d, 'dmScr': {'curScrId': 'tbu/app/twat/twata/twataa/TWAT52005M', 'befScrId': ''}}).encode(), {'Content-Type': 'application/json; charset=UTF-8'}))
def slim(r):
    f = dict(p.split(':', 1) for p in (r.get('RETURN_STR') or '').split(';') if ':' in p); c = lambda k: clean(r.get(k) or '')
    return dict(번호=r['WLFARE_INFO_ID'], 제목=c('WLFARE_INFO_NM'), 요약=c('WLFARE_INFO_OUTL_CN')[:300], 주소=c('ADDR'), 기관=c('BIZ_CHR_INST_NM'), 구분=r.get('WLFARE_GDNC_TRGT_KCD') or '',
                생애=f.get('BKJR_LFTM_CYC_CD', ''), 가구=f.get('FMLY_CIRC_CD', ''), 주제=f.get('INTRS_THEMA_CD', ''), 시작=r.get('ENFC_BGNG_YMD') or '', 끝=r.get('ENFC_END_YMD') or '')
def fresh(today, days=7):
    try:
        with open(FILE, encoding='utf-8') as f: return (today - dt.date.fromisoformat(json.load(f)['읽은날'])).days < days
    except (OSError, ValueError, KeyError): return False
def main(today, force=False):
    if not force and fresh(today): return '복지로: 이번 주에 이미 읽음'
    j = page(Web(.5), 1); total = int(j['dmCount']['dsServiceList0Count']); last = (total + 8) // 9; got = {}
    def part(k):                                             # 두 갈래로만 나눠 천천히 읽는다
        w = Web(.6); return [r for n in range(1 + k, last + 1, 2) for r in page(w, n)['dsServiceList0']]
    with ThreadPoolExecutor(2) as ex:
        for L in ex.map(part, range(2)):
            for r in L: got[r['WLFARE_INFO_ID']] = slim(r)
    if len(got) < total * .95: raise RuntimeError(f'복지로 {total}건 가운데 {len(got)}건만 읽음. 앞서 읽은 것을 그대로 둠')
    write(FILE, json.dumps(dict(읽은날=today.isoformat(), 전체=total, 사업=sorted(got.values(), key=lambda x: x['번호'])), ensure_ascii=False, indent=0))
    return f'복지로: {total}건 가운데 {len(got)}건 읽음'
if __name__ == '__main__': print(main(dt.date.today(), '--다시' in sys.argv))
