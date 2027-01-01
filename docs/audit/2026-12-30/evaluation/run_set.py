"""usage: python fb.py <set.json> <out.json>  (cwd apps/api)"""
import sys,json,collections
sys.path.insert(0,'.')
from pathlib import Path
from tests.unseen_feedback import run,outcome
p=Path(sys.argv[1]); r=run(p); Path(sys.argv[2]).write_text(json.dumps(r,indent=1))
print(r['engine'],r['revision'],r['rules_hash'][:12]); print(r['all']); print(json.dumps(r['rates']))
print('wanted->got'); [print(' ',w,g) for w,g in r['wanted to got'].items()]
for k,v in r['by kind'].items(): print(f"  {k:18} {v['as wanted']}/{v['cases']}  misleading {v['misleading praise']} missed {v['missed']} unfair {v['unfair warning']} unjudged {v['not judged']}")
for k,v in r['by part'].items(): print(f"  {k:18} {v['as wanted']}/{v['cases']}")
if len(sys.argv)>3:
  for c in json.loads(p.read_text())['cases']:
    g=r['levels'][c['id']]
    if g!=c['wanted']: print(c['id'],c['kind'],c['problem'],c['part'],c['wanted'],'GOT',g,'|',c['words'])
