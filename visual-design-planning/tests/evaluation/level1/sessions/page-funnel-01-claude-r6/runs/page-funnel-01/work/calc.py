import csv,collections,sys
M='/home/claude/eval9/ws-E2/materials/'
d=collections.defaultdict(int); dm={}
for r in csv.DictReader(open(M+'amplitude_funnel_2025-05_2025-10.csv')):
    u=int(r['users']); d[(r['channel'],r['step'])]+=u; dm[(r['month'],r['channel'],r['step'])]=u
    d[('ALL',r['step'])]+=u
steps=['signup','first_book','trial_end','subscribe']
for ch in ['ALL','organic_search','paid_social','referral','content_blog']:
    v=[d[(ch,s)] for s in steps]
    print(ch,v,'fb/su=%.1f%% te/fb=%.1f%% sub/te=%.1f%% sub/su=%.1f%%'%(100*v[1]/v[0],100*v[2]/v[1],100*v[3]/v[2],100*v[3]/v[0]))
print('share of signup', {ch:round(100*d[(ch,'signup')]/d[('ALL','signup')],1) for ch in ['organic_search','paid_social','referral','content_blog']})
months=sorted({k[0] for k in dm})
for m in months:
    v=[sum(dm[(m,c,s)] for c in ['organic_search','paid_social','referral','content_blog']) for s in steps]
    print(m,v,'sub/su=%.1f%% te/su=%.1f%% sub/te=%.1f%%'%(100*v[3]/v[0],100*v[2]/v[0],100*v[3]/v[2]))
# ranges per channel monthly sub/su
for ch in ['organic_search','paid_social','referral','content_blog']:
    r=[dm[(m,ch,'subscribe')]/dm[(m,ch,'signup')]*100 for m in months]
    print(ch,'monthly sub/su range %.1f-%.1f'%(min(r),max(r)))
# tickets
t=list(csv.DictReader(open(M+'support_tickets_sample.csv')))
print(len(t), collections.Counter(x['category'] for x in t))
print(collections.Counter(x['body_excerpt'] for x in t).most_common())
print(collections.Counter(x['opened_at'][:7] for x in t))
s=list(csv.DictReader(open(M+'survey_responses_sample.csv')))
print(len(s), collections.Counter(x['plan'] for x in s))
print('Q2xplan',collections.Counter((x['Q2'],x['plan']) for x in s))
out=[x['respondent_id'] for x in s if not('2025-03-02'<=x['submitted_at'][:10]<='2025-03-20')]
print('outside period',len(out),out)
non=[x for x in s if x['plan'] in('무료','체험 종료')]
print('nonsub',len(non),collections.Counter(x['Q6'] or '(무응답)' for x in non))
print('all Q6',collections.Counter(x['Q6'] or '(무응답)' for x in s))
for q in ['Q3','Q4','Q5']:
    for g,grp in [('nonsub',non),('all',s)]:
        vals=[int(x[q]) for x in grp if x[q]]
        print(q,g,len(vals),round(sum(vals)/len(vals),2),collections.Counter(vals))
for p in ['무료','체험 종료','월 구독','연 구독']:
    g=[x for x in s if x['plan']==p]
    print(p,'Q5 mean',round(sum(int(x['Q5']) for x in g)/len(g),2),'Q4',round(sum(int(x['Q4']) for x in g)/len(g),2),'Q3',round(sum(int(x['Q3']) for x in g)/len(g),2), collections.Counter(x['Q8'] or '-' for x in g), collections.Counter(x['Q7'] for x in g))
