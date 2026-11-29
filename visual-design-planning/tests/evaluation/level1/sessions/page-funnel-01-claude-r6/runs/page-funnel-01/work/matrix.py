# generate usability code matrix svg
P=[('P01','무료',['C1','C5','C7']),('P02','무료',['C2','C3','C7']),('P05','무료',['C3','C5','C7']),('P08','무료',['C1']),('P10','무료',['C7']),('P12','무료',['C1','C3','C6']),
   ('P03','체험 종료 후 미구독',['C1','C2','C3','C4']),('P06','체험 종료 후 미구독',['C3','C4']),('P09','체험 종료 후 미구독',['C2','C6']),
   ('P04','월 구독',['C9']),('P07','월 구독',['C10']),('P11','월 구독',['C9'])]
C=[('C1','과금 조건','카드·결제 시점'),('C2','종료일','남은 기간'),('C3','가격 단위','월·연 비교'),('C4','종료 후','서재 유지'),('C5','무료 범위','몇 권·어디까지'),('C6','구독 가치','혜택·읽을 양'),('C7','탐색','홈·검색'),('C9','동기화','기기 전환'),('C10','결제 수단','변경·실패')]
x0,cw,y0,rh=200,72,96,28
W=x0+cw*len(C)+20; H=y0+rh*len(P)+70
o=[f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="사용성 테스트 12명 × 막힘 코드 매트릭스" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">']
o.append(f'<rect x="{x0}" y="{y0}" width="{cw*4}" height="{rh*9}" fill="#e6f0ec"/>')
for i,(cid,a,b) in enumerate(C):
    cx=x0+cw*i+cw/2
    o.append(f'<text x="{cx}" y="44" font-size="12" font-weight="700" text-anchor="middle" fill="#16201c">{a}</text>')
    o.append(f'<text x="{cx}" y="60" font-size="10.5" text-anchor="middle" fill="#4a5a54">{b}</text>')
    n=sum(1 for p in P if cid in p[2])
    o.append(f'<text x="{cx}" y="82" font-size="11" text-anchor="middle" fill="#7a8984">{n}명</text>')
o.append(f'<text x="{x0+cw*2}" y="20" font-size="11" font-weight="700" text-anchor="middle" fill="#165855">체험 판단 구간(C1~C4)</text>')
for j,(pid,grp,codes) in enumerate(P):
    y=y0+rh*j
    o.append(f'<text x="10" y="{y+18}" font-size="12" font-weight="700" fill="#16201c">{pid}</text>')
    o.append(f'<text x="44" y="{y+18}" font-size="11" fill="#4a5a54">{grp}</text>')
    for i,(cid,a,b) in enumerate(C):
        x=x0+cw*i
        on=cid in codes
        o.append(f'<rect x="{x+6}" y="{y+5}" width="{cw-12}" height="{rh-10}" rx="4" fill="{"#165855" if on else "#ffffff"}" stroke="#dfe6e2"/>')
    if j in (5,8):
        o.append(f'<line x1="6" x2="{W-10}" y1="{y+rh}" y2="{y+rh}" stroke="#7a8984" stroke-dasharray="4 3"/>')
ly=y0+rh*len(P)+24
o.append(f'<rect x="10" y="{ly}" width="16" height="12" rx="3" fill="#165855"/><text x="32" y="{ly+11}" font-size="11" fill="#4a5a54">해당 막힘의 발화 또는 관찰 기록 있음(EV-03, 타임코드는 부록)</text>')
o.append(f'<rect x="10" y="{ly+20}" width="16" height="12" rx="3" fill="#fff" stroke="#dfe6e2"/><text x="32" y="{ly+31}" font-size="11" fill="#4a5a54">기록 없음(없었다는 뜻이 아니라 요약에 나오지 않음)</text>')
o.append('</svg>')
open('/home/claude/eval9/ws-E2/runs/page-funnel-01/work/matrix.svg','w').write('\n'.join(o))
