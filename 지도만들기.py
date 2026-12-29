# -*- coding: utf-8 -*-
"""행정동 경계(vuski/admdongkor, 원자료 통계청 SGIS)를 시도·시군구 지도 자료 화면자료/map.js로 바꾼다. 행정구역이 바뀔 때만 돌린다.
실행: python -X utf8 지도만들기.py <HangJeongDong_ver*.geojson>"""
import json, math, os, re, sys, collections
import numpy as np, shapely
from shapely.geometry import shape
from shapely.affinity import translate
SHORT = {'서울특별시': '서울', '부산광역시': '부산', '대구광역시': '대구', '인천광역시': '인천', '대전광역시': '대전', '울산광역시': '울산', '세종특별자치시': '세종', '경기도': '경기', '강원특별자치도': '강원', '충청북도': '충북', '충청남도': '충남', '전북특별자치도': '전북', '전남광주통합특별시': '전남·광주', '경상북도': '경북', '경상남도': '경남', '제주특별자치도': '제주'}
GJ = ('동구', '서구', '남구', '북구', '광산구')
def proj(a):                                                      # 넓이를 지키는 시뉴소이드 도법, 단위 100m, 가운데 동경 127.5도
    lo, la = a[:, 0], a[:, 1]; r = 63710.088
    return np.c_[np.radians(lo - 127.5) * np.cos(np.radians(la)) * r, -np.radians(la - 36) * r]
def name(p):
    s, g = SHORT[p['sidonm']], p['sggnm'].strip()
    if s == '세종': return s, '세종시'
    if s == '전남·광주' and g in GJ: return s, '광주' + g
    m = re.match(r'(.+시)(.+구)$', g); return s, m[1] if m else g
def path(g, keep):
    ps = sorted(getattr(g, 'geoms', [g]), key=lambda p: -p.area); out = []
    for i, p in enumerate(ps):
        if i and p.area < keep: continue
        for r in [p.exterior, *[h for h in p.interiors if h.length > 30]]:
            q = np.rint(np.array(r.coords)).astype(int); q = q[np.r_[True, np.any(np.diff(q, axis=0), axis=1)]]
            if len(q) < 4: x, y = q[0]; out.append(f'M{x} {y}h2v2h-2z'); continue
            d = np.diff(q[:-1], axis=0); out.append(f'M{q[0][0]} {q[0][1]}l' + ' '.join(f'{a} {b}' for a, b in d) + 'z')
    return re.sub(r' -', '-', ''.join(out))
def spot(g):                                                      # 이름표 자리: 가장 큰 땅의 안쪽 가운데
    p = max(getattr(g, 'geoms', [g]), key=lambda p: p.area); c = shapely.maximum_inscribed_circle(p, tolerance=5).coords[0]; return [round(c[0]), round(c[1])]
def cut(g, far=False): return shapely.union_all([p for p in g.geoms if (p.bounds[0] < -1900) == far])   # 백령·대청·소청은 인천 확대 화면에서 따로 그린다
def main(src):
    grp = collections.defaultdict(list)
    for f in json.load(open(src, encoding='utf-8'))['features']:
        grp[name(f['properties'])].append(shapely.transform(shape(f['geometry']), proj))
    keys = sorted(grp); G = [shapely.make_valid(shapely.unary_union(shapely.set_precision(grp[k], .05))) for k in keys]
    far = keys.index(('경북', '울릉군')); g = G[far]; print('울릉군 땅 조각', len(g.geoms), [round(v) for v in g.bounds])
    G[far] = shapely.union_all([translate(p, -700 if p.bounds[0] < 3100 else -1050, 0) for p in g.geoms])   # 울릉도·독도는 상자 안으로 당겨 그린다
    print('시군구', len(keys), '점', shapely.get_num_coordinates(G).sum(), '경계 정합', shapely.coverage_is_valid(G))
    nat = shapely.coverage_simplify(G, 4); out = {'sgg': {}, 'sido': {}}
    for s in SHORT.values():
        ix = [i for i, k in enumerate(keys) if k[0] == s]; u = shapely.unary_union([nat[i] for i in ix])
        main_ = shapely.unary_union([G[i] for i in ix if keys[i][1] not in ('울릉군', '옹진군')]); b = main_.bounds; w = max(b[2] - b[0], b[3] - b[1]); tol = max(.4, w / 700)
        fine = shapely.coverage_simplify(G, tol); L = []
        for i in ix: L.append([keys[i][1], path(nat[i], 60), path(cut(fine[i]) if keys[i][1] == '옹진군' else fine[i], 1 if keys[i][1] == '울릉군' else w * w / 60000), spot(G[i]), [round(v) for v in G[i].bounds]])
        out['sgg'][s] = L; out['sido'][s] = [path(u, 60), spot(u), [round(v) for v in b]]
    oj = cut(G[keys.index(('인천', '옹진군'))], True); out['br'] = [path(shapely.simplify(oj, 1.5), 5), [round(v) for v in oj.bounds]]
    dk = max(G[far].geoms, key=lambda p: p.bounds[2]).centroid; out['dok'] = [round(dk.x), round(dk.y)]
    out['box'] = [round(v) for v in shapely.total_bounds(nat)]; out['ul'] = [round(v) for v in G[far].bounds]
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '화면자료', 'map.js'); t = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    with open(p, 'w', encoding='utf-8', newline='\n') as f: f.write('/* 행정구역 경계: 통계청 통계지리정보서비스(SGIS, https://sgis.kostat.go.kr) 공공누리 제1유형, 가공 vuski/admdongkor(https://github.com/vuski/admdongkor) CC BY 4.0. 2026-10-01 기준, 1인가구협회가 시군구로 묶고 단순하게 함. */\nvar KMAP=' + t + ';\n')
    print('크기', os.path.getsize(p) // 1024, 'KB', out['box'], '울릉', out['ul'], '독도', out['dok'], '백령', out['br'][1]); print({k: v[1:] for k, v in out['sido'].items()})
if __name__ == '__main__': main(sys.argv[1])
