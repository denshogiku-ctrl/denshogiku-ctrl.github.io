"""Jグランツの公開APIと curated.csv から data/seido.csv を作る。"""
import csv,json,re,sys,time,datetime as dt,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D=Path(__file__).resolve().parent.parent/'data'
API='https://api.jgrants-portal.go.jp/exp/v1/public/subsidies'
JST=dt.timezone(dt.timedelta(hours=9));TODAY=dt.datetime.now(JST).date()
HEAD=['制度名','種類','地域','上限額','締切','従業員の上限','業種','目的','補助率','公式ページ','初めて載せた日','確認日','情報源','雇用が必要','備考']
KEYS=['補助金','助成金','奨励金','給付金','支援','事業','促進','中小企業']
SKIP=re.compile(r'交付申請|共同申請|実績報告|請求書|変更申請|事業化状況|リース会社|交付決定後|返還')
def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'seido-data/1.0'}),timeout=40) as r:return json.load(r)
        except Exception as e:
            if i==3:raise
            time.sleep(3*(i+1))
def day(s):
    return dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(JST).date() if s else None
def limit(s):
    m=re.search(r'(\d+)\s*名以下',s or '');return int(m[1]) if m else ''
def kind(t):
    return next((k for k in ('奨励金','助成金','給付金') if k in t),'補助金')
def row(x,first):
    e=day(x.get('acceptance_end_datetime'))
    m=x.get('subsidy_max_limit') or 0
    return dict(zip(HEAD,[x['title'].strip(),kind(x['title']),x.get('target_area_search') or '',m or '',e.isoformat() if e else '',limit(x.get('target_number_of_employees')),
        x.get('industry') or '',x.get('use_purpose') or '',x.get('subsidy_rate') or '',x.get('front_subsidy_detail_page_url') or f"https://www.jgrants-portal.go.jp/subsidy/{x['id']}",first,TODAY.isoformat(),'Jグランツ','','']))
def keep(x,today=TODAY):
    e=day(x.get('acceptance_end_datetime'));s=day(x.get('acceptance_start_datetime'))
    return bool(x.get('title')) and not SKIP.search(x['title']) and e is not None and e>=today and (s is None or s<=today)
def search(k):
    q=urllib.parse.urlencode({'keyword':k,'sort':'acceptance_end_datetime','order':'ASC','acceptance':1})
    return get(f'{API}?{q}').get('result',[])
def detail(i,x,c):
    """詳細は添付ファイルごと返ってきて重いので、締切が変わったときだけ取り直す。"""
    stamp=x.get('acceptance_end_datetime');first=c.get('first',TODAY.isoformat())
    if c.get('stamp')==stamp:return c
    try:d=(get(f'{API}/id/{i}').get('result') or [{}])[0]
    except Exception as e:
        print('詳細を取れませんでした。次回やり直します',i,e);return {**c,'stamp':None,'first':first}
    return {'stamp':stamp,'first':first,**{k:d.get(k) for k in('industry','use_purpose','subsidy_rate','front_subsidy_detail_page_url')}}
def clean(v):return re.sub(r'\s+',' ',str(v)).strip()
def main():
    found={}
    with ThreadPoolExecutor(4) as ex:
        for xs in ex.map(search,KEYS):
            for x in xs:found[x['id']]=x
    live={i:x for i,x in found.items() if keep(x)}
    if len(live)<20:sys.exit(f'件数が少なすぎるため、前回のデータを残します: {len(live)}')
    cp=D/'cache.json';cache=json.loads(cp.read_text()) if cp.exists() else {}
    rows=[]
    with ThreadPoolExecutor(4) as ex:new=dict(zip(live,ex.map(lambda i:detail(i,live[i],cache.get(i,{})),live)))
    for i,x in live.items():rows.append(row({**x,**{k:v for k,v in new[i].items() if k not in('stamp','first')}},new[i]['first']))
    with open(D/'curated.csv',encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if not r['締切'] or r['締切']>=TODAY.isoformat():rows.append(r)
    rows.sort(key=lambda r:(r['締切'] or '9999',r['制度名']))
    with open(D/'seido.csv','w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,HEAD);w.writeheader();w.writerows({k:clean(r.get(k,'')) for k in HEAD} for r in rows)
    cp.write_text(json.dumps(new,ensure_ascii=False,indent=0,sort_keys=True))
    print(len(found),len(live),len(rows))
if __name__=='__main__':main()
