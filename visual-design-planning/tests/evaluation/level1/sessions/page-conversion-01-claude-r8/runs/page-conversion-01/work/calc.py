import csv,collections,sys
m='/home/claude/eval12/ws-E2/materials/'
rows=list(csv.DictReader(open(m+'amplitude_funnel_2025-05_2025-10.csv')))
tot=collections.defaultdict(int); ch=collections.defaultdict(int); mo=collections.defaultdict(int)
for r in rows:
    u=int(r['users']); tot[r['step']]+=u; ch[(r['channel'],r['step'])]+=u; mo[(r['month'],r['step'])]+=u
print('total',dict(tot))
s=tot
print('fb/su %.3f te/fb %.3f sub/te %.3f sub/su %.4f'%(s['first_book']/s['signup'],s['trial_end']/s['first_book'],s['subscribe']/s['trial_end'],s['subscribe']/s['signup']))
for c in ['organic_search','paid_social','referral','content_blog']:
    g=lambda st:ch[(c,st)]
    print(c,g('signup'),g('first_book'),g('trial_end'),g('subscribe'),'fb/su %.3f te/fb %.3f sub/te %.3f sub/su %.3f'%(g('first_book')/g('signup'),g('trial_end')/g('first_book'),g('subscribe')/g('trial_end'),g('subscribe')/g('signup')))
for mm in sorted({r['month'] for r in rows}):
    g=lambda st:mo[(mm,st)]
    print(mm,g('signup'),g('first_book'),g('trial_end'),g('subscribe'),'te/fb %.3f sub/te %.3f sub/su %.4f'%(g('trial_end')/g('first_book'),g('subscribe')/g('trial_end'),g('subscribe')/g('signup')))
t=list(csv.DictReader(open(m+'support_tickets_sample.csv')))
print(len(t),collections.Counter(x['category'] for x in t))
print('unique bodies',len({x['body_excerpt'] for x in t}))
for b,n in collections.Counter(x['body_excerpt'] for x in t).most_common(): print(n,b)
print(collections.Counter(x['screen'] for x in t))
sv=list(csv.DictReader(open(m+'survey_responses_sample.csv')))
print(len(sv))
print('outside 03-02..03-20',[x['respondent_id']+' '+x['submitted_at'][:10] for x in sv if not ('2025-03-02'<=x['submitted_at'][:10]<='2025-03-20')])
print('Q4==Q3-1',all(int(x['Q4'])==int(x['Q3'])-1 for x in sv))
print(collections.Counter((x['plan'],x['Q2']) for x in sv))
print('Q6',collections.Counter(x['Q6'] or '(무응답)' for x in sv))
print('Q6 by plan',collections.Counter((x['plan'],x['Q6'] or '-') for x in sv))
print('Q8',collections.Counter(x['Q8'] or '(빈칸)' for x in sv))
print('Q8 by plan',collections.Counter((x['plan'],x['Q8'] or '-') for x in sv))
import statistics as st
for p in ['무료','체험 종료','월 구독','연 구독']:
    g=[x for x in sv if x['plan']==p]
    print(p,len(g),'Q3 %.2f Q4 %.2f Q5 %.2f Q1 %.2f'%tuple(st.mean(int(x[q]) for x in g) for q in ['Q3','Q4','Q5','Q1']))
print('all Q3 %.2f Q4 %.2f Q5 %.2f'%tuple(st.mean(int(x[q]) for x in sv) for q in ['Q3','Q4','Q5']))
print(collections.Counter(x['Q4'] for x in sv))
