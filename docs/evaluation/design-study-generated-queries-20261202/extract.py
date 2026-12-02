import sys,re,os,glob,json
out=[]
for p in sys.argv[1:]:
    proj=os.path.basename(p.rstrip('/'))
    for f in sorted(glob.glob(p+'/internal/db/queries/*.sql')):
        txt=open(f).read()
        parts=re.split(r'(?m)^-- name:\s*(\S+)\s+(:\S+)',txt)
        for i in range(1,len(parts),3):
            name,kind,body=parts[i],parts[i+1],parts[i+2]
            lines=[l for l in body.split('\n') if not l.strip().startswith('--')]
            sql=' '.join(' '.join(lines).split())
            out.append(dict(proj=proj,file=os.path.basename(f),name=name,kind=kind,sql=sql))
json.dump(out,open(sys.argv[0].replace('extract.py','queries.json'),'w'),ensure_ascii=False,indent=0)
for q in out: print(f"{q['proj']}|{q['file']}|{q['name']}|{q['kind']}|{q['sql']}")
