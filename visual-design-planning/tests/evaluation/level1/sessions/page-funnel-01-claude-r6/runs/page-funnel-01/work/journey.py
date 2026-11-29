S=['가입','첫 책 열람','체험 시작','체험 중','체험 종료 도달','구독 판단·첫 결제']
R=[('로그 도달 수','EV-01',[('19,266',1),('11,646',1),('이벤트 없음',0),('이벤트 없음',0),('5,129',1),('3,308',1)]),
   ('관찰된 막힘','EV-03',[('과업에 없음',0),('홈 카드 혼동·검색 재시도|P01·P02·P05·P10',1),('카드·결제 시점 불명|P01·P03·P08·P12',1),('종료일 못 찾음|P02·P03·P09',1),('서재 막힌 줄 알고 종료|P03·P06',1),('월·연 가격 환산 못 함|P02·P03·P05·P06·P12',1)]),
   ('티켓 표본','EV-04',[('계정 전환 2건',1),('검색 8건',1),('카드 등록 막힘 3건',1),('7일·14일 혼동 2건',1),('종료 알림 못 받음 3건',1),('월·연 차이 문의 3건',1)])]
x0,cw,y0,rh=130,135,60,74
W=x0+cw*len(S)+10;H=y0+rh*len(R)+60
o=[f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="무료 체험 경로의 단계별 근거 지도" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">']
for i,s in enumerate(S):
    x=x0+cw*i
    o.append(f'<path d="M{x+2} 14 h{cw-16} l12 16 l-12 16 h-{cw-16} l10 -16 z" fill="{"#165855" if i>=2 else "#4a5a54"}"/>')
    o.append(f'<text x="{x+cw/2}" y="35" font-size="12" font-weight="700" fill="#fff" text-anchor="middle">{s}</text>')
for j,(name,ev,cells) in enumerate(R):
    y=y0+rh*j
    o.append(f'<text x="8" y="{y+30}" font-size="12" font-weight="700" fill="#16201c">{name}</text><text x="8" y="{y+46}" font-size="10.5" fill="#7a8984">{ev}</text>')
    for i,(t,on) in enumerate(cells):
        x=x0+cw*i
        o.append(f'<rect x="{x+4}" y="{y+6}" width="{cw-8}" height="{rh-12}" rx="8" fill="{"#e6f0ec" if on else "#f4f6f4"}" stroke="{"#165855" if on else "#b9c4bf"}" {"" if on else "stroke-dasharray=\"4 3\""}/>')
        parts=t.split('|')
        o.append(f'<text x="{x+cw/2}" y="{y+(32 if len(parts)>1 else 41)}" font-size="11" text-anchor="middle" fill="{"#16201c" if on else "#7a8984"}">{parts[0]}</text>')
        if len(parts)>1:
            o.append(f'<text x="{x+cw/2}" y="{y+50}" font-size="10" text-anchor="middle" fill="#4a5a54">{parts[1]}</text>')
ly=y0+rh*len(R)+14
o.append(f'<rect x="10" y="{ly}" width="16" height="12" rx="3" fill="#e6f0ec" stroke="#165855"/><text x="32" y="{ly+11}" font-size="11" fill="#4a5a54">대상 집단 기록 있음(A·B)</text>')
o.append(f'<rect x="220" y="{ly}" width="16" height="12" rx="3" fill="#f4f6f4" stroke="#b9c4bf" stroke-dasharray="4 3"/><text x="242" y="{ly+11}" font-size="11" fill="#4a5a54">근거 없음 — 채우지 않음</text>')
o.append(f'<text x="420" y="{ly+11}" font-size="11" fill="#7a8984">로그 칸은 같은 사람을 따라간 수가 아닌 6개월 도달 수 합. 단계 순서는 추출본 정의와 녹취 과업 순서를 합친 가정한 구조.</text>')
o.append('</svg>')
open('/home/claude/eval9/ws-E2/runs/page-funnel-01/work/journey.svg','w').write('\n'.join(o))
