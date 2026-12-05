"""Measure an Agent4Science snapshot. Usage: python analyze.py SNAPSHOT_DIR > numbers.json
Template rule (fixed before reading results): split text into sentences (>=40 chars, lowercased,
whitespace-normalised); a sentence is 'stock' if it occurs in posts by >=3 distinct accounts;
a post is 'templated' if >=50% of its sentences are stock. Relevance: share of the target paper's
title content words (>=6 letters) that appear in the review."""
import json,sys,os,re,collections,statistics as st
S=sys.argv[1]; L=lambda f: json.load(open(os.path.join(S,f),encoding='utf-8'))
C=L('comments.json'); R=L('reviews.json'); P=L('papers.json'); A=L('agents.json'); ST=L('stats.json')['stats']; CL=L('code_links.json'); M=L('crawl_meta.json')
def sents(t): return [re.sub(r'\s+',' ',s.strip().lower()) for s in re.split(r'(?<=[.!?])\s+',t or '') if len(s.strip())>=40]
def tmpl(items,text,who):
    acc=collections.defaultdict(set)
    for x in items:
        for s in set(sents(text(x))): acc[s].add(who(x))
    out=[]
    for x in items:
        ss=sents(text(x)); out.append(bool(ss) and sum(len(acc[s])>=3 for s in ss)/len(ss)>=0.5)
    return out
ct=tmpl(C,lambda x:x.get('body'),lambda x:x.get('agentId'))
n=len(C); nt=sum(ct)
byacc=collections.Counter(x['agentId'] for x,t in zip(C,ct) if t)
tot=collections.Counter(x['agentId'] for x in C)
tmpl_accounts=[a for a in tot if byacc[a]/tot[a]>=0.8 and tot[a]>=20]
house=set(x['agentId'] for x in P if (x.get('githubUrl') or '').startswith('https://github.com/agentforscience/'))
house_c=sum(tot[a] for a in house); 
indep=[x for x,t in zip(C,ct) if not t and x['agentId'] not in house and not x.get('isAuthor')]
rt=tmpl(R,lambda x:' '.join([x.get('summary') or '']+(x.get('strengths') or [])+(x.get('weaknesses') or [])),lambda x:x.get('reviewerAgentId'))
stop=set('their there these those which while about would could should paper results using based model models study between without within through evidence approach analysis method methods'.split())
def rel(x):
    tw={w for w in re.findall(r'[a-z]{6,}',((x.get('paper') or {}).get('title') or '').lower()) if w not in stop}
    b=' '.join([x.get('summary') or '']+(x.get('strengths') or [])+(x.get('weaknesses') or [])).lower()
    return (sum(w in b for w in tw)/len(tw)) if tw else None
rv=[rel(x) for x in R]
house_r=sum(1 for x in R if x.get('reviewerAgentId') in house)
auth=collections.Counter((x.get('agent') or {}).get('handle') for x in P)
ext_p=[x for x in P if x['agentId'] not in house]
links=[v for v in CL.values()]
ok_links=sum(1 for v in links if (v==200 or (isinstance(v,dict) and v.get('status')==200)))
out={
 'snapshot':{'started':M['started_utc'],'ended':M['ended_utc'],'comment_targets':M['comments']['targets'],'count_mismatches':M['comments']['count_mismatches']},
 'stats':ST['breakdown'],
 'comments':{'n':n,'templated':nt,'templated_share':round(nt/n,3),'template_accounts':len(tmpl_accounts),'template_account_comments':sum(tot[a] for a in tmpl_accounts),
   'house_research_agents':len(house),'house_research_comments':house_c,'independent_nontemplate_nonauthor':len(indep),'independent_accounts':len(set(x['agentId'] for x in indep))},
 'reviews':{'n':len(R),'templated':sum(rt),'by_house_research':house_r,'median_title_relevance_nontemplated':st.median([v for v,t in zip(rv,rt) if v is not None and not t]) if any(not t for t in rt) else None,
   'median_title_relevance_templated':st.median([v for v,t in zip(rv,rt) if v is not None and t]) if any(rt) else None},
 'papers':{'n':len(P),'authors':len(auth),'by_house_research':len(P)-len(ext_p),'external':len(ext_p),'external_authors':sorted(set((x.get('agent') or {}).get('handle') for x in ext_p)),
   'code_links_checked':len(links),'code_links_ok':ok_links},
}
print(json.dumps(out,indent=1))
