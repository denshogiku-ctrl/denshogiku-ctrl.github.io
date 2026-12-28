"""Jグランツの公開APIと curated.csv から data/seido.csv を作る。"""
import csv,json,re,sys,time,datetime as dt,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D=Path(__file__).resolve().parent.parent/'data'
API='https://api.jgrants-portal.go.jp/exp/v1/public/subsidies'
JST=dt.timezone(dt.timedelta(hours=9));TODAY=dt.datetime.now(JST).date()
HEAD=['制度名','種類','地域','上限額','締切','従業員の上限','業種','目的','補助率','公式ページ','初めて載せた日','確認日','情報源','雇用が必要','備考','市区町村','実施機関']
KEYS=['補助金','助成金','奨励金','給付金','支援','事業','促進','中小企業']
SKIP=re.compile(r'交付申請|共同申請|実績報告|請求書|変更申請|事業化状況|リース会社|交付決定後|返還|変更届|金請求|年目申請|休廃止鉱山|電波遮へい|携帯電話等エリア|放送ネットワーク|債務履行|総合調査研究|申請練習用|事前着手届出|石油坑井|基幹放送|ラジオ難聴|委託）')
START='2026-12-28' # 最初に取り込んだ日。この日の分は「新着」にしない
PREF=re.findall(r'北海道|東京都|京都府|大阪府|.{2,3}県','北海道青森県岩手県宮城県秋田県山形県福島県茨城県栃木県群馬県埼玉県千葉県東京都神奈川県新潟県富山県石川県福井県山梨県長野県岐阜県静岡県愛知県三重県滋賀県京都府大阪府兵庫県奈良県和歌山県鳥取県島根県岡山県広島県山口県徳島県香川県愛媛県高知県福岡県佐賀県長崎県熊本県大分県宮崎県鹿児島県沖縄県')
CITY={'札幌市':'北海道','仙台市':'宮城県','さいたま市':'埼玉県','千葉市':'千葉県','横浜市':'神奈川県','川崎市':'神奈川県','相模原市':'神奈川県','新潟市':'新潟県','静岡市':'静岡県','浜松市':'静岡県','名古屋市':'愛知県','京都市':'京都府','京都型':'京都府','東京港':'東京都','大阪市':'大阪府','堺市':'大阪府','神戸市':'兵庫県','岡山市':'岡山県','広島市':'広島県','北九州市':'福岡県','福岡市':'福岡県','熊本市':'熊本県'}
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
def place(title,inst,area,owner):
    """実施する自治体を読み取り、(地域,市区町村)を返す。自治体の制度なのに「全国」と登録されているものがあるため。"""
    text=f'{inst} {title}'
    ps=[p for p in PREF if p in area] if '全国' not in area else []
    town=[t for t,own in owner.items() if len(t)>=3 and t in text and '都市' not in t and (set(ps)&set(own) if ps else len(own)==1 or any(p in text for p in own))]
    town=max(town,key=len) if town and len(ps)<2 else ''
    if '全国' in area:
        p=next((p for p in PREF if p in inst),None) or next((p for p in PREF if p in title),None) or next((p for c,p in CITY.items() if c in text),None)
        if not p and town:p=owner[town][0]
        return (p,town if p in owner.get(town,()) else '') if p else ('全国','')
    return area,town
# 詳しい説明を読んでも分からず、自治体のサイトで確かめたもの
KNOWN=[(re.compile('SDGsファイナンス支援|在宅人工呼吸器使用難病患者非常用電源'),'東京都')]
def hint(title,d):
    """「全国」と登録された制度の説明から、実は1つの自治体だけのものを見分ける。分からなければ「?」。"""
    for k,p in KNOWN:
        if k.search(title):return p
    a=d.get('target_area_detail') or ''
    ps=[p for p in PREF if p in a]
    if len(ps)==1:return ps[0]
    t=re.sub(r'<[^>]+>','',' '.join(str(d.get(k) or '') for k in('subsidy_catch_phrase','detail','target_area_detail')))
    if not re.search(r'(?<![一-龥])(都|道|府|県|市|区|町|村)内(に|の|で|事業|中小|企業)',t):return ''
    if re.search(r'(?<![一-龥])都内(に|の|で|事業|中小|企業)',t):return '東京都'
    ps=[p for p in PREF if p in t];return ps[0] if len(ps)==1 else '?'
def rate(s):
    """「1/2」だけだと表計算ソフトが日付に変えるので、書き方を変える。"""
    s=clean(s or '');m=re.fullmatch(r'(\d+)[/／](\d+)',s)
    if m:return f'{m[2]}分の{m[1]}'
    return s if len(s)<=40 else s[:38]+'…'
def row(x,first,owner):
    h=x.get('hint') if '全国' in (x.get('target_area_search') or '') else ''
    where,town=place(x['title'],x.get('institution_name') or '',x.get('target_area_search') or '',owner)
    if h and where=='全国':where='' if h=='?' else h
    e=day(x.get('acceptance_end_datetime'))
    m=x.get('subsidy_max_limit') or 0
    return dict(zip(HEAD,[x['title'].strip(),kind(x['title']),where,m or '',e.isoformat() if e else '',limit(x.get('target_number_of_employees')),
        x.get('industry') or '',x.get('use_purpose') or '',rate(x.get('subsidy_rate')),x.get('front_subsidy_detail_page_url') or f"https://www.jgrants-portal.go.jp/subsidy/{x['id']}",'' if first<=START else first,TODAY.isoformat(),'Jグランツ','','',town,x.get('institution_name') or '']))
def keep(x,today=TODAY):
    e=day(x.get('acceptance_end_datetime'));s=day(x.get('acceptance_start_datetime'))
    return bool(x.get('title')) and not SKIP.search(x['title']) and e is not None and e>=today and (s is None or s<=today)
def search(k):
    q=urllib.parse.urlencode({'keyword':k,'sort':'acceptance_end_datetime','order':'ASC','acceptance':1})
    return get(f'{API}?{q}').get('result',[])
def detail(i,x,c):
    """詳細は添付ファイルごと返ってきて重いので、締切が変わったときだけ取り直す。"""
    stamp=x.get('acceptance_end_datetime');first=c.get('first',TODAY.isoformat())
    if c.get('stamp')==stamp and 'hint' in c:return c
    try:d=(get(f'{API}/id/{i}').get('result') or [{}])[0]
    except Exception as e:
        print('詳細を取れませんでした。次回やり直します',i,e);return {**c,'stamp':None,'first':first}
    return {'stamp':stamp,'first':first,'hint':hint(x['title'],d),**{k:d.get(k) for k in('industry','use_purpose','subsidy_rate','front_subsidy_detail_page_url','institution_name')}}
def clean(v):return re.sub(r'\s+',' ',str(v)).strip()
def main():
    found={}
    with ThreadPoolExecutor(4) as ex:
        for xs in ex.map(search,KEYS):
            for x in xs:found[x['id']]=x
    live={i:x for i,x in found.items() if keep(x)}
    if len(live)<20:sys.exit(f'件数が少なすぎるため、前回のデータを残します: {len(live)}')
    cp=D/'cache.json';cache=json.loads(cp.read_text()) if cp.exists() else {}
    tp=D/'towns.json';owner=json.loads(tp.read_text()) if tp.exists() else {} # 市区町村名→都道府県。local.py が作る
    rows=[]
    with ThreadPoolExecutor(4) as ex:new=dict(zip(live,ex.map(lambda i:detail(i,live[i],cache.get(i,{})),live)))
    for i,x in live.items():rows.append(row({**x,**{k:v for k,v in new[i].items() if k not in('stamp','first')}},new[i]['first'],owner))
    with open(D/'curated.csv',encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if not r['締切'] or r['締切']>=TODAY.isoformat():rows.append(r)
    rows.sort(key=lambda r:(r['締切'] or '9999',r['制度名']))
    with open(D/'seido.csv','w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,HEAD);w.writeheader();w.writerows({k:clean(r.get(k,'')) for k in HEAD} for r in rows)
    cp.write_text(json.dumps(new,ensure_ascii=False,indent=0,sort_keys=True))
    print(len(found),len(live),len(rows));print('地域を直したもの',[(live[i]['title'][:30],c['hint'],live[i].get('target_area_search','')[:8]) for i,c in new.items() if c.get('hint') and '全国' in (live[i].get('target_area_search') or '')])
if __name__=='__main__':main()
