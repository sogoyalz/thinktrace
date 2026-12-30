"""Counts and structural checks of content/, independent of the project's own tests."""
import json, re, glob, collections
from pathlib import Path
C=Path(__file__).resolve().parents[4]/'content'
def items(f):
    d=json.loads((C/f).read_text())
    if isinstance(d,list): return d
    lists={k:v for k,v in d.items() if isinstance(v,list) and v and isinstance(v[0],dict)}
    return max(lists.values(),key=len)
files={'knowledge':[f'knowledge/{n}.json' for n in 'concurrency databases networking oop os testing'.split()],'resume':['resume/prompts.json'],'behavioural':['behavioral/prompts.json'],
'system design':['system_design/topics.json'],'gym':['gym/exercises.json'],'interruptions':['interruptions/drills.json'],'pressure':['pressure/scenarios.json'],'debugging':['debugging/challenges.json'],'code review':['code_review/reviews.json'],'consistency':['consistency/scenarios.json'],'studio':['studio/comparisons.json'],'replay demos':['replay/demos.json']}
ids=collections.Counter(); texts=collections.defaultdict(list); empties=[]
def walk(x,path):
    if isinstance(x,dict):
        for k,v in x.items(): walk(v,f'{path}.{k}')
    elif isinstance(x,list):
        for i,v in enumerate(x): walk(v,f'{path}[{i}]')
    elif isinstance(x,str):
        if not x.strip(): empties.append(path)
        if re.search(r'\b(TODO|FIXME|TBD|lorem|XXX)\b',x): empties.append('PLACEHOLDER '+path)
for name,fs in files.items():
    n=0
    for f in fs:
        for it in items(f):
            n+=1; i=it.get('id'); ids[(name,i)]+=1; walk(it,f'{f}:{i}')
            q=next((it[k] for k in('question','prompt','statement','title') if isinstance(it.get(k),str)),'')
            texts[re.sub(r'\W+',' ',q.lower()).strip()].append(f'{name}:{i}')
    print(f'{name:18}{n}  {[ (f,len(items(f))) for f in fs]}')
b=json.loads((C/'exercises/bank.json').read_text())['sets']; print('spoken exercises',sum(map(len,b.values())), 'in', len(b), 'sets')
print('problems',len([p for p in (C/'problems').iterdir() if p.is_dir()]))
sc=[json.loads(open(p).read()) for p in glob.glob(str(C/'audio/scripts/*.json'))]
print('scripts',len(sc),collections.Counter(s.get('kind') or s.get('type') or s.get('category') for s in sc)); print({k:(v if not isinstance(v,(list,dict)) else type(v).__name__) for k,v in sc[0].items()})
print('duplicate ids',[k for k,v in ids.items() if v>1 or not k[1]]); print('same question text',[v for k,v in texts.items() if k and len(v)>1][:20]); print('empty or placeholder',len(empties),empties[:15])

clips={a.get('asset_id') or a.get('id') for a in json.loads((C/'audio/manifest.json').read_text())['assets']}
print('clips in manifest',len(clips)); print('review status', collections.Counter(json.loads(p.read_text()).get('review_status') for p in (C/'problems').glob('*/problem.json')))
links=set(); 
def urls(x):
    for u in re.findall(r'https?://[^\s")]+',json.dumps(x)): links.add(u)
for f in C.rglob('*.json'): urls(json.loads(f.read_text()))
print('links',len(links),sorted(links)[:20])
