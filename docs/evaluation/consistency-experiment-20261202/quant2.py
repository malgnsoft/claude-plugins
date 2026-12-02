import subprocess, re, json, itertools, collections, os
W='/Users/hopegiver/workspace'
P={k:f'{W}/malgngo-exp2-{k}' for k in 'abc'}
BASE='0250611'
OLD='github.com/hopegiver/malgngo-sample'; NEW='example.com/taskboard'
def sh(cmd,cwd): return subprocess.run(cmd,cwd=cwd,shell=True,capture_output=True,text=True).stdout
def numstat(k):
    r={}
    for l in sh(f'git diff --numstat -M {BASE} HEAD',P[k]).splitlines():
        a,d,f=l.split('\t')
        if '=>' in f:  # rename  a/{x => y}
            m=re.match(r'(.*)\{(.*) => (.*)\}(.*)',f)
            f=(m.group(1)+m.group(3)+m.group(4)).replace('//','/') if m else f.split(' => ')[1]
        r[f]=(int(a) if a!='-' else 0,int(d) if d!='-' else 0)
    return r
GEN=lambda f: f.startswith('internal/db/sqlc/') or f=='openapi.json'
DOC=lambda f: f.endswith('.md')
COPY=lambda f: f in('go.mod','go.work.sum','check_test.go','internal/api/spec.go') or f.startswith('cmd/') or f.startswith('engines/')
def exists(k,f): return os.path.exists(f'{P[k]}/{f}')
def mech_only(k,f):
    # only module path / import order change vs base
    base=sh(f'git show {BASE}:{f}',P[k]).replace(OLD,NEW)
    if not base: return False
    cur=open(f'{P[k]}/{f}').read()
    return sorted(base.split('\n'))==sorted(cur.split('\n'))
def canon(f):
    m=re.match(r'internal/db/migrations/\d{4}_(\w+)\.up\.sql',f)
    return f'internal/db/migrations/<{m.group(1)}>.up.sql' if m else f
ch={k:numstat(k) for k in 'abc'}
impl={}
excl_log={}
for k in 'abc':
    s={}; ex=collections.Counter()
    for f in ch[k]:
        if f=='WORKLOG.md': ex['WORKLOG']+=1; continue
        if DOC(f): ex['문서(.md)']+=1; continue
        if COPY(f): ex['복사 절차(go.mod·cmd·engines·check_test·spec.go)']+=1; continue
        if GEN(f): ex['생성물(sqlc·openapi.json)']+=1; continue
        if not exists(k,f): ex['삭제(memos 등 샘플 잔재)']+=1; continue
        if re.search(r'migrations/\d{4}_users',f): ex['users 마이그레이션 번호 변경']+=1; continue
        if mech_only(k,f): ex['모듈 경로·import 순서만 바뀜']+=1; continue
        s[canon(f)]=f
    impl[k]=s; excl_log[k]=ex
print('## 0. 제외 집계(첫 커밋 대비 변경 파일)')
for k in 'abc': print(k.upper(), '전체', len(ch[k]), '구현', len(impl[k]), dict(excl_log[k]))
print('\n## 1. 줄 수')
for k in 'abc':
    t=[impl[k][c] for c in impl[k] if c.endswith('_test.go')]
    nt=[impl[k][c] for c in impl[k] if not c.endswith('_test.go')]
    def add(f): return ch[k][f][0]
    gen=[f for f in ch[k] if GEN(f)]
    print(f"{k.upper()}: 구현 파일 {len(impl[k])} (시험 {len(t)}), 추가줄 비시험 {sum(map(add,nt))} / 시험 {sum(map(add,t))}; 생성물 추가줄 {sum(map(add,gen))}")
print('\n## 2. 파일 집합 Jaccard')
sets_all={k:set(canon(f) for f in ch[k] if f!='WORKLOG.md') for k in 'abc'}
for lab,S in (('(가) 1차 정의 그대로: 변경 파일 전체(WORKLOG 제외)',sets_all),('(나) taskboard 구현 파일(제외 규칙 적용, 마이그레이션은 표 이름으로)',{k:set(impl[k]) for k in 'abc'})):
    print(lab)
    for a,b in itertools.combinations('abc',2):
        i=S[a]&S[b]; u=S[a]|S[b]
        print(f"  {a.upper()}-{b.upper()}: {len(i)}/{len(u)} = {len(i)/len(u):.3f}; {a.upper()}만 {sorted(S[a]-S[b])}; {b.upper()}만 {sorted(S[b]-S[a])}")
    i3=S['a']&S['b']&S['c']; u3=S['a']|S['b']|S['c']
    print(f"  3자 {len(i3)}/{len(u3)} = {len(i3)/len(u3):.3f}")
def norm(path):
    txt=open(path).read(); out=[]
    for l in txt.splitlines():
        s=l.strip()
        if path.endswith('.sql'):
            if s.startswith('--') and not s.startswith('-- name:'): continue
        else:
            if s.startswith('//'): continue
            s=re.sub(r'\s+//.*$','',s)
        s=re.sub(r'\s+',' ',s)
        if s: out.append(s)
    return out
def dice(x,y):
    cx,cy=collections.Counter(x),collections.Counter(y)
    inter=sum((cx&cy).values()); return 2*inter/(len(x)+len(y)) if x or y else 1.0
print('\n## 3. 같은 이름 구현 파일 정규화 줄 일치(Dice)')
common=sorted(set(impl['a'])&set(impl['b'])&set(impl['c']))
grp=collections.defaultdict(lambda:{p:[0,0] for p in ['ab','ac','bc']})
tot={p:[0,0] for p in ['ab','ac','bc']}
for c in common:
    n={k:norm(f"{P[k]}/{impl[k][c]}") for k in 'abc'}
    r=[]
    g=('migrations' if 'migrations' in c else 'queries' if 'queries' in c else 'model-test' if '/model/' in c and c.endswith('_test.go') else 'model' if '/model/' in c else 'api-test' if c.endswith('_test.go') else 'api' if '/api/' in c else 'other')
    for a,b in ['ab','ac','bc']:
        cx,cy=collections.Counter(n[a]),collections.Counter(n[b]); inter=sum((cx&cy).values())
        for d in (grp[g][a+b],tot[a+b]): d[0]+=2*inter; d[1]+=len(n[a])+len(n[b])
        r.append(dice(n[a],n[b]))
    print(f"  {c:48} AB {r[0]:.2f}  AC {r[1]:.2f}  BC {r[2]:.2f}")
for p,(i,t) in tot.items(): print(f"  전체 가중 {p.upper()}: {i/t:.3f}")
print('  층별 가중:')
for g,v in sorted(grp.items()): print('   ',g,' '.join(f"{p.upper()} {i/t:.3f}" for p,(i,t) in v.items()))
mig={}
for k in 'abc':
    fs=sorted(f for f in os.listdir(f'{P[k]}/internal/db/migrations') if f.endswith('.sql') and 'users' not in f)
    order={'projects':0,'tasks':1,'comments':2}
    fs=sorted(fs,key=lambda f:order.get(re.sub(r'^\d+_|\.up\.sql$','',f),9))
    mig[k]=sum((norm(f'{P[k]}/internal/db/migrations/{f}') for f in fs),[])
print('  마이그레이션(projects·tasks·comments 이어 붙임):',' '.join(f"{a.upper()}{b.upper()} {dice(mig[a],mig[b]):.3f}" for a,b in ['ab','ac','bc']))
print('\n## 4. 공개 식별자 Jaccard')
RX=[(r'^func (?:\((\w+) \*?(\w+)\) )?([A-Z]\w*)','f'),(r'^type ([A-Z]\w*)','t'),(r'^\t([A-Z]\w*)\s+=','c'),(r'^\t([A-Z]\w*)\s+\S+\s+`json:"(\w+)',"j")]
def idents_file(path,pkg):
    s=set(); txt=open(path).read()
    for m in re.finditer(RX[0][0],txt,re.M): s.add(f"{pkg}:{(m.group(2)+'.') if m.group(2) else ''}{m.group(3)}")
    for m in re.finditer(RX[1][0],txt,re.M): s.add(f"{pkg}:type {m.group(1)}")
    for m in re.finditer(RX[2][0],txt,re.M): s.add(f"{pkg}:const {m.group(1)}")
    for m in re.finditer(RX[3][0],txt,re.M): s.add(f"{pkg}:field {m.group(1)}/{m.group(2)}")
    return s
def ids_nontest(k):
    s=set()
    for root,_,fs in os.walk(f'{P[k]}/internal'):
        rel=os.path.relpath(root,P[k])
        if '/sqlc' in rel or 'memos' in rel or 'public' in rel: continue
        for f in fs:
            if f.endswith('.go') and not f.endswith('_test.go') and f!='users.go':
                s|=idents_file(f'{root}/{f}',rel)
    return s
def ids_impl(k,gen=False):
    s=set()
    if gen:
        for f in os.listdir(f'{P[k]}/internal/db/sqlc'):
            if f.endswith('.go'): s|=idents_file(f'{P[k]}/internal/db/sqlc/{f}','sqlc')
        return s
    for c,f in impl[k].items():
        if f.endswith('.go'): s|=idents_file(f'{P[k]}/{f}',f.rsplit('/',1)[0])
    return s
for lab,fn in (('비시험(internal, sqlc·memos·users·public 제외)',ids_nontest),('구현 파일(시험 함수 포함)',ids_impl),('sqlc 생성',lambda k:ids_impl(k,True))):
    I={k:fn(k) for k in 'abc'}
    print(lab, ' '.join(f"{a.upper()}-{b.upper()} {len(I[a]&I[b])}/{len(I[a]|I[b])}={len(I[a]&I[b])/len(I[a]|I[b]):.3f}" for a,b in itertools.combinations('abc',2)),
          f"3자 {len(I['a']&I['b']&I['c'])}/{len(I['a']|I['b']|I['c'])}={len(I['a']&I['b']&I['c'])/len(I['a']|I['b']|I['c']):.3f}")
    for k in 'abc':
        o=[x for x in 'abc' if x!=k]
        print(f"   {k.upper()}만: {sorted(I[k]-I[o[0]]-I[o[1]])}")
    if lab.startswith('비시험'):
        for k in 'abc':
            o=[x for x in 'abc' if x!=k]
            print(f"   {k.upper()} 빠짐(다른 둘엔 있음): {sorted((I[o[0]]&I[o[1]])-I[k])}")
print('\n## 5. 라우트·상태 코드·openapi 리프')
R={};RS={};J={}
for k in 'abc':
    j=json.load(open(f'{P[k]}/openapi.json')); J[k]=j
    R[k]=set();RS[k]=set()
    for p,ops in j['paths'].items():
        for m,o in ops.items():
            if m in('get','post','put','delete','patch'):
                R[k].add(f'{m.upper()} {p}'); RS[k].add(f"{m.upper()} {p} {sorted(o['responses'])}")
for k in 'abc': print(k.upper(),'라우트',len(R[k]), 'title', J[k].get('info',{}).get('title'))
for a,b in itertools.combinations('abc',2):
    print(f"{a.upper()}-{b.upper()}: 라우트 {len(R[a]&R[b])}/{len(R[a]|R[b])}, 라우트+상태코드 {len(RS[a]&RS[b])}/{len(RS[a]|RS[b])}")
def flat(o,pre=''):
    if isinstance(o,dict):
        for kk,v in o.items(): yield from flat(v,pre+'/'+kk)
    elif isinstance(o,list):
        for i,v in enumerate(o): yield from flat(v,pre+f'[{i}]')
    else: yield f'{pre}={o}'
F={k:set(flat({kk:v for kk,v in J[k].items() if kk!='info'})) for k in 'abc'}
FS={k:set(flat(J[k].get('components',{}).get('schemas',{}))) for k in 'abc'}
for lab,S in (('openapi 전체 리프(info 제외, 1차 정의)',F),('components.schemas 리프만',FS)):
    print(lab)
    for a,b in itertools.combinations('abc',2):
        print(f"   {a.upper()}-{b.upper()}: {len(S[a]&S[b])}/{len(S[a]|S[b])} = {len(S[a]&S[b])/len(S[a]|S[b]):.3f}")
    i3=S['a']&S['b']&S['c']; u3=S['a']|S['b']|S['c']; print(f"   3자: {len(i3)}/{len(u3)} = {len(i3)/len(u3):.3f}")
    for a,b in itertools.combinations('abc',2):
        d=sorted(S[a]^S[b])
        print(f"   {a.upper()}^{b.upper()} 차이 {len(d)}: ", d[:80])
print('\n## 6. SQL 쿼리 이름(projects·tasks·comments·report_dashboard)')
Q={}
for k in 'abc':
    Q[k]=set()
    for f in ['projects','tasks','comments','report_dashboard']:
        Q[k]|=set(re.findall(r'-- name: (\w+) (:\w+)',open(f'{P[k]}/internal/db/queries/{f}.sql').read()))
    print(k.upper(),len(Q[k]),sorted(Q[k]))
for a,b in itertools.combinations('abc',2):
    qa={x[0] for x in Q[a]}; qb={x[0] for x in Q[b]}
    print(f"{a.upper()}-{b.upper()}: 이름 {len(qa&qb)}/{len(qa|qb)} = {len(qa&qb)/len(qa|qb):.3f}; 이름+종류 {len(Q[a]&Q[b])}/{len(Q[a]|Q[b])}")
q3=[{x[0] for x in Q[k]} for k in 'abc']
print(f"3자: {len(q3[0]&q3[1]&q3[2])}/{len(q3[0]|q3[1]|q3[2])}; A만 {sorted(q3[0]-q3[1]-q3[2])} B만 {sorted(q3[1]-q3[0]-q3[2])} C만 {sorted(q3[2]-q3[0]-q3[1])}")
