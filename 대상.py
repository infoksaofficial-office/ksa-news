# -*- coding: utf-8 -*-
"""소식의 대상을 가린다: 1인가구, 소형가구, 청년, 중장년, 노년. 제목과 원문의 대상 칸에 적힌 말만 근거로 쓴다."""
import re
SOLO = re.compile(r'1\s*인\s*(?:가구|세대|청년|여성|어르신|중장년)|일인가구|나\s*홀로|홀로\s*(?:사는|어르신|노인)|홀로사는|홀몸|혼자\s*사는|독거|고립|은둔|고독사|외로움|기지개센터|자취')
SMALL = re.compile(r'소형\s*(?:가구|주택|평형|임대)|1\s*[~∼,·‧]\s*2\s*인|2\s*인\s*(?:이하|가구)|소규모\s*가구|원룸|도시형\s*생활')
RENT = re.compile(r'행복주택|국민임대|영구임대|통합공공임대|매입임대|전세임대|고령자\s*복지주택')      # 1~2인 가구도 신청하는 공공임대. 세대원 수별 면적 제한은 공고문에 있다
YOUNG = re.compile(r'청년|대학생|기숙사|사회초년생|자립준비')
MIDDLE = re.compile(r'중장년|신중년|장년|중년|[45]0\s*대|4050|5060|50\s*플러스|50\+|베이비\s*부머')
OLD = re.compile(r'어르신|노인|고령|시니어|노년|장노년|노후(?!\s*준비)|경로|독거|홀몸|[67][05]세\s*이상|[6-8]0\s*대')
FAMILY = re.compile(r'신혼|예비부부|결혼|출산|출생|임신|임산부|산모|산후|신생아|난임|양육|아이맘|육아|보육|돌봄교실|자녀|영유아|유아|아동|어린이|초등|청소년|학부모|한부모|조손|아이돌봄|미리내집')
GROUP = re.compile(r'유공자|보훈|참전|장애인|다문화|북한이탈|탈북|결혼이민|외국인|농업인|어업인|농어업|농어촌|축산|임업|군\s*장병|제대군인|소상공인|기업체|기업\s*지원|사업주|사업자|가맹점|시설\s*운영|경로당|종사자|유족|부부|수행기관|공모|농민|농어민|병역|북한|장제|장례|화장\s*장려|효행|봉양|부양|가족\s*돌봄|돌봄\s*가족|간병|교복|생리용품|결핵|한센|피폭|원폭|고엽제|진폐|반려|동물')
OLD_SRC = ('대한노인회 서울시연합회', '서울노인복지센터', '강남노인종합복지관', '논현노인종합복지관', '압구정노인복지관', '역삼노인복지관', '강남시니어플라자', '인천노인종합문화회관', '포항시노인복지회관')     # 글 전체가 어르신 대상인 기관
MIDDLE_SRC = ('서울시50플러스재단', '고용24 중장년내일센터')
GIVE = re.compile(r'지원(?!센터|관\b|청)|수당|바우처|월세|이사비|보증금|보증료|이자|응시료|장려금|급여|돌봄|임대|할인|감면|무료|검진|상담|모집|신청|접수|배달|도시락|안부|수리|개선')
INCOME = re.compile(r'[12]\s*인\s*가구[^/]{0,14}(?:소득|중위|기준|이하|원)')        # 소득 기준을 설명하는 「1인 가구」는 대상이 아니다
def who_of(s): return INCOME.sub(' ', s)
def tags(title, who='', src='', kind='', solo=False):
    """근거가 있는 대상만 돌려준다. 하나도 없으면 빈 목록."""
    s = title + ' ' + who_of(who); o = []
    if solo or SOLO.search(s): o.append('1인가구')
    if SMALL.search(s) or kind == '주거' and RENT.search(title): o.append('소형가구')
    if YOUNG.search(s) or src in ('온통청년', '청년몽땅정보통', '청년재단', '인천청년포털'): o.append('청년')
    if MIDDLE.search(s) or src in MIDDLE_SRC: o.append('중장년')
    if OLD.search(s) or src in OLD_SRC: o.append('노년')
    return o
class Support:
    """게시판 제목 고르기: 1인가구 낱말이 있거나, 소형가구·청년·중장년·노년 지원 글이면 고른다."""
    def __init__(s, base): s.base = base; s.pattern = base.pattern
    def search(s, t): return bool(s.base.search(t) or SMALL.search(t) or tags(t) and GIVE.search(t) and not FAMILY.search(t) and not GROUP.search(t))
