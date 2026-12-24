"""Verify all generated series offline, comparing with source files mounted read-only."""
from pathlib import Path
import csv,json,gzip,math,sys,re
from collections import Counter
if not __debug__ or len(sys.argv) != 3:
    raise SystemExit('usage: python verify_profiles.py OUTPUT RAW_DATA (without -O)')
ui=Path(sys.argv[1])
raw=Path(sys.argv[2])
def read(f):return json.loads(f.read_bytes())
cat=read(ui/'catalog.json')
assert len(cat)==237
profiles={k:read(ui/'profiles'/(k+'.json')) for k in cat}
assert set(profiles)=={p.stem for p in (ui/'profiles').glob('*.json')}
cnt=Counter()
for c,x in profiles.items():
    y,x2=cat[c]['xy']
    assert -90<=y<=90 and -180<=x2<=180
    assert len(x['p'])==151 and set(x['i'])=={'ssp126','ssp370','ssp585'}
    if 'u' in x:
        cnt['intervals']+=1
        assert len(x['u'])==76
        for y,(r,s,t,u) in enumerate(x['u'],75):
            assert 0<=r<=s<=x['p'][y]<=t<=u, (c,y+1950)
    if 'back' in x:
        assert [r[0] for r in x['back']]==[2020,2021,2022,2023]
        assert all(a>0 and b>0 for y,a,b in x['back'])
        cnt['historical']+=1
    for k,v in x['i'].items():
        assert len(v)==4
        for row in v:
            assert len(row)==8
            for i,r in enumerate(row):
                if r is None:cnt['missing']+=1;continue
                lo,m,hi,n=r
                assert math.isfinite(lo) and lo<=m<=hi and math.isfinite(hi)
                if i==0:assert lo>=0 and hi<=366
                else:assert n and n>0
                cnt['bands']+=1
with gzip.open(next(raw.rglob('WPP2024*Medium.csv.gz')),'rt',encoding='utf-8-sig') as g:
    for r in csv.DictReader(g):
        c=r['ISO3_code'];y=int(r['Time'])
        if y>2100 or c not in profiles:continue
        assert profiles[c]['p'][y-1950]==round(float(r['TPopulation1Jan'])*1000)
        if 'back' in profiles[c] and 2020<=y<=2023:
            assert profiles[c]['back'][y-2020][2]==round(float(r['TPopulation1July'])*1000)
        cnt['verified_years']+=1
assert cnt['verified_years']==237*151 and cnt['intervals']==12 and cnt['historical']==233
sw=read(ui/'swiss.json')
assert sw['years']==list(range(2025,2056)) and sw['mid'][25]==10290781 and sw['check'][-1][-1]==9127125
assert sw['check'][2][-1]-sw['check'][2][2]==68825
assert sw['check'][3][-1]-sw['check'][3][2]==16874
assert profiles['CHE']['p'][100]==9341672 and profiles['DEU']['p'][100]//1000==78417
assert profiles['CHE']['i']['ssp370'][1][0][1]==.06
assert profiles['CHE']['i']['ssp370'][1][1][1]==-4.45
assert profiles['CHE']['i']['ssp370'][1][4][1]==3.87
print('OK',dict(cnt))
