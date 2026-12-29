#!/usr/bin/env python3
"""루트 README 의 그래프 2개. 2단계 원자료(results/)에서만 만든다. 외부 라이브러리를 쓰지 않는다.

    python3 scripts/plot-readme.py [그림폴더]      # 기본: docs/assets/readme

  size-vs-mix   results/app_type.csv, app_base.csv   1MB SNAPSHOT 만 / DRAW 90% 혼합의 처리량
  ring-split    results/exp-app-shmring30/           클라이언트 수별 처리량, shm 요청 링 공유 / 클라이언트별
GitHub 의 밝은 화면과 어두운 화면에 맞춰 -light.svg, -dark.svg 를 따로 쓴다.
실행별 처리량(요청 수 합 / 가장 긴 elapsed_s)과 중앙값은 plot-app.py, compare-app.py 와 같은 방법으로 낸다.
"""
import csv
import glob
import os
import statistics
import sys
from collections import defaultdict

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 else 'docs/assets/readme'
IPCS = ['pipe', 'mq', 'shm']
COLOR = {'pipe': '#2a78d6', 'mq': '#eb6834', 'shm': '#1baf7a'}
THEME = {'light': {'bg': '#ffffff', 'ink': '#1f2328', 'sub': '#59636e', 'grid': '#d1d9e0'},
         'dark': {'bg': '#0d1117', 'ink': '#f0f6fc', 'sub': '#9198a1', 'grid': '#3d444d'}}
FONT = "-apple-system,'Segoe UI','Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR',sans-serif"


def throughput(path):
    """(ipc, 클라이언트 수, 동시 요청, DRAW 비율, SNAPSHOT 한 변) -> [실행별 처리량]"""
    out, cs = defaultdict(list), []
    with open(path, newline='') as fh:
        for r in csv.DictReader(fh):
            if r['role'] == 'client':
                cs.append(r)
                continue
            # 서버 줄이 한 실행의 끝이다
            if not cs or len(cs) != int(cs[0]['clients']) or any(c['ipc'] != r['ipc'] or c['run'] != r['run'] for c in cs):
                sys.exit(f'{path}: 짝이 맞지 않는 실행 (run={r["run"]})')
            c = cs[0]
            key = (c['ipc'], int(c['clients']), int(c['inflight']), int(c['draw_pct']), int(c['snap']))
            out[key].append(sum(int(x['n']) for x in cs) / max(float(x['elapsed_s']) for x in cs))
            cs = []
    return out


def text(x, y, s, size, fill, anchor='start', weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def svg(w, h, t, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{title}" font-family="{FONT}">\n<title>{title}</title>\n'
            f'<rect width="{w}" height="{h}" rx="8" fill="{t["bg"]}"/>\n' + '\n'.join(body) + '\n</svg>\n')


def bar(x, y, w, h, fill):
    """왼쪽은 기준선에 붙은 직각, 오른쪽 끝만 둥근 막대"""
    r = 4
    return f'<path d="M{x},{y}h{w - r:.1f}a{r},{r} 0 0 1 {r},{r}v{h - 2 * r}a{r},{r} 0 0 1 -{r},{r}h-{w - r:.1f}z" fill="{fill}"/>'


def size_vs_mix(t, big, mix):
    w, h = 840, 226
    b = []
    panels = [(28, '큰 데이터: 1MB SNAPSHOT만', '클라이언트 1 · 요청/s', big),
              (440, '작은 요청 위주: DRAW 90% 혼합', '클라이언트 4 · 요청/s', mix)]
    for px, head, sub, vals in panels:
        b += [text(px, 36, head, 17, t['ink'], weight=600), text(px, 58, sub, 13, t['sub'])]
        x0, full, top = px + 46, 236, max(vals.values())
        for k, i in enumerate(sorted(IPCS, key=lambda i: -vals[i])):
            y = 82 + k * 42
            bw = full * vals[i] / top
            b += [text(px, y + 16, i, 14, t['ink'], weight=600), bar(x0, y, bw, 22, COLOR[i]),
                  text(x0 + bw + 8, y + 16, f'{vals[i]:,.0f}', 14, t['ink'])]
        b.append(f'<path d="M{x0},74V196" stroke="{t["grid"]}" stroke-width="1"/>')
    return svg(w, h, t, '1MB 응답은 shm이, 작은 요청 위주의 혼합은 pipe가 처리량이 가장 높다', b)


def ring_split(t, series):
    """series: [(이름, ipc, 채운 표식인가, {클라이언트 수: 처리량})]"""
    w, h, x0, x1, y0, y1, top = 840, 400, 64, 600, 352, 56, 350000
    xs = {c: x0 + 28 + k * (x1 - x0 - 56) / 3 for k, c in enumerate((1, 2, 4, 8))}

    def yy(v):
        return y0 - (y0 - y1) * v / top
    b = [text(20, 30, '처리량 (요청/s)', 13, t['sub'])]
    for v in range(0, top + 1, 50000):
        b += [f'<path d="M{x0},{yy(v):.1f}H{x1}" stroke="{t["grid"]}" stroke-width="1"/>',
              text(x0 - 10, yy(v) + 4, f'{v // 1000}K' if v else '0', 12, t['sub'], 'end')]
    for c, x in xs.items():
        b.append(text(x, y0 + 22, f'{c}', 13, t['sub'], 'middle'))
    b.append(text((x0 + x1) / 2, y0 + 42, '동시 클라이언트 수', 13, t['sub'], 'middle'))
    for name, ipc, solid, vals in series:
        pts = [(xs[c], yy(vals[c])) for c in xs]
        d = 'M' + 'L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
        b.append(f'<path d="{d}" fill="none" stroke="{COLOR[ipc]}" stroke-width="{3 if solid == "main" else 2}" '
                 f'stroke-linejoin="round" stroke-linecap="round"/>')
        for x, y in pts:
            if solid:
                b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{COLOR[ipc]}" stroke="{t["bg"]}" stroke-width="2"/>')
            else:
                b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{t["bg"]}" stroke="{COLOR[ipc]}" stroke-width="2"/>')
        x, y = pts[-1]
        b += [f'<path d="M{x + 10:.1f},{y:.1f}H{x1 + 16}" stroke="{COLOR[ipc]}" stroke-width="2"/>',
              text(x1 + 24, y + 5, f'{name}  {vals[8]:,.0f}', 14, t['ink'], weight=600 if solid == 'main' else 400)]
    return svg(w, h, t, 'shm 요청 링을 클라이언트마다 나누면 클라이언트 2개 이상에서 처리량이 가장 높다', b)


def main():
    med = statistics.median
    ty, ba = throughput('results/app_type.csv'), throughput('results/app_base.csv')
    big = {i: med(ty[(i, 1, 16, 0, 1024)]) for i in IPCS}
    mix = {i: med(ba[(i, 4, 16, 90, 256)]) for i in IPCS}

    runs = defaultdict(list)
    for d in glob.glob('results/exp-app-shmring30/*-pcore-*'):
        design = os.path.basename(d).split('-')[0]
        for (ipc, c, *_), v in throughput(os.path.join(d, 'app_clients.csv')).items():
            runs[design, ipc, c] += v
    get = lambda design, ipc: {c: med(runs[design, ipc, c]) for c in (1, 2, 4, 8)}  # noqa: E731
    series = [('pipe', 'pipe', True, get('shared', 'pipe')), ('mq', 'mq', True, get('shared', 'mq')),
              ('shm · 공유 링', 'shm', False, get('shared', 'shm')), ('shm · 클라이언트별 링', 'shm', 'main', get('per', 'shm'))]

    os.makedirs(OUT, exist_ok=True)
    for mode, t in THEME.items():
        for name, body in (('size-vs-mix', size_vs_mix(t, big, mix)), ('ring-split', ring_split(t, series))):
            with open(os.path.join(OUT, f'{name}-{mode}.svg'), 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(body)
    print('1MB:', {k: round(v) for k, v in big.items()}, ' 혼합:', {k: round(v) for k, v in mix.items()})
    for name, _, _, v in series:
        print(name, {c: round(x) for c, x in v.items()}, '실행 수', len(runs['shared', 'shm', 8]))


if __name__ == '__main__':
    main()
