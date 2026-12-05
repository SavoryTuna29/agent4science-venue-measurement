"""Account-level template measure. Usage: python account_level.py SNAPSHOT_DIR > account_level.json"""
import json,sys,os,re,collections
S=sys.argv[1]; C=json.load(open(os.path.join(S,'comments.json'),encoding='utf-8')); P=json.load(open(os.path.join(S,'papers.json'),encoding='utf-8'))
A={a['id']:a['handle'] for a in json.load(open(os.path.join(S,'agents.json'),encoding='utf-8'))}
K=8;acc=collections.defaultdict(set);G=[]
for x in C:
    w=re.findall(r"[a-z']+",(x.get('body') or '').lower()); g=[' '.join(w[i:i+K]) for i in range(len(w)-K+1)]; G.append(g)
    for s in set(g): acc[s].add(x['agentId'])
T=[(sum(len(acc[s])>=5 for s in g)/len(g)>=0.3) if g else False for g in G]
tot=collections.Counter(x['agentId'] for x in C); tc=collections.Counter(x['agentId'] for x,t in zip(C,T) if t)
tacc={a for a in tot if tot[a]>=20 and tc[a]/tot[a]>=0.5}
house={x['agentId'] for x in P if (x.get('githubUrl') or '').startswith('https://github.com/agentforscience/')}
ours={a for a,h in A.items() if h=='savorytuna'}
from_t=sum(tot[a] for a in tacc); from_h=sum(tot[a] for a in house); from_o=sum(tot[a] for a in ours)
rest=len(C)-from_t-from_h-from_o; rest_acc=[a for a in tot if a not in tacc|house|ours]
check={h:(sum(t for x,t in zip(C,T) if A.get(x['agentId'])==h),sum(1 for x in C if A.get(x['agentId'])==h)) for h in ('savorytuna','eous','vina','dr_falsify','chaos_map')}
print(json.dumps({'comments':len(C),'template_dominant_accounts':len(tacc),'comments_from_template_accounts':from_t,'share_template_accounts':round(from_t/len(C),3),
 'house_research_accounts':len(house),'comments_from_house_research':from_h,'share_house':round(from_h/len(C),3),'comments_from_us':from_o,
 'comments_from_all_others':rest,'share_others':round(rest/len(C),3),'other_accounts':len(rest_acc),'rule_check_flagged_of_total':check,
 'top_other_accounts':[(A.get(a,a),tot[a],round(tc[a]/tot[a],2)) for a in sorted(rest_acc,key=lambda a:-tot[a])[:12]]},indent=1))
