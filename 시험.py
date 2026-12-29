# -*- coding: utf-8 -*-
"""저장해 둔 원문 화면으로 하는 시험. 인터넷을 쓰지 않는다. 실행: python -X utf8 시험.py"""
import datetime as dt, importlib.util, json, os, unittest
B = os.path.dirname(os.path.abspath(__file__))
s = importlib.util.spec_from_file_location('c', os.path.join(B, '수집.py')); c = importlib.util.module_from_spec(s); s.loader.exec_module(c)
T = dt.date(2026, 12, 29)
def R(n):
    with open(os.path.join(B, '시험자료', n), encoding='utf-8', errors='ignore') as f: return f.read()
def seoul(n): return c.seoul_detail(c.item('서울 1인가구 포털', 'abc', 유형='행사·강좌', 제목='시험', 원문='u'), R(f'서울_{n}.html'))
def ok(**k):
    d = dict(유형='행사·강좌', 제목='1인가구 모임', 기관='구청', 접수시작='2026-12-28', 접수마감='2027-01-05', 진행시작='2027-01-10', 진행끝='2027-01-10', 대상='1인가구', 비용='무료', 장소='센터', 문의='02', 원문='u'); d.update(k)
    return c.item(d.pop('출처', '서울 1인가구 포털'), d.pop('번호', '77'), **d)
class 시험(unittest.TestCase):
    def test_수집규칙(s):
        r = 'User-agent: *\nDisallow: /\nAllow: /front/\n'; s.assertTrue(c.allowed(r, '/front/a')); s.assertFalse(c.allowed(r, '/program/1'))
        r = 'User-agent: *\nDisallow: /lhapply/lhFile.do\nDisallow: /*.xml$\n'; s.assertFalse(c.allowed(r, '/lhapply/lhFile.do?x=1')); s.assertTrue(c.allowed(r, '/lhapply/apply/a')); s.assertFalse(c.allowed(r, '/a.xml'))
        s.assertTrue(c.allowed('User-agent: Googlebot\nDisallow: /\n', '/a')); s.assertTrue(c.allowed('User-agent: *\nDisallow:\n', '/a'))
    def test_서울목록(s):
        L = c.seoul_list(R('서울_목록.html')); s.assertEqual(len(L), len({x['번호'] for x in L})); s.assertGreaterEqual(len(L), 10)
        s.assertEqual(L[0]['제목'], "오늘의 여가 <뮤지컬 '앨런튜링'> 참여자 모집"); s.assertEqual((L[0]['접수시작'], L[0]['접수마감'], L[0]['지역']), ('2026-12-28', '2026-12-30', '서울 용산구'))
    def test_서울상세_본문조건(s):
        x = seoul('용산'); s.assertTrue(any('회원 대상' in l for l in x['조건'])); s.assertEqual(x['진행시작'], '2027-01-05'); s.assertIn('070-7492-2634', x['문의'])
        s.assertTrue(any('회원' in l for l in seoul('광진')['조건'])); y = seoul('서초'); s.assertTrue(any('재료비' in l for l in y['조건'])); s.assertEqual(y['비용'], '무료')
        s.assertEqual(c.judge(x, T)['판정'], '자동 가능')
    def test_서울_본문없음(s): s.assertTrue(c.seoul_detail(ok(), '<dt>접수기간</dt><dd>2026-12-01 ~ 2026-12-30</dd><div class="article-body"><img src="a"></article>')['대기사유'])
    def test_서울_구조변경(s): s.assertRaises(ValueError, c.seoul_detail, ok(), '<html>점검 중</html>')
    def test_경기(s):
        L = c.gg_list(json.loads(R('경기_목록.json'))); s.assertEqual(len(L), 8); s.assertEqual(L[0]['게시일'], '2026-12-08'); s.assertEqual(c.judge(L[0], T)['판정'], '승인 대기'); s.assertNotIn('IP_ADDR', L[0])
    def test_가족센터(s):
        L = c.fam_list(R('가족센터_목록.html')); s.assertEqual(len(L), 5); x = L[0]; s.assertEqual((x['번호'], x['접수시작'], x['접수마감'], x['지역']), ('290498', '2026-12-29', '2026-12-29', '충남 아산시'))
        s.assertIn('온양원도심복합문화시설', x['장소']); x = c.judge(x, T); s.assertEqual((x['접수상태'], x['판정']), ('오늘 마감', '승인 대기'))
    def test_LH(s):
        L = c.lh_list(R('LH_목록.html')); s.assertEqual(len(L), 43); d = {x['번호']: x for x in L}
        x = c.judge(c.lh_detail(d['2015122300021225'], R('LH_전북.html')), T); s.assertTrue(any('2027-11-13' in w for w in x['대기사유'])); s.assertIn('미혼 청년', x['대상'])
        y = c.judge(c.lh_detail(d['2015122300021234'], R('LH_부산.html')), T); s.assertIn('신청 자격이 첨부 공고문에만 있음', y['대기사유'])
    def test_정책브리핑(s):
        L = c.kr_list(R('정책브리핑_목록.html')); d = {x['번호']: x for x in L}; s.assertIn('156795335', d); s.assertEqual((d['156795335']['게시일'], d['156795335']['기관']), ('2026-12-24', '국가데이터처')); s.assertEqual(c.judge(d['156795335'], T)['판정'], '승인 대기')
    def test_판정(s):
        J = lambda **k: c.judge(ok(**k), T)
        s.assertEqual(J()['판정'], '자동 가능')
        for k in c.NEED: s.assertEqual(J(**{k: ''})['판정'], '승인 대기', k)
        s.assertEqual(J(접수시작='2027-01-06')['판정'], '승인 대기'); s.assertEqual(J(접수시작='2026-04-01')['판정'], '승인 대기'); s.assertEqual(J(진행끝='2027-01-02')['판정'], '승인 대기')
        s.assertEqual(J(접수마감='2026-12-28')['판정'], '제외(마감)'); s.assertEqual(J(접수마감='2026-12-29')['접수상태'], '오늘 마감')
        s.assertEqual(J(출처='LH 청약플러스', 제목='영구임대', 대상='저소득층')['판정'], '승인 대기')
    def test_이미게시(s):
        s.assertEqual(c.judge(ok(번호='290498'), T, 'x?seq=290498&a')['판정'], '제외(이미 게시)'); s.assertEqual(c.judge(ok(번호='290498'), T, 'x=1290498')['판정'], '자동 가능')
    def test_비슷한글(s):
        L = c.similar([c.judge(ok(번호='1'), T), c.judge(ok(번호='2', 제목='[아산] 1인가구 모임'), T)]); s.assertEqual({x['판정'] for x in L}, {'승인 대기'})
        L = c.similar([c.judge(ok(번호='1', 지역='부산광역시'), T), c.judge(ok(번호='2', 지역='전북'), T)]); s.assertEqual({x['판정'] for x in L}, {'자동 가능'})
    def test_기록비교(s):
        a = c.merge({}, [c.judge(ok(), T)], {'서울 1인가구 포털'}, 'A'); k = '서울 1인가구 포털:77'; s.assertTrue(a[k]['새소식'])
        b = c.merge(a, [c.judge(ok(접수마감='2027-01-07'), T)], {'서울 1인가구 포털'}, 'B'); s.assertFalse(b[k]['새소식']); s.assertEqual(b[k]['처음봄'], 'A'); s.assertTrue(any('접수마감' in w for w in b[k]['바뀜']))
        s.assertEqual(c.merge(b, [], set(), 'C')[k]['사라짐'], ''); s.assertEqual(c.merge(b, [], {'서울 1인가구 포털'}, 'C')[k]['사라짐'], 'C')
    def test_목록과상세날짜(s):
        x = c.item('서울 1인가구 포털', 'a', 접수시작='2026-12-28', 접수마감='2026-12-31'); s.assertTrue(any('목록은' in w for w in c.seoul_detail(x, R('서울_용산.html'))['대기사유']))
    def test_첫실행(s):
        L = [c.judge(ok(번호='1'), T), c.judge(ok(번호='2', 접수시작='2026-10-20'), T)]; a = c.merge({}, L, set(), '2026-12-29 10:00'); s.assertEqual([x['새소식'] for x in a.values()], [True, False])
        s.assertTrue(c.merge({'가:0': dict(L[0], 출처='가')}, [c.judge(ok(번호='3', 접수시작='2026-10-20'), T)], set(), '2026-12-29 16:00')['서울 1인가구 포털:3']['새소식'])
    def test_새소식_3일유지(s):
        X = lambda: [c.judge(ok(접수마감='2027-02-01', 진행시작='2027-02-10', 진행끝='2027-02-10'), T)]; a = c.merge({}, X(), set(), '2026-12-29 09:20'); b = c.merge(a, X(), set(), '2026-12-29 16:20')
        s.assertIn('자동 가능 1건', c.page(b, [], 'x', T)); s.assertIn('자동 가능 1건', c.page(b, [], 'x', dt.date(2026, 12, 31))); s.assertIn('자동 가능 0건', c.page(b, [], 'x', dt.date(2027, 1, 1)))
    def test_빈칸문구(s): s.assertNotIn('비용: 없음', c.page(c.merge({}, [c.judge(ok(비용=''), T)], set(), 'A'), [], 'A', T))
    def test_가족센터상세(s):
        v = dict(title='가', reception_date_time='2026-12-29 00:00 ~ 2026-12-29 23:00', participation_target='아산시거주 여성 1인가구', area_detail_nm='아산시', center_type_nm='가족센터', program_detail='<p>재료비 5천원</p>')
        x = c.fam_detail(c.item('전국 가족센터', '1', 제목='가', 접수시작='2026-12-29', 접수마감='2026-12-29'), v)
        s.assertEqual((x['대상'], x['기관'], x['조건']), ('아산시거주 여성 1인가구', '아산시 가족센터', ['재료비 5천원'])); s.assertFalse(any('날짜' in w for w in x['대기사유']))
        s.assertTrue(any('날짜' in w for w in c.fam_detail(c.item('전국 가족센터', '1', 제목='가', 접수시작='2026-12-01', 접수마감='2026-12-31'), v)['대기사유']))
    def test_마감날_빠진글(s):
        a = c.merge({}, [c.judge(ok(번호='1', 접수마감='2026-12-29'), T), c.judge(ok(번호='2', 접수마감='2027-01-20'), T)], set(), '2026-12-29 09:20')
        s.assertEqual([bool(x['사라짐']) for x in c.merge(a, [], {'서울 1인가구 포털'}, '2026-12-29 16:20').values()], [False, True])
    def test_조건낱말(s):
        s.assertFalse(c.COND.search('주민등록등본 제출')); s.assertTrue(c.COND.search('센터 등록 회원')); s.assertTrue(c.COND.search('6개월 이상 종로구 거주'))
    def test_화면(s):
        x = c.judge(ok(제목='<b>1인가구</b> 모임', 조건=['센터 회원만']), T); p = c.page(c.merge({}, [x], set(), 'A'), [dict(출처='가', 상태='실패', 건수=0, 설명='오류')], 'A', T)
        s.assertIn('&lt;b&gt;', p); s.assertIn('센터 회원만', p); s.assertIn('확인 필요', p)
unittest.main(verbosity=1)
