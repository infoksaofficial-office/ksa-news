# -*- coding: utf-8 -*-
"""추가 출처와 홈페이지 고르기 규칙 시험. 실행: python -X utf8 시험_공개.py (인터넷을 쓰지 않는다)"""
import datetime as dt, json, unittest
import 수집 as c, 출처_추가 as m, 공개 as g
T = dt.date(2026, 12, 29)
class W:
    def __init__(s, *p): s.p = list(p)
    def get(s, u, *a, **k): return s.p.pop(0) if len(s.p) > 1 else s.p[0]
def it(**k):
    x = c.item('온통청년', '1', 유형='지원', 지역='서울', 제목='청년 1인가구 이사비 지원', 기관='서울시', 접수시작='2026-12-01', 접수마감='2027-01-05', 원문='https://a.kr/1'); x.update(처음봄='2026-12-29 09:20', 사라짐=''); x.update(k); return c.judge(x, T)
class 출처(unittest.TestCase):
    def test_지역(s):
        s.assertEqual(m.region('서울특별시 종로구,서울특별시 중구'), '서울'); s.assertEqual(m.region('경상북도 경주시'), '경북 경주시')
        s.assertEqual(m.region('경기도 수원시 장안구,경기도 수원시 팔달구'), '경기 수원시'); s.assertEqual(m.region('부산광역시 중구,대구광역시 중구'), '전국'); s.assertEqual(m.region('전남광주통합특별시 서구'), '전남·광주 서구')
    def test_SH(s):
        r = lambda n, t: f'<tr><td>1</td><td><a href="#" onclick="javascript:getDetailView(\'{n}\');return false;">{t}</a></td><td>2026-12-28</td><td>9</td></tr>'
        o = m.sh(W(r(1, '2026년 2차 청년 매입임대주택 입주자 모집공고(2026. 12. 20.)') + r(2, '예비 2차 당첨자 발표') + r(3, '미리내집 입주자 모집공고'), ''), T)
        s.assertEqual([(x['번호'], x['게시일']) for x in o], [('1', '2026-12-28')]); s.assertIn('seq=1', o[0]['원문'])
    def test_GH_마감은_뺀다(s):
        r = lambda n, d, st: f'<tr><td>1</td><td>매입임대</td><td><a href="#a" class="text_cut" data-previewYn="0"\n data-pbancNo="{n}"\n data-pbancKndCd="01" data-bizTyNm="매입임대">청년 입주자 모집 공고</a></td> <td> 경기도 <td></td><td>2026-12-24</td><td>{d}<td>{st}</tr>'
        s.assertEqual([(x['번호'], x['접수마감'], x['지역']) for x in m.gh(W(r(5, '2027-01-08', '접수중') + r(6, '2026-12-25', '접수마감')), T)], [('5', '2027-01-08', '경기')])
    def test_인천(s):
        h = '<article class="item"><span class="location">연수구</span><span class="state">접수중</span><a href="/1in/OHH020109/view?oneHouseHoldId=A1"\n class="tit">\n <span>1인 청년</span></a><li><strong>신청 : </strong><span>2026-03-01~2026-12-31</span></li></article>'
        o = m.incheon(W(h), T); s.assertEqual((o[0]['지역'], o[0]['접수마감']), ('인천 연수구', '2026-12-31'))
    def test_온통_마감과_무관한_글은_뺀다(s):
        p = dict(DOCID='9', PLCY_NM='이사비', ADD_APLY_QLFC_CND_CN='1인가구', STDG_NM='서울특별시 중구', APLY_PRD_SE_CD='진행중', APLY_PRD_BGNG_YMD='20261201', APLY_PRD_END_YMD='20270110', SPRT_TRGT_MIN_AGE='19', SPRT_TRGT_MAX_AGE='39')
        L = [p, dict(p, DOCID='8', APLY_PRD_END_YMD='20261201'), dict(p, DOCID='7', PLCY_NM='신혼부부 이사비', ADD_APLY_QLFC_CND_CN='없음'), dict(p, DOCID='6', PLCY_NM='청년문화센터 건립', ADD_APLY_QLFC_CND_CN='없음'), dict(p, DOCID='5', ADD_APLY_QLFC_CND_CN='없음')]
        o = m.ontong(W(json.dumps({'searchResult': {'youthpolicy': L}})), T); s.assertEqual([(x['번호'], x['대상']) for x in o], [('9', '19~39세 / 1인가구'), ('5', '19~39세 / 없음')])
    def test_목록이_비면_실패로_알린다(s):
        for f in (m.mods, m.nafi, m.incheon, m.kihf): s.assertRaises(RuntimeError, f, W('<html></html>'), T)
class 고르기(unittest.TestCase):
    def ok(s, **k): return g.why_not(it(**k), T)
    def test_올린다(s):
        s.assertEqual(s.ok(), ''); s.assertEqual(s.ok(제목='이사비 지원', 대상='1인가구'), ''); s.assertEqual(s.ok(출처='서울 1인가구 포털', 제목='요리 교실'), '')
        s.assertEqual(s.ok(유형='주거', 제목='청년 매입임대 입주자 모집', 게시일='2026-12-28', 접수마감=''), '')
    def test_올리지_않는다(s):
        for k in (dict(제목='이사비 지원', 대상='', 출처='전국 가족센터'), dict(제목='신혼부부 이사비 지원', 대상=''), dict(제목='장애인 이동 지원', 대상=''), dict(접수마감='2026-12-28'), dict(제목='1인가구 연구 참여자 모집'), dict(유형='주거', 제목='10년 공공임대 모집', 게시일='2026-12-28'), dict(사라짐='2026-12-29'),
                  dict(유형='주거', 제목='청년주택 모집', 게시일='2026-11-01', 접수마감=''), dict(유형='정책·통계', 게시일='2026-09-01'), dict(대기사유=['접수 날짜가 없어 지난 글인지 확인 필요'])): s.assertNotEqual(s.ok(**k), '', k)
    def test_넓힌_대상(s):
        for t in ('소형가구 관리비 지원', '중장년 건강검진 지원', '홀로 사는 어르신 반찬 배달'): s.assertEqual(s.ok(제목=t, 대상='', 출처='전국 가족센터'), '', t)
        s.assertEqual(s.ok(유형='주거', 제목='국민임대 예비입주자 모집', 게시일='2026-12-28'), '')
    def test_대상_이름표(s):
        f = lambda *a: g.tags(*a)
        s.assertEqual(f('1인가구 상담', '19~39세 청년'), ['1인가구', '청년']); s.assertEqual(f('독거노인 도시락'), ['1인가구', '노년']); s.assertEqual(f('행복주택 모집', '', '', '주거'), ['소형가구'])
        s.assertEqual(f('공공근로', '1인 가구 기준 중위소득 60% 이하'), []); s.assertEqual(f('신중년 일자리'), ['중장년']); s.assertEqual(f('기타 모임', '40~50대,60대 이상'), ['중장년', '노년'])
    def test_지도_이름(s):
        s.assertEqual([g.place(v) for v in ('전남 서구', '전남광주통합특별시 광산구', '인천광역시 중구', '전남 강진군')], ['전남·광주 광주서구', '전남·광주 광주광산구', '인천', '전남·광주 강진군'])
    def test_제목의_시군구를_먼저_쓴다(s):
        f = lambda t, a, o='', src='온통청년': g.area_of(it(제목=t, 지역=a, 기관=o, 출처=src))
        s.assertEqual([f('서산시 청년 이사비', '충남 태안군'), f('만원임대주택', '전국', '전남광주통합특별시 화순군'), f('도봉구청 <2027 지원>', '서울', '', '청년몽땅정보통'), f('청년 다시 시작', '경기')], ['충남 서산시', '전남·광주 화순군', '서울 도봉구', '경기'])
    def test_지난_행사와_헷갈리는_낱말(s):
        old = dict(출처='경기도 1인가구 포털', 접수시작='', 접수마감='')
        s.assertTrue(s.ok(게시일='2026-11-04', **old)); s.assertEqual(s.ok(게시일='2026-12-28', **old), ''); s.assertTrue(s.ok(제목='1인가구 9월 프로그램', 게시일='2026-12-28', **old))
        s.assertEqual(s.ok(제목='청년 1인가구 중개보수료 감면'), ''); s.assertTrue(s.ok(제목='1인가구 모임 [온라인 마감]'))
    def test_지역과_대상_정리(s):
        s.assertEqual([g.place(v) for v in ('경상남도', '대전 대전시', '', '서울 강북구', '부산광역시')], ['경남', '대전', '전국', '서울 강북구', '부산']); s.assertEqual(g.tidy('19~39세 / - / -'), '19~39세')
    def test_날짜_없는_같은_글은_날짜_있는_글에_양보한다(s):
        o = g.choose({'a': it(), 'b': it(번호='2', 접수시작='', 접수마감='', 처음봄='2026-12-29 23:59')}, T)[0]; s.assertEqual(len(o), 1); s.assertTrue(o[0]['z'])
    def test_이컴퓨터가_보낸_소식을_합친다(s):
        import tempfile, os
        b, site = g.BASE, g.SITE
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, '틀.html'), 'w', encoding='utf-8').write('/*자료*/null'); json_ = {'p': it(번호='9', 제목='1인가구 요리교실', 지역='충남 아산시'), 'q': it(번호='8', 제목='1인가구 지난 교실', 접수마감='2026-12-28')}
            with open(os.path.join(d, '이컴퓨터.json'), 'w', encoding='utf-8') as f: json.dump(json_, f)
            g.BASE, g.SITE = d, os.path.join(d, '홈페이지')
            try: o, _ = g.build({'a': it()}, '2026-12-29 10:00', T)
            finally: g.BASE, g.SITE = b, site
        s.assertEqual(sorted(x['title'] for x in o), ['1인가구 요리교실', '청년 1인가구 이사비 지원'])
    def test_더_최근에_확인한_쪽을_쓴다(s):
        a = {'1': dict(확인='2026-12-30 09:40', n='깃허브'), '2': dict(확인='2026-12-29 09:40', n='깃허브'), '3': dict(확인='2026-12-29 09:40', 사라짐='2026-12-30 09:40', n='깃허브')}
        b = {'1': dict(확인='2026-12-30 09:20', n='컴퓨터'), '2': dict(확인='2026-12-30 09:20', n='컴퓨터'), '3': dict(확인='2026-12-30 09:20', n='컴퓨터'), '4': dict(확인='2026-12-30 09:20', n='컴퓨터')}
        s.assertEqual([x['n'] for x in g.join(a, b).values()], ['깃허브', '컴퓨터', '깃허브', '컴퓨터'])
    def test_다른_구의_같은_이름은_둘_다_올린다(s): s.assertEqual(len(g.choose({'a': it(지역='인천 서해구'), 'b': it(번호='2', 지역='인천 검단구')}, T)[0]), 2)
    def test_사람이_정한_것이_이긴다(s):
        x = it(제목='이사비 지원'); s.assertEqual(g.why_not(x, T, up={'온통청년:1'}), ''); s.assertTrue(g.why_not(it(), T, down={'온통청년:1'})); s.assertTrue(g.why_not(it(접수마감='2026-12-01'), T, up={'온통청년:1'}))
    def test_어긋난_날짜는_옮기지_않는다(s):
        k = g.card(it(대기사유=['날짜 확인 필요: 목록과 다름'])); s.assertEqual((k['a'], k['z']), ('', ''))
    def test_공고_마감일은_접수로_적지_않는다(s):
        s.assertTrue(g.card(it(유형='주거', 접수시작=''))['notice']); s.assertFalse(g.card(it(유형='주거'))['notice'])
    def test_긴_조건은_자르지_않고_비운다(s): s.assertEqual(g.card(it(대상='가' * 91))['who'], '')
    def test_같은_소식은_하나만(s):
        o, no = g.choose({'a': it(), 'b': it(번호='2', 제목='[서울] 청년 1인가구 이사비 지원')}, T); s.assertEqual((len(o), len(no)), (1, 1))
    def test_화면에_나쁜_글이_들어가도_안전하다(s):
        import os, tempfile
        d = tempfile.mkdtemp(); keep = g.SITE; g.SITE = d
        try:
            g.build({'a': it(제목='1인가구 </script><b>')}, '2026-12-29 09:20', T)
            with open(os.path.join(d, 'index.html'), encoding='utf-8') as f: h = f.read()
        finally: g.SITE = keep
        s.assertNotIn('</script><b>', h); s.assertEqual(h.count('</script>'), 2)
    def test_본문의_접수_날짜를_읽는다(s):
        from 출처_추가 import span
        for t, p, v in [('접수기간: 2027. 1. 6.(수) ~ 1. 8.(금) 9:00~16:00', '2026-12-07', ('2027-01-06', '2027-01-08')), ('접수기간 : 26. 12. 8.(화) ~ 16.(수), 마감일', '2026-12-08', ('2026-12-08', '2026-12-16')),
                        ('접수일시: 12. 28.(월) 9:00 ~ 16:00', '2026-12-23', ('2026-12-28', '2026-12-28')), ('신청기간: 1월 4일(월)부터 선착순', '2026-12-23', ('2027-01-04', '')), ('접수기간 : 12. 28.(월) ~ 1. 5.(화)', '2026-12-23', ('2026-12-28', '2027-01-05')),
                        ('*접수일: 12월 28일(월) - 방문접수: 오전 9시 30분~12시', '2026-12-24', ('2026-12-28', '2026-12-28')), ('접수기간: 13. 40.', '2026-12-23', ('', '')), ('신청기간 : 추후 공지', '2026-12-23', ('', '')), ('접수기간: 1. 6.', '', ('', ''))]: s.assertEqual(span(t, p), v, t)
    def test_노인기관은_어르신이_신청하는_글만(s):
        from 출처_추가 import Senior
        f = Senior().search
        for t in ('2027년 상반기 강남아카데미 접수 안내', '평생교육프로그램 수강생 추가 모집 안내', '2027년 노인역량활용사업 참여자 모집'): s.assertTrue(f(t), t)
        for t in ('논현시니어칼리지 강사모집 공고', '신규 봉사단원 모집', '경로식당 세척원(장애인 근로자) 모집', '참여자 발표', '구립청소년독서실 근무자 모집 공고', '프로그램 대기자 접수 종료 안내', '1월 영화 상영표 안내'): s.assertFalse(f(t), t)
    def test_출처로_대상을_안다(s):
        a = it(출처='강남노인종합복지관', 유형='행사·강좌', 제목='강남아카데미 접수 안내', 대상=''); b = it(출처='서울시50플러스재단', 유형='행사·강좌', 제목='바리스타 2급 자격과정', 대상='')
        s.assertEqual((g.to(a), g.to(b)), (['노년'], ['중장년'])); s.assertEqual((g.why_not(a, T), g.why_not(b, T)), ('', ''))
    def test_두_달을_적은_제목(s):
        o = dict(출처='서울노인복지센터', 유형='행사·강좌', 게시일='2026-12-28', 접수시작='', 접수마감='')
        s.assertEqual(s.ok(제목='1-2월 체력단련실 참여자 모집', **o), ''); s.assertTrue(s.ok(제목='8-9월 체력단련실 참여자 모집', **o)); s.assertTrue(s.ok(제목='3월 체력단련실 참여자 모집', **o))
    def test_강좌_상세와_맞춰_본다(s):
        from 출처_추가 import lecture
        X = lambda: it(출처='서울시50플러스재단', 유형='행사·강좌', 접수시작='2026-12-15', 접수마감='2027-01-29', 비용='45,000원', 대기사유=[])
        a = X(); lecture(a, '모집기간 2026-12-15 10:00 ~ 2026-12-29 23:59 정원 227 추가비용 없음 강좌 타입 유료'); s.assertEqual((g.card(a)['z'], a['비용']), ('', '45,000원'))
        b = X(); lecture(b, '모집기간 2026-12-15 10:00 ~ 2027-01-29 17:00 추가비용 재료비 150,000원 강좌 타입 유료'); s.assertEqual((g.card(b)['z'], b['비용']), ('2027-01-29', '45,000원 (추가 비용 있음)'))
if __name__ == '__main__': unittest.main()
