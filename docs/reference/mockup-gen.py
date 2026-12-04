import openpyxl,csv,json,re,collections
U='/root/.claude/uploads/35bb7b12-d065-532c-884e-a0de79e2b1ec/'
reg=[r for r in csv.DictReader(open(U+'96c31e1f-indicator-registry_v20.csv',encoding='utf-8-sig')) if r['status']=='published']
codes={r['source_indicator_code']:r for r in reg}
wb=openpyxl.load_workbook(U+'7c5db371-UPU_Statistics_1999-2024_all_countries_all_data_02.12.26.xlsx',read_only=True)
dc=[r for r in wb['DIM_COUNTRY'].iter_rows(values_only=True)][1:]
iso=json.load(open('/tmp/claude-0/w/iso/package/codes.json'))
a3num={c[1]:c[2] for c in iso}
name2={}
for r in dc:
    for n in (r[0],r[10]):
        if n and n not in name2: name2[n]=r
# prefer exact Country column
for r in dc: name2[r[0]]=r
TARGET='Morocco'
ma=collections.defaultdict(dict); flags=collections.defaultdict(dict); remarks={}
mapkeys=[r['source_indicator_code'] for r in reg if r['map_eligible']=='yes' and r['country_key']=='yes']
mp=collections.defaultdict(lambda:collections.defaultdict(dict))  # code->year->num->val
groups={}; cname={}
for i,r in enumerate(wb['COUNTRY_FACTS'].iter_rows(values_only=True)):
    if i==0: continue
    g,a,y,it,v,rem,info,ref=r
    if it not in codes or a is None: continue
    if isinstance(g,str): groups[a]=g
    if a==TARGET:
        if v is not None: ma[it][y]=v
        if info: flags[it][y]=info
        if rem: remarks[(it,y)]=str(rem)
    if v is not None and it in mapkeys and y>=2020 and isinstance(v,(int,float)):
        d=name2.get(a)
        if d and d[1] in a3num:
            num=a3num[d[1]]; mp[it][y][num]=round(v,3) if isinstance(v,float) else v
            cname[num]=a
row=name2[TARGET]
num_ma=a3num[row[1]]
peers=sorted({a3num[name2[a][1]] for a,g in groups.items() if g==groups[TARGET] and a in name2 and name2[a][1] in a3num})
# compress remarks: keep latest per indicator
rem2={}
for (it,y),t in sorted(remarks.items(), key=lambda x:x[0][1]): rem2[it]={'y':y,'t':t}
ind=[{k:r[k] for k in ('source_indicator_code','display_name','source_scope','unit','display_format','country_key','country_section','map_eligible','rank_eligible','direction','sort_order')} for r in reg]
out={'country':{'name':TARGET,'iso2':row[2],'iso3':row[1],'num':num_ma,'region':row[5],'income':row[6],'stage':row[3],'dev':row[7],'grouping':row[9],'currency':row[11],'upuGroup':groups[TARGET]},
 'operator':'Poste Maroc','regulator':'ANRT',
 'ind':ind,'series':{k:{str(y):(round(v,3) if isinstance(v,float) else v) for y,v in d.items()} for k,d in ma.items()},
 'flags':{k:{str(y):v for y,v in d.items()} for k,d in flags.items()},'remarks':rem2,
 'map':{k:{str(y):d for y,d in v.items()} for k,v in mp.items()},'names':cname,'peers':peers}
json.dump(out,open('/tmp/claude-0/build/data.json','w'),separators=(',',':'),ensure_ascii=False)
print(len(json.dumps(out)), len(out['series']), len(peers), out['country'], len(cname))
# also check registry codes missing in workbook
allits=set(r[3] for r in wb['DIM_INDICATOR'].iter_rows(values_only=True))
print([c for c in codes if c not in allits])
# USD per SDR: US row of 1.5; fallback median of other USD-currency administrations
import statistics
usdn={r[0] for r in dc if r[11]=='USD'}
rates=collections.defaultdict(dict)
for i,r in enumerate(wb['COUNTRY_FACTS'].iter_rows(values_only=True)):
    if i and r[3] and str(r[3]).startswith('1.5 ') and r[1] in usdn and isinstance(r[4],(int,float)): rates[r[2]][r[1]]=r[4]
usd={}
for y,d in rates.items():
    if 'United States of America' in d: usd[str(y)]={'r':d['United States of America'],'b':'us'}
    else: usd[str(y)]={'r':statistics.median(d.values()),'b':'usd-median'}
out['usd']=usd
import base64
def facts(sheet):
    for r in wb[sheet].iter_rows(values_only=True):
        if r[1]==row[2]: return {'name':r[3],'url':r[5]}
out['operator']=facts('OPERATOR_FACTS'); out['regulator']=facts('REGULATOR_FACTS')
out['flag']='data:image/svg+xml;base64,'+base64.b64encode(open('/tmp/claude-0/w/fi/package/flags/4x3/'+row[2].lower()+'.svg','rb').read()).decode()
json.dump(out,open('/tmp/claude-0/build/data.json','w'),separators=(',',':'),ensure_ascii=False)
print(out['operator'],out['regulator'])
