import json,re,collections,sys
qs=json.load(open(sys.argv[1]))
def cls(q):
    n,s=q['name'],q['sql'].lower()
    if q['file']=='users.sql': return 'X'
    if q['file'].startswith('report_') or 'Count' in n:
        return 'f+g' if ' join ' in s else 'f'
    if n.endswith('Insert'): return 'e' if 'insert into' in s and ' select ' in s else 'a'
    if n.endswith('Get'): return 'e' if ' join ' in s else 'a'
    if n.endswith('Delete'): return 'e' if ' in (select' in s else 'a'
    if n.endswith('Update'): return 'd2' if re.search(r"where .*status = '",s) else ('a' if 'deleted_at is null' not in s or True else 'a')
    if re.search(r'List',n):
        if ' join ' in s: return 'e'
        if 'narg' in s or 'ByStatus' in n or 'start_date' in s: return 'c'
        return 'b'
    if re.search(r'(Archive|Start|Complete|Confirm|Cancel)$',n): return 'd1'
    if re.search(r'(ClearCategory|UncategorizeAll)$',n): return 'h'
    if n.endswith('Uncategorize') and 'where id =' not in s: return 'h'
    if re.search(r'(SetCategory|Categorize|Uncategorize)$',n): return 'd2'
    return '?'
cnt=collections.Counter(); per=collections.defaultdict(collections.Counter)
for q in qs:
    c=cls(q); q['cls']=c; cnt[c]+=1; per[q['proj']][c]+=1
    if c=='?': print('UNCLASSIFIED',q['proj'],q['name'])
json.dump(qs,open(sys.argv[1].replace('.json','_cls.json'),'w'),ensure_ascii=False,indent=0)
order=['a','b','c','d1','d2','e','f','f+g','h','X']
print('proj',*order,'total',sep='\t')
for p in per: print(p.replace('malgngo-',''),*[per[p][k] for k in order],sum(per[p].values()),sep='\t')
print('ALL',*[cnt[k] for k in order],sum(cnt.values()),sep='\t')
for c in ['c','d1','d2','e','f','f+g','h']:
    print('==',c, sorted(collections.Counter(q['proj'].replace('malgngo-','')+':'+q['name'] for q in qs if q['cls']==c)))
