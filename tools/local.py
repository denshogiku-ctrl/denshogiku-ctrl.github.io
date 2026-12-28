"""県と市区町村の制度を「サイタくん」の公開データ(CDLA-Permissive-2.0)から取り込み、都道府県ごとのCSVを作る。"""
import collections,csv,json,re,sys,unicodedata,urllib.request
from pathlib import Path
from update import D,HEAD,PREF,TODAY,SKIP,clean,place
URL='https://www.subsidy-support.tech/data/subsidies/all'
SLUG=dict(zip(PREF,'hokkaido aomori iwate miyagi akita yamagata fukushima ibaraki tochigi gunma saitama chiba tokyo kanagawa niigata toyama ishikawa fukui yamanashi nagano gifu shizuoka aichi mie shiga kyoto osaka hyogo nara wakayama tottori shimane okayama hiroshima yamaguchi tokushima kagawa ehime kochi fukuoka saga nagasaki kumamoto oita miyazaki kagoshima okinawa'.split()))
P2=HEAD[:HEAD.index('市区町村')+1]
MOKU={'capex':'設備整備・IT導入をしたい','it_intro':'設備整備・IT導入をしたい','it':'設備整備・IT導入をしたい','market':'販路拡大・海外展開をしたい','export':'販路拡大・海外展開をしたい','hr':'雇用・職場環境を改善したい','training':'人材育成を行いたい','startup':'新たな事業を行いたい','rd':'研究開発・実証事業を行いたい','energy':'エコ・SDGs活動支援がほしい','env':'エコ・SDGs活動支援がほしい','succession':'事業を引き継ぎたい'}
KIGEN={'rolling':'随時受付','until_budget':'予算がなくなると終了','fiscal_year':'年度ごとの受付'}
# 会社や店が使うものではない制度と、一覧に出しても役に立たない見出し
OUT=re.compile(r'移住|就業支援金|セーフティネット保証|信用保証|融資制度|先端設備等導入計画|会に参加される方|受験料|奨学|^【国】|水道未普及|自治会|遊休農地|任期[0-9０-９]|補助員の?.{0,6}募集|ひとり親|要綱.{0,30}(改正|制定)')
# 県の制度として届くが、名前の頭に市町村名がある制度
CITYNAME=re.compile(r'^(?:令和\d+年度)?\s*【?(?:.{2,3}[都道府県])?([一-龥ぁ-んァ-ヶ]{1,6}?[市町村])(?![町村区場民内])')
def town_of(t):
    if re.match('【?京都市',t):return '京都市'
    m=CITYNAME.match(t)
    return m[1] if m and not re.search('農|漁|都市|山村|部|見本|県|区',m[1]) else ''
def title(t):
    t=clean(t);t=re.sub(r'^(【[^】]*】)?\s*補助金・助成金\s*[:：]\s*','',t)
    if t.startswith('「') and t.endswith('」') and t.count('「')==1:t=t[1:-1]
    return re.sub(r'(のご案内|について)$','',t).strip()
def norm(t):
    t=unicodedata.normalize('NFKC',t);t=re.sub(r'【.*?】|\(.*?\)|令和\d+年度|\d{4}年度|について|のご案内|の募集|\s','',t)
    return re.sub(r'[「」『』・\-_ー~〜!！]','',t)
def same(a,b):return a==b or (min(len(a),len(b))>=8 and (a in b or b in a))
def rate(p):return f'{p:g}%以内' if isinstance(p,(int,float)) and 0<p<=100 else ''
def local_row(x,day):
    k=x.get('deadline_kind');note='' if x.get('application_deadline') else KIGEN.get(k,'締切は公式ページで確認')
    d=clean(x.get('description') or '');d=d if len(d)<=80 else d[:78]+'…'
    ps=list(dict.fromkeys(MOKU[p] for p in x.get('purposes') or [] if p in MOKU))
    t=title(x['title']);kind=next((w for w in('奨励金','助成金','給付金') if w in t),'補助金')
    ind='農業、林業 / 漁業' if set(x.get('categories') or [])=={'agriculture'} else ''
    return dict(zip(P2,[t,kind,'',x.get('maximum_amount') or '',(x.get('application_deadline') or '')[:10],'',ind,' / '.join(ps),rate(x.get('subsidy_rate')),x.get('detailed_url') or '','',day,'サイタくん','','。'.join(s for s in(note,d) if s),x.get('municipality') or '']))
def keep(x):
    e=(x.get('application_deadline') or '')[:10]
    return x.get('gov_level') in('prefecture','municipal') and x.get('is_open',True) and x.get('record_kind') in(None,'program','unknown') and x.get('support_type') not in('loan','credit_guarantee','interest_subsidy','tax','equity','crowdfunding') and x.get('title') and len(title(x['title']))>=5 and not re.fullmatch(r'.{2,3}[都道府県].{1,6}[市区町村]',title(x['title'])) and not OUT.search(x['title']) and not SKIP.search(x['title']) and x.get('detailed_url') and (not e or e>=TODAY.isoformat())
def owners(items):
    o=collections.defaultdict(set)
    for x in items:
        if x.get('municipality'):o[x['municipality']].update(p for p in x.get('prefectures') or [] if p in SLUG)
    return {t:sorted(ps) for t,ps in sorted(o.items()) if ps}
def build(items,national,day):
    """都道府県ごとの行を作る。Jグランツ側の制度名に市の名前があれば、市区町村の欄に入れる。"""
    owner=owners(items);base=[]
    for r in national:
        r=dict(r)
        if r['情報源']=='Jグランツ':r['地域'],r['市区町村']=place(r['制度名'],r['実施機関'],r['地域'],owner)
        base.append(r)
    out={}
    for p in PREF:
        rows=[r for r in base if '全国' in r['地域'] or p in r['地域']] # 地域が空のもの(判定できない)は出さない
        seen=[(r['市区町村'],norm(r['制度名'])) for r in rows]
        for x in sorted(items,key=lambda x:x.get('gov_level')!='prefecture'):
            if p not in(x.get('prefectures') or []) or not keep(x) or any(q!=p and q+'内' in x['title'] for q in PREF):continue
            r=local_row(x,day);r['地域']=p;n=norm(r['制度名'])
            if any(m in('',r['市区町村']) and same(n,o) for m,o in seen):continue
            seen.append((r['市区町村'],n));rows.append(r)
        for i,r in enumerate(rows):
            if not r['市区町村'] and r['地域']==p and town_of(r['制度名']):rows[i]={**r,'市区町村':town_of(r['制度名'])}
        uniq={}
        for r in rows:uniq.setdefault((norm(r['制度名']),r['市区町村'],r['締切'],r['公式ページ']),r) # 市区町村を埋めた後に重なった行を1つにする
        rows=list(uniq.values())
        rows.sort(key=lambda r:(r['締切'] or '9999',r['制度名']));out[p]=rows
    return out
def main():
    q=urllib.request.Request(URL,headers={'Accept':'application/json','User-Agent':'seido-data/1.0'})
    with urllib.request.urlopen(q,timeout=90) as r:j=json.load(r)
    items=next(v for v in j.values() if isinstance(v,list) and len(v)>1000) if isinstance(j,dict) else j
    if len(items)<3000:sys.exit(f'件数が少なすぎるため、前回のデータを残します: {len(items)}')
    day=str((j.get('updated_at') or j.get('generated_at') or TODAY.isoformat()) if isinstance(j,dict) else TODAY)[:10]
    fp=D/'first_seen.json';first=json.loads(fp.read_text()) if fp.exists() else {}
    fresh=not first;now={str(x['id']):first.get(str(x['id']),'' if fresh else TODAY.isoformat()) for x in items}
    fp.write_text(json.dumps(now,sort_keys=True,indent=0))
    byurl={(x.get('detailed_url'),title(x.get('title') or '')):now[str(x['id'])] for x in items}
    with open(D/'seido.csv',encoding='utf-8') as f:national=list(csv.DictReader(f))
    (D/'towns.json').write_text(json.dumps(owners(items),ensure_ascii=False,indent=0))
    out=build(items,national,day);(D/'pref').mkdir(exist_ok=True)
    fixed={r['公式ページ']:r for rs in out.values() for r in rs if r['情報源']=='Jグランツ'}
    with open(D/'seido.csv','w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,HEAD);w.writeheader();w.writerows({k:(fixed.get(r['公式ページ']) or r).get(k,'') for k in HEAD} for r in national)
    for p,rows in out.items():
        if len(rows)>990:rows=rows[:990]
        with open(D/'pref'/f'{SLUG[p]}.csv','w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,P2);w.writeheader()
            for r in rows:
                if r['情報源']=='サイタくん':r['初めて載せた日']=byurl.get((r['公式ページ'],r['制度名']),'')
                w.writerow({k:clean(r.get(k,'')) for k in P2})
    # どんな値が入ってくるかの控え
    C=collections.Counter;v={k:C(str(x.get(k)) for x in items).most_common(30) for k in('gov_level','support_type','eligible_scale','record_kind','deadline_kind')}
    v.update({k:C(y for x in items for y in x.get(k) or []).most_common(60) for k in('purposes','categories')});v['keys']=[k for k,w in j.items() if not isinstance(w,list)] if isinstance(j,dict) else []
    v['rows']={p:len(r) for p,r in out.items()}
    (D/'local_values.json').write_text(json.dumps(v,ensure_ascii=False,indent=1))
    print(len(items),sum(len(r) for r in out.values()),day)
if __name__=='__main__':main()
