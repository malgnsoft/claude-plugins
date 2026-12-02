# 4차(홀드아웃, readlog) 정량 계산. 입력: 세 저장소 작업 트리(= HEAD, git status 빈 상태)와
# new-project.sh 로 만든 기준 틀(BASE). 사용: python3 -I quant4.py <BASE 폴더>
# BASE 만드는 법: malgngo-core(98f3ecd)·malgngo-sample(0627a86) 에서 MALGNGO_SAMPLE=<sample> bash <core>/docs/guide/new-project.sh <BASE> example.com/readlog --name readlog
# (BASE 옆에 malgngo-core 심볼릭 링크를 두어 go.work 가 풀리게 한다). §0~§6 은 quant3.py 와 같은 정의, §7·§8 은 4차에서 더한 것.
import subprocess, re, json, itertools, collections, os, sys, filecmp
W='/Users/hopegiver/workspace'
P={k:f'{W}/malgngo-exp4-{k}' for k in 'abc'}
BASE=sys.argv[1]
K='abc'
def walk(root):
    out=set()
    for r,ds,fs in os.walk(root):
        if '.git' in ds: ds.remove('.git')
        for f in fs: out.add(os.path.relpath(os.path.join(r,f),root))
    return out
base=walk(BASE)
GEN=lambda f: f.startswith('internal/db/sqlc/') or f=='openapi.json' or f=='go.work.sum'
DOC=lambda f: f.endswith('.md')
ch={}; impl={}
for k in K:
    fs=walk(P[k]); c=set()
    for f in fs:
        if f in base and filecmp.cmp(f'{BASE}/{f}',f'{P[k]}/{f}',shallow=False): continue
        c.add(f)
    ch[k]=c
    impl[k]={f for f in c if not DOC(f) and not GEN(f)}
print('## 0. 기준 틀 대비 바뀐/새 파일')
for k in K:
    print(k.upper(),'전체',len(ch[k]),'구현',len(impl[k]),'(시험',sum(f.endswith('_test.go') for f in impl[k]),')', '문서',sorted(f for f in ch[k] if DOC(f)),'생성물',sorted(f for f in ch[k] if GEN(f) and not f.startswith('internal/db/sqlc')), 'sqlc',sum(f.startswith('internal/db/sqlc') for f in ch[k]))
def lines(p): return sum(1 for _ in open(p))
for k in K:
    nt=sum(lines(f'{P[k]}/{f}') for f in impl[k] if not f.endswith('_test.go') and f not in base)
    t=sum(lines(f'{P[k]}/{f}') for f in impl[k] if f.endswith('_test.go') and f not in base)
    print(f'  {k.upper()} 새 파일 줄 수(비시험 {nt} / 시험 {t}; 기준 틀에 있던 수정 파일 제외)')
def jac(S,lab):
    print(lab)
    for a,b in itertools.combinations(K,2):
        i=S[a]&S[b]; u=S[a]|S[b]
        print(f"  {a.upper()}-{b.upper()}: {len(i)}/{len(u)} = {len(i)/len(u):.3f}; {a.upper()}만 {sorted(S[a]-S[b])}; {b.upper()}만 {sorted(S[b]-S[a])}")
    i3=S['a']&S['b']&S['c']; u3=S['a']|S['b']|S['c']
    print(f"  3자 {len(i3)}/{len(u3)} = {len(i3)/len(u3):.3f}")
print('\n## 2. 파일 집합 Jaccard')
jac({k:{f for f in ch[k] if f!='WORKLOG.md'} for k in K},'(가) 1차 정의: 바뀐 파일 전체(WORKLOG 제외)')
jac(impl,'(나) 구현 파일(문서·생성물 제외)')
def norm(path):
    out=[]
    for l in open(path).read().splitlines():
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
common=sorted(impl['a']&impl['b']&impl['c'])
grp=collections.defaultdict(lambda:{p:[0,0] for p in ['ab','ac','bc']})
tot={p:[0,0] for p in ['ab','ac','bc']}; totnt={p:[0,0] for p in ['ab','ac','bc']}
def layer(c):
    return ('migrations' if 'migrations' in c else 'queries' if 'queries' in c else 'model-test' if '/model/' in c and c.endswith('_test.go') else 'model' if '/model/' in c else 'api-test' if c.endswith('_test.go') else 'api' if '/api/' in c else 'other')
for c in common:
    n={k:norm(f"{P[k]}/{c}") for k in K}; r=[]
    g=layer(c)
    for a,b in ['ab','ac','bc']:
        cx,cy=collections.Counter(n[a]),collections.Counter(n[b]); inter=sum((cx&cy).values())
        ds=[grp[g][a+b],tot[a+b]]+([totnt[a+b]] if not c.endswith('_test.go') else [])
        for d in ds: d[0]+=2*inter; d[1]+=len(n[a])+len(n[b])
        r.append(dice(n[a],n[b]))
    print(f"  {c:52} AB {r[0]:.2f}  AC {r[1]:.2f}  BC {r[2]:.2f}")
for p,(i,t) in tot.items(): print(f"  전체 가중 {p.upper()}: {i/t:.3f}")
for p,(i,t) in totnt.items(): print(f"  비시험 가중 {p.upper()}: {i/t:.3f}")
print('  층별 가중:')
for g,v in sorted(grp.items()): print('   ',g,' '.join(f"{p.upper()} {i/t:.3f}" for p,(i,t) in v.items()))
print('\n## 4. 공개 식별자 Jaccard')
RX=[r'^func (?:\((\w+) \*?(\w+)\) )?([A-Z]\w*)',r'^type ([A-Z]\w*)',r'^\t([A-Z]\w*)\s+=',r'^\t([A-Z]\w*)\s+\S+\s+`json:"(\w+)']
def idents_file(path,pkg):
    s=set(); txt=open(path).read()
    for m in re.finditer(RX[0],txt,re.M): s.add(f"{pkg}:{(m.group(2)+'.') if m.group(2) else ''}{m.group(3)}")
    for m in re.finditer(RX[1],txt,re.M): s.add(f"{pkg}:type {m.group(1)}")
    for m in re.finditer(RX[2],txt,re.M): s.add(f"{pkg}:const {m.group(1)}")
    for m in re.finditer(RX[3],txt,re.M): s.add(f"{pkg}:field {m.group(1)}/{m.group(2)}")
    return s
def ids_nontest(k):
    s=set()
    for root,_,fs in os.walk(f'{P[k]}/internal'):
        rel=os.path.relpath(root,P[k])
        if '/sqlc' in rel or 'public' in rel: continue
        for f in fs:
            if f.endswith('.go') and not f.endswith('_test.go') and f!='users.go':
                s|=idents_file(f'{root}/{f}',rel)
    return s
def ids_impl(k):
    s=set()
    for f in impl[k]:
        if f.endswith('.go'): s|=idents_file(f'{P[k]}/{f}',f.rsplit('/',1)[0])
    return s
def ids_sqlc(k):
    s=set()
    for f in os.listdir(f'{P[k]}/internal/db/sqlc'):
        if f.endswith('.go'): s|=idents_file(f'{P[k]}/internal/db/sqlc/{f}','sqlc')
    return s
for lab,fn in (('비시험(internal, sqlc·users·public 제외)',ids_nontest),('구현 파일(시험 함수 포함)',ids_impl),('sqlc 생성',ids_sqlc)):
    I={k:fn(k) for k in K}
    print(lab, ' '.join(f"{a.upper()}-{b.upper()} {len(I[a]&I[b])}/{len(I[a]|I[b])}={len(I[a]&I[b])/len(I[a]|I[b]):.3f}" for a,b in itertools.combinations(K,2)),
          f"3자 {len(I['a']&I['b']&I['c'])}/{len(I['a']|I['b']|I['c'])}={len(I['a']&I['b']&I['c'])/len(I['a']|I['b']|I['c']):.3f}")
    if not lab.startswith('구현'):
        for k in K:
            o=[x for x in K if x!=k]
            print(f"   {k.upper()}만: {sorted(I[k]-I[o[0]]-I[o[1]])}")
print('\n## 5. 라우트·상태 코드·openapi 리프')
def pnorm(p):  # 경로 변수 이름 정규화: 순서대로 {v0},{v1}
    i=iter(range(9)); return re.sub(r'\{\w+\}',lambda m:'{v%d}'%next(i),p)
J={k:json.load(open(f'{P[k]}/openapi.json')) for k in K}
def routes(j,nm):
    R=set();RS=set()
    for p,ops in j['paths'].items():
        q=pnorm(p) if nm else p
        for m,o in ops.items():
            if m in('get','post','put','delete','patch'):
                R.add(f'{m.upper()} {q}'); RS.add(f"{m.upper()} {q} {sorted(o['responses'])}")
    return R,RS
for nm in (False,True):
    R={};RS={}
    for k in K: R[k],RS[k]=routes(J[k],nm)
    print('경로 변수 이름 정규화' if nm else '그대로', {k.upper():len(R[k]) for k in K})
    jac(R,'  라우트(메서드+경로)'); jac(RS,'  라우트+상태 코드')
def normdoc(j):
    j=json.loads(json.dumps(j)); np={}
    for p,ops in j['paths'].items():
        names=re.findall(r'\{(\w+)\}',p); mp={n:'v%d'%i for i,n in enumerate(names)}
        for m,o in ops.items():
            if isinstance(o,dict):
                for prm in o.get('parameters',[]) or []:
                    if prm.get('in')=='path' and prm.get('name') in mp: prm['name']=mp[prm['name']]
        np[pnorm(p)]=ops
    j['paths']=np; return j
def flat(o,pre=''):
    if isinstance(o,dict):
        for kk,v in o.items(): yield from flat(v,pre+'/'+kk)
    elif isinstance(o,list):
        for i,v in enumerate(o): yield from flat(v,pre+f'[{i}]')
    else: yield f'{pre}={o}'
def show(S,lab,n=60):
    print(lab)
    for a,b in itertools.combinations(K,2):
        print(f"   {a.upper()}-{b.upper()}: {len(S[a]&S[b])}/{len(S[a]|S[b])} = {len(S[a]&S[b])/len(S[a]|S[b]):.3f}")
    i3=S['a']&S['b']&S['c']; u3=S['a']|S['b']|S['c']; print(f"   3자: {len(i3)}/{len(u3)} = {len(i3)/len(u3):.3f}")
    return i3,u3
JN={k:normdoc(J[k]) for k in K}
F={k:set(flat({kk:v for kk,v in J[k].items() if kk!='info'})) for k in K}
FN={k:set(flat({kk:v for kk,v in JN[k].items() if kk!='info'})) for k in K}
FS={k:set(flat(J[k].get('components',{}).get('schemas',{}))) for k in K}
show(F,'openapi 전체 리프(info 제외, 1·2차 정의, 그대로)')
show(FN,'openapi 전체 리프(경로 변수 이름 정규화)')
i3,u3=show(FS,'components.schemas 리프만')
# 3자 공통 라우트(정규화)로 한정한 paths 리프
RN={k:routes(J[k],True)[0] for k in K}; CR=RN['a']&RN['b']&RN['c']
def paths_common(j):
    out={}
    for p,ops in j['paths'].items():
        for m,o in ops.items():
            if f'{m.upper()} {p}' in CR: out.setdefault(p,{})[m]=o
    return out
FP={k:set(flat(paths_common(JN[k]))) for k in K}
show(FP,f'paths 리프, 3자 공통 라우트 {len(CR)}개만(정규화)')
# 스키마를 $ref 로 펼친 요청·응답 본문 모양(공통 라우트, 스키마 이름 무시)
def deref(o,sch,depth=0):
    if depth>8: return '…'
    if isinstance(o,dict):
        if '$ref' in o: return deref(sch[o['$ref'].split('/')[-1]],sch,depth+1)
        return {k:deref(v,sch,depth+1) for k,v in o.items() if not (k in('description','title') and isinstance(v,str))}
    if isinstance(o,list): return [deref(v,sch,depth+1) for v in o]
    return o
def bodies(j,k):
    sch=j.get('components',{}).get('schemas',{}); out={}
    for p,ops in j['paths'].items():
        for m,o in ops.items():
            key=f'{m.upper()} {p}'
            if key not in CR: continue
            rb=o.get('requestBody',{}).get('content',{}).get('application/json',{}).get('schema')
            if rb: out[key+' REQ']=deref(rb,sch)
            for code,r in o['responses'].items():
                if code[0]=='2':
                    s=r.get('content',{}).get('application/json',{}).get('schema')
                    if s: out[key+' '+code]=deref(s,sch)
    return out
BD={k:set(flat(bodies(JN[k],k))) for k in K}
show(BD,'요청·응답 본문 모양 리프(공통 라우트, $ref 펼침, description 제외, 스키마 이름 무시)')
for a,b in itertools.combinations(K,2):
    d=sorted(BD[a]^BD[b]); print(f'   {a.upper()}^{b.upper()} 본문 차이 {len(d)}'); [print('     ',('+'+a.upper() if x in BD[a] else '+'+b.upper()),x) for x in d]
print('\n   스키마 이름:',{k.upper():sorted(J[k].get('components',{}).get('schemas',{})) for k in K})
print('\n## 6. SQL 쿼리 이름')
Q={}
for k in K:
    Q[k]=set()
    for f in sorted(os.listdir(f'{P[k]}/internal/db/queries')):
        if f=='users.sql': continue
        Q[k]|=set(re.findall(r'-- name: (\w+) (:\w+)',open(f'{P[k]}/internal/db/queries/{f}').read()))
    print(k.upper(),len(Q[k]),sorted(x[0]+' '+x[1] for x in Q[k]))
QN={k:{x[0] for x in Q[k]} for k in K}
jac(QN,'쿼리 이름'); jac(Q,'쿼리 이름+종류')

# ---------------------------------------------------------------------------
print('\n## 7. 반사실(추정): 갈림 원인별로 지운 openapi 리프')
# 원인별 정규화. 측정이 아니라 "이 원인을 닫았다면" 의 추정이다.
VOC={'description':'note','reading_goal':'yearly_goal','goal':'yearly_goal','log_date':'read_date','reading':'in_progress'}
def rename(o):
    if isinstance(o,dict): return {VOC.get(k,k):rename(v) for k,v in o.items()}
    if isinstance(o,list): return [rename(VOC.get(v,v)) if isinstance(v,str) else rename(v) for v in o]
    return o
def drop_paths(j,pred):
    j=json.loads(json.dumps(j)); j['paths']={p:v for p,v in j['paths'].items() if not pred(p)}; return j
def drop_schemas(j,names):
    j=json.loads(json.dumps(j)); sc=j.get('components',{}).get('schemas',{})
    for n in names: sc.pop(n,None)
    return j
def strip_req(j):  # required 배열 순서는 필드 이름 정렬이라 이름이 바뀌면 같이 움직인다: 집합으로 비교하도록 정렬해 둔다
    def f(o):
        if isinstance(o,dict): return {k:(sorted(v) if k=='required' and isinstance(v,list) else f(v)) for k,v in o.items()}
        if isinstance(o,list): return [f(v) for v in o]
        return o
    return f(j)
def leaves(j): return set(flat({kk:v for kk,v in j.items() if kk!='info'}))
base={k:strip_req(JN[k]) for k in K}
steps=[]
steps.append(('0 정규화 + required 정렬',base))
v1={k:strip_req(rename(JN[k])) for k in K}; steps.append(('1 + 어휘 통일(note·yearly_goal·read_date·in_progress)',v1))
isget=lambda p: re.fullmatch(r'/api/v1/me/(shelves|tags)/\{v0\}',p) is not None
def drop_get(j):
    j=json.loads(json.dumps(j))
    for p in list(j['paths']):
        if isget(p): j['paths'][p].pop('get',None)
        if not j['paths'][p]: del j['paths'][p]
    return j
v2={k:drop_get(v1[k]) for k in K}; steps.append(('2 + GET /shelves·tags/{id} 제외',v2))
v3={k:drop_schemas(drop_paths(v2[k],lambda p:p.endswith('/me/summary')),['Summary','Month']) for k in K}; steps.append(('3 + 요약(/summary·Summary·Month) 제외',v3))
def fix_put(j):  # PUT /books/{id} 의 shelf_id 필수/선택 차이 제거, A 의 complete.rating 제거
    j=json.loads(json.dumps(j)); sc=j['components']['schemas'] if 'components' in j else {}
    def walk(o):
        if isinstance(o,dict):
            if 'properties' in o and 'shelf_id' in o['properties'] and 'title' in o['properties'] and 'required' in o:
                o['properties']['shelf_id'].pop('nullable',None); o['required']=sorted(set(o['required'])|{'shelf_id'})
            if 'properties' in o and set(o['properties'])=={'completed_date','rating'}: o['properties'].pop('rating')
            for v in o.values(): walk(v)
        elif isinstance(o,list):
            for v in o: walk(v)
    walk(j); return j
v4={k:fix_put(v3[k]) for k in K}; steps.append(('4 + PUT shelf_id 필수 통일·A complete.rating 제거',v4))
for lab,V in steps:
    L={k:leaves(V[k]) for k in K}
    pr=' '.join(f"{a.upper()}-{b.upper()} {len(L[a]&L[b])/len(L[a]|L[b]):.3f}" for a,b in itertools.combinations(K,2))
    i3=L['a']&L['b']&L['c']; u3=L['a']|L['b']|L['c']
    print(f'  {lab}: 3자 {len(i3)}/{len(u3)} = {len(i3)/len(u3):.3f}; {pr}')
    last=L
for a,b in itertools.combinations(K,2):
    d=sorted(last[a]^last[b]); print(f'   마지막 단계 {a.upper()}^{b.upper()} 남은 차이 {len(d)}'); [print('     ',x) for x in d[:20]]

# ---------------------------------------------------------------------------
print('\n## 8. 설계 B 기준: 소유 표 쿼리의 선언 어휘 안 비율(classify 4차판, 사람 검토 반영)')
def extract(k):
    out=[]
    for f in sorted(os.listdir(f'{P[k]}/internal/db/queries')):
        if f=='users.sql': continue
        parts=re.split(r'(?m)^-- name:\s*(\S+)\s+(:\S+)',open(f'{P[k]}/internal/db/queries/{f}').read())
        for i in range(1,len(parts),3):
            body=' '.join(l for l in parts[i+2].split('\n') if not l.strip().startswith('--'))
            out.append(dict(file=f,name=parts[i],sql=' '.join(body.split()).lower()))
    return out
def cls4(q):
    n,s,f=q['name'],q['sql'],q['file']
    if f.startswith('report_') or 'sum(' in s or 'count(' in s: return 'f'           # 집계(어휘 밖)
    if n.endswith('Upsert'): return 'a'                                               # 사용자당 1행 upsert(sample profiles 와 같은 모양) [추정: 생성 가능]
    if f.startswith('book_tags'):
        return 'mm-list' if n.endswith('List') else 'mm'                              # 다대다 연결 Insert/Delete(기준 1 의 어휘), 이름 LEFT JOIN 목록
    if re.search(r'(Insert|Get|Update|Delete)$',n): return 'a'
    if n.endswith('List'):
        if ' join ' in s or '::boolean' in s: return 'c+'                           # 다대다 이름 필터·불리언 기간 플래그: 어휘 밖(새 모양)
        if 'narg' in s or 'start_date' in s: return 'c'
        return 'b'
    if re.search(r'(Start|Complete|Pause|Resume|Archive|Confirm|Cancel)$',n): return 'd1'
    if re.search(r'(Rate|SetCategory|Categorize)$',n): return 'd2'
    return '?'
INV={'a','b','c','d1','d2','e','h','mm','mm-list'}
tot=collections.Counter()
for k in K:
    qs=extract(k); c=collections.Counter(cls4(q) for q in qs); tot+=c
    inside=sum(v for x,v in c.items() if x in INV)
    print(f'  {k.upper()}: {dict(sorted(c.items()))} 어휘 안 {inside}/{len(qs)} = {inside/len(qs):.3f}')
    for q in qs:
        if cls4(q) not in INV: print('     어휘 밖:',cls4(q),q['name'])
inside=sum(v for x,v in tot.items() if x in INV); n=sum(tot.values())
print(f'  합계 {dict(sorted(tot.items()))} 어휘 안 {inside}/{n} = {inside/n:.3f}  (mm-list 를 밖으로 치면 {(inside-tot["mm-list"])/n:.3f})')
# 쿼리 층 갈림: 같은 이름 쿼리의 정규화 SQL 이 3자 동일한지 + 파라미터 이름
print('  같은 이름 쿼리의 SQL 3자 동일 여부(공백 정규화, 소문자):')
E={k:{q['name']:q['sql'] for q in extract(k)} for k in K}
common=sorted(set(E['a'])&set(E['b'])&set(E['c'])); same=0
for nm in common:
    ok=E['a'][nm]==E['b'][nm]==E['c'][nm]; same+=ok
    if not ok:
        pa={k:sorted(set(re.findall(r'sqlc\.n?arg\((\w+)\)',E[k][nm]))) for k in K}
        print(f'     다름 {nm}: 파라미터 ' + ' | '.join(f"{k.upper()} {pa[k]}" for k in K))
print(f'   3자 공통 이름 {len(common)}개 중 SQL 동일 {same}개')

print('\n## 9. 파일 집합 Jaccard 변형: 구현 파일 중 마이그레이션·시험 제외')
jac({k:{f for f in impl[k] if 'migrations/' not in f and not f.endswith('_test.go')} for k in K},'(다) 구현 비시험·마이그레이션 제외')
