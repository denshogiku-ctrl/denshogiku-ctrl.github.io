"""自動では集められない制度(Jグランツに載らないもの)。確認日は、公式ページを人かClaudeが見た日に直す。"""
import csv;from pathlib import Path
CK='2026-12-28';B='https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/'
K=B+'koyou_roudou/koyou/kyufukin/'
R=[]
def a(n,kind,area,mx,end,emp,ind,use,rate,url,note,src='厚生労働省',need='○',new=False):R.append([n,kind,area,mx,end,emp,ind,use,rate,url,CK if new else '',CK,src,need,note])
a('小規模事業者持続化補助金(一般型・通常枠)次回','補助金','全国',500000,'',20,'','販路拡大・海外展開をしたい','3分の2','https://r6.jizokukahojokin.info/','次回の日程は未発表。第20回は2026年12月15日に終了。人数の基準は業種で5人か20人','補助金事務局','')
a('デジタル化・AI導入補助金2026(通常枠・インボイス枠・複数者連携枠)','補助金','全国',4500000,'2027-01-07','','','設備整備・IT導入をしたい','1/2〜4/5','https://mirasapo-plus.go.jp/subsidy/ithojo/','17時締切。上限額と補助率は枠で違う。2027年1月4日10時まで申請システムが停止','中小企業庁','')
a('デジタル化・AI導入補助金2026(セキュリティ対策推進枠)','補助金','全国',1500000,'2027-01-07','','','設備整備・IT導入をしたい','小規模は3分の2以内、中小は2分の1以内','https://it-shien.smrj.go.jp/applicant/subsidy/security/','17時締切。2027年1月4日10時まで申請システムが停止','中小企業庁','')
a('業務改善助成金(次回)','助成金','全国','','','','','雇用・職場環境を改善したい','','https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/package_00007.html','今年度の受付は2026年11月30日に終了。次回は最低賃金の時期に合わせて発表を確認')
for n,ind,use,u,note in [
('キャリアアップ助成金(正社員化コース)','','雇用',B+'koyou_roudou/part_haken/jigyounushi/career.html','有期雇用などの従業員を正社員にする'),
('キャリアアップ助成金(賃金規定等改定コース)','','雇用',B+'koyou_roudou/part_haken/jigyounushi/career.html','有期雇用などの基本給を3%以上増やす'),
('キャリアアップ助成金(賞与・退職金制度導入コース)','','雇用',B+'koyou_roudou/part_haken/jigyounushi/career.html','有期雇用などに賞与や退職金の制度を作る'),
('キャリアアップ助成金(短時間労働者労働時間延長支援コース)','','雇用',B+'koyou_roudou/part_haken/jigyounushi/career.html','社会保険の適用に合わせて労働時間を延ばす'),
('人材開発支援助成金(人材育成支援コース)','','人材',K+'d01-1.html','仕事に関係する10時間以上の訓練を行う'),
('人材開発支援助成金(人への投資促進コース)','','人材',K+'d01-1.html','デジタル人材の育成や、定額制の訓練を行う'),
('人材開発支援助成金(事業展開等リスキリング支援コース)','','人材',K+'d01-1.html','新しい分野に必要な知識や技能の訓練を行う'),
('トライアル雇用助成金(一般トライアルコース)','','雇用',B+'koyou_roudou/koyou/newpage_16286.html','就職が難しい求職者を試しに雇う'),
('特定求職者雇用開発助成金(特定就職困難者コース)','','雇用',K+'tokutei_konnan.html','高年齢者、障害者、母子家庭の母などを雇う'),
('特定求職者雇用開発助成金(中高年層安定雇用支援コース)','','雇用',K+'chuukou.html','正規雇用が難しかった中高年を正社員で雇う'),
('両立支援等助成金(出生時両立支援コース)','','雇用',B+'kodomo/shokuba_kosodate/ryouritsu01/','男性の育児休業の取得を進める'),
('両立支援等助成金(育児休業等支援コース)','','雇用',B+'kodomo/shokuba_kosodate/ryouritsu01/','育児休業の取得と職場復帰を進める'),
('両立支援等助成金(介護離職防止支援コース)','','雇用',B+'kodomo/shokuba_kosodate/ryouritsu01/','仕事と介護の両立を支える'),
('人材確保等支援助成金(雇用管理制度・雇用環境整備助成コース)','','雇用',B+'0000199292_00005.html','雇用の制度や機器を整え、離職を減らす'),
('人材確保等支援助成金(外国人労働者就労環境整備助成コース)','','雇用',K+'gaikokujin.html','外国人の従業員が働きやすい環境を整える'),
('人材確保等支援助成金(テレワークコース)','','雇用',B+'telework_zyosei_R3.html','テレワークを導入する'),
('65歳超雇用推進助成金(65歳超継続雇用促進コース)','','雇用','https://www.mhlw.go.jp/stf/newpage_52738.html','65歳以上への定年の引き上げなどを行う'),
('雇用調整助成金','','雇用',K+'pageL07_20200515.html','事業を縮小しても、休業などで雇用を守る')]:
    a(n,'助成金','全国','','','',ind,{'雇用':'雇用・職場環境を改善したい','人材':'人材育成を行いたい'}[use],'',u,note+'。受付の期間や事前の届出は公式ページで確認')
H='制度名,種類,地域,上限額,締切,従業員の上限,業種,目的,補助率,公式ページ,初めて載せた日,確認日,情報源,雇用が必要,備考'.split(',')
with open(Path(__file__).resolve().parent.parent/'data/curated.csv','w',encoding='utf-8',newline='') as f:w=csv.writer(f);w.writerow(H);w.writerows(R)
print(len(R))
