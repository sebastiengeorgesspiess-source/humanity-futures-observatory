"""Build a read-only, offline website bundle from the existing research snapshot."""
import sys,hashlib,gzip,csv,json,re
from pathlib import Path
from collections import defaultdict
if not __debug__:
    raise SystemExit('Data validation requires Python assertions.')
if len(sys.argv) != 4:
    raise SystemExit('usage: python build_profiles.py RAW_DATA ADDITIONAL_INPUTS OUTPUT')
raw, here, out = map(Path,sys.argv[1:4])
if out.exists() and any(out.iterdir()):
    raise SystemExit('Choose a new empty output folder for validated artifacts.')
out.mkdir(exist_ok=True)
def read(pattern):
    path, = raw.rglob(pattern)
    return json.loads(path.read_bytes())
def put(name,value):
    body=json.dumps(value,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
    (out/name).write_bytes(body)
    print(name,len(body),len(gzip.compress(body,mtime=0)))
def rounded(x):
    return round(float(x),2)
# Approximate map anchors for small territories absent from the 1:110m map.
markers="""ABW 12.52 -69.97 AIA 18.22 -63.05 AND 42.54 1.58 ASM -14.3 -170.7 ATG 17.1 -61.8 BES 12.18 -68.27 BHR 26.05 50.55 BLM 17.9 -62.84 BMU 32.3 -64.75 BRB 13.18 -59.55 COK -21.2 -159.8 COM -11.7 43.34 CPV 15.9 -23.9 CUW 12.2 -69 CYM 19.3 -81.3 DMA 15.42 -61.35 ESH 24.3 -13 FRO 62 -6.8 FSM 6.9 158.2 GGY 49.46 -2.58 GIB 36.14 -5.35 GLP 16.24 -61.55 GRD 12.1 -61.7 GUF 4 -53 GUM 13.46 144.76 HKG 22.3 114.17 IMN 54.2 -4.5 JEY 49.2 -2.1 KIR 1.35 172.97 KNA 17.3 -62.7 LCA 13.9 -60.97 LIE 47.16 9.55 MAC 22.2 113.55 MAF 18.07 -63.08 MCO 43.73 7.42 MDV 4.17 73.5 MHL 7.1 171.38 MLT 35.9 14.4 MNP 15.18 145.75 MSR 16.75 -62.2 MTQ 14.6 -61 MUS -20.27 57.59 MYT -12.8 45.17 NIU -19.05 -169.86 NRU -.52 166.93 PLW 7.5 134.5 PSE 31.93 35.2 PYF -17.65 -149.44 REU -21.12 55.5 SGP 1.35 103.82 SHN -15.95 -5.72 SMR 43.94 12.45 SPM 46.83 -56.28 SSD 7.4 30 STP .3 6.7 SXM 18.03 -63.06 SYC -4.68 55.48 TCA 21.8 -71.8 TKL -9.2 -171.8 TON -21.14 -175.2 TUV -8.52 179.2 VAT 41.90 12.45 VCT 13.2 -61.2 VGB 18.42 -64.64 VIR 18.34 -64.94 WLF -13.3 -176.2 WSM -13.85 -171.75 XKX 42.6 20.9""".split()
coords={markers[i]:[float(markers[i+1]),float(markers[i+2])] for i in range(0,len(markers),3)}
coasts=[]
for item in read('countries.geojson')['features']:
    pr=item['properties'];code={'SAH':'ESH','SDS':'SSD','KOS':'XKX','PSX':'PSE'}.get(pr['ADM0_A3'],pr['ADM0_A3'])
    coords.setdefault(code,[rounded(pr['LABEL_Y']),rounded(pr['LABEL_X'])])
    g=item['geometry']
    parts=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
    coasts.append([code,[[[rounded(a),rounded(b)] for a,b,*_ in poly[0]] for poly in parts]])
put('land.json',coasts)
assert hashlib.sha256((here/'old19.csv').read_bytes()).hexdigest()=='43b8d057f59de79948f7fd710ea424c4f98efc8ad4118e522d59807402bfc595'
old={}
with (here/'old19.csv').open(encoding='utf8') as g:
    for a in csv.DictReader(g):
        if a['Variant']=='Medium' and a['Time'] in ['2020','2021','2022','2023']:
            old[(a['LocID'],int(a['Time']))]=round(float(a['PopTotal'])*1000)
# Check rounded figures against UN WPP 2019, vol. I, table for 2020 (thousands).
for k,v in [('900',7794799),('756',8655),('276',83784)]:assert round(old[(k,2020)]/1000)==v
pop=defaultdict(dict)
wpp, = raw.rglob('WPP2024*Medium.csv.gz')
with gzip.open(wpp,'rt',encoding='utf-8-sig') as source:
    for r in csv.DictReader(source):
        c=r['ISO3_code']
        if not c or r['LocTypeID']!='4':continue
        rec=pop[c];y=int(r['Time'])
        if 2020<=y<=2023 and (r['LocID'],y) in old and c!='SRB':
            # Serbia/Kosovo geography changed between releases.
            rec.setdefault('back',[]).append([y,old[(r['LocID'],y)],round(float(r['TPopulation1July'])*1000)])
        if y==2050:rec.update(name=r['Location'],iso=r['ISO2_code'],xy=coords[c])
        rec.setdefault('years',{})[y]=round(float(r['TPopulation1Jan'])*1000)
bounds=read('un_population*.json')['countries']
heat=read('cckp*.json')['countries']
results=read('isimip3b_country*.json')['countries']
def band(d):
    if not d or not all(isinstance(d.get(k),(int,float)) for k in ('p10','median','p90')):return None
    assert d['p10']<=d['median']<=d['p90']
    return [d['p10'],d['median'],d['p90'],d.get('n')]
def impacts(code):
    a=heat.get(code,{}).get('scenarios',{});b=results.get(code,{})
    result={}
    for k in ('ssp126','ssp370','ssp585'):
        series=[]
        for y,t in zip(('2030','2050','2070','2100'),('2020-2039','2040-2059','2060-2079','2080-2099')):
            water=b.get('water',{}).get(k,{}).get(y,{})
            food=b.get('food',{}).get(k,{}).get(y,{})
            series.append([band(a.get(k,{}).get(t)),band(water.get('availability')),band(water.get('lowflow')),band(water.get('dryseason'))]+[band(food.get(crop,{}).get('noirr')) for crop in ('wheat','maize','rice','soy')])
        result[k]=series
    return result
for c,a in pop.items():
    years=a.pop('years');a['p']=[years[y] for y in range(1950,2101)]
    assert all(v>0 for v in a['p'])
    if c in bounds:
        def interval(y):
            x=bounds[c]['timeline'][str(y)]
            assert abs(x['median']*1e6-years[y])<501
            assert x['p95_low']<=x['p80_low']<=x['median']<=x['p80_high']<=x['p95_high']
            return [round(x[k]*1e6) for k in ('p95_low','p80_low','p80_high','p95_high')]
        a['u']=[interval(y) for y in range(2025,2101)]
    a['i']=impacts(c)
assert len(pop)==237 and len(bounds)==12
put('catalog.json',{c:{k:a[k] for k in ['name','iso','xy']} for c,a in pop.items()})
(out/'profiles').mkdir(exist_ok=True)
for c,a in pop.items():
    assert re.fullmatch('[A-Z]{3}',c)
    (out/'profiles'/(c+'.json')).write_text(json.dumps({k:v for k,v in a.items() if k in ('p','u','i','back')},separators=(',',':'),allow_nan=False),encoding='utf8')
# Swiss FSO tables, total population, 1 January.
sx,ox=[json.loads((here/(q+'.json')).read_bytes()) for q in ['scenarios','observed']]
assert sx['size']==[3,1,1,1,32,6] and ox['size']==[26,1,1,1,2]
def field(t,i):
    d=t['dimension'][t['id'][i]]['category']
    return [d['label'][k] for k in sorted(d['index'],key=d['index'].get)]
assert field(sx,-2)==list(map(str,range(2024,2056)))
assert [s.split('-00-')[0][-1] for s in field(sx,0)]==['A','B','C']
assert field(sx,-1)[0].endswith('1. Januar') and field(sx,-1)[-1].endswith('31. Dezember')
assert field(ox,0)==list(map(str,range(2000,2026))) and field(ox,1)==['Schweiz']
assert field(ox,-1)[-1].endswith('31. Dezember')
s=sx['value']; o=ox['value']
def counts(k):
    return [s[k*192+6*y] for y in range(1,32)]
ch={'years':list(range(2025,2056)),'low':counts(2),'mid':counts(0),'high':counts(1)}
assert all(a<b<c for a,b,c in zip(ch['low'],ch['mid'],ch['high']))
assert ch['mid'][25]==10290781 and o[-1]==9127125
# 2020 reference, TA1: 1 Jan 2025 equals prior closing stock.
ch['check']=[[2020,2020,8688200,o[41]],[2020,2024,8983600,o[49]],[2020,2025,9058300,o[51]],[2025,2025,s[11],o[51]]]
ch['drivers']=[s[6*i+1:6*i+5] for i in range(1,32)]
print('backtest',sum('back' in a for a in pop.values()),ch['check'])
put('swiss.json',ch)
print('countries with heat and water',len(heat.keys()&results.keys()&pop.keys()),'CHE',pop['CHE']['p'][100],len(pop['CHE']['u']))
