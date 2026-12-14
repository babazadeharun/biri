from flask import request, jsonify, session
from datetime import datetime
import json

def eligible(c,p,j):
 from v12 import matches
 if not matches(p,j): return False
 if not j['slot']: return True
 return bool(c.execute('SELECT 1 FROM slots13 WHERE pro=? AND slot=? AND NOT EXISTS (SELECT 1 FROM jobs JOIN offers ON offers.id=jobs.chosen WHERE offers.pro=? AND jobs.slot=? AND jobs.status=\'accepted\')',(p['id'],j['slot'],p['id'],j['slot'])).fetchone())

def install(app,db):
 with db() as c:
  c.executescript('CREATE TABLE IF NOT EXISTS slots13(pro INTEGER,slot TEXT,PRIMARY KEY(pro,slot)); CREATE TABLE IF NOT EXISTS subs13(service TEXT,name TEXT,active INTEGER DEFAULT 1,questions TEXT,PRIMARY KEY(service,name)); CREATE TABLE IF NOT EXISTS meta13(key TEXT PRIMARY KEY);')
  for col in ['slot','answers']:
   if col not in [r[1] for r in c.execute('PRAGMA table_info(jobs)')]: c.execute('ALTER TABLE jobs ADD COLUMN '+col+" TEXT DEFAULT ''")
  if not c.execute("SELECT 1 FROM meta13 WHERE key='seed'").fetchone():
   for service,names in json.load(open(__import__('os').path.join(app.root_path,'catalog13.json'))).items():
    for name in names: c.execute('INSERT OR IGNORE INTO subs13 VALUES(?,?,1,?)',(service,name,json.dumps(['İşin həcmi və tələbləri','Xüsusi şərtlər'] if service not in QUESTIONS else QUESTIONS[service],ensure_ascii=False)))
   c.execute("INSERT INTO meta13 VALUES('seed')")
 @app.route('/api/v13/catalog',methods=['GET','POST'])
 def catalog():
  with db() as c:
   admin=c.execute("SELECT 1 FROM users WHERE id=? AND role='admin' AND blocked=0",(session.get('uid'),)).fetchone()
   if request.method=='POST':
    if not admin:return jsonify(error='İcazə yoxdur'),403
    d=request.json; s=d.get('service'); n=d.get('name'); q=d.get('questions'); a=d.get('active')
    if not isinstance(n,str) or not n.strip() or len(n)>100 or not isinstance(q,list) or not 1<=len(q)<=12 or any(not isinstance(x,str) or not x.strip() or len(x)>200 for x in q) or type(a)!=int or a not in (0,1) or not c.execute('SELECT 1 FROM categories WHERE name=?',(s,)).fetchone():return jsonify(error='Yanlış məlumat'),400
    c.execute('INSERT INTO subs13 VALUES(?,?,?,?) ON CONFLICT(service,name) DO UPDATE SET active=excluded.active,questions=excluded.questions',(s,n.strip(),a,json.dumps(q,ensure_ascii=False)))
   return jsonify([dict(r,questions=json.loads(r['questions'])) for r in c.execute('SELECT subs13.* FROM subs13 JOIN categories ON categories.name=service '+('' if admin else 'WHERE subs13.active=1 AND categories.active=1')+' ORDER BY service,name')])
 @app.route('/api/v13/slots',methods=['GET','POST'])
 def slots():
  with db() as c:
   uid=session.get('uid'); p=c.execute("SELECT * FROM users WHERE id=? AND role='pro' AND blocked=0",(uid,)).fetchone()
   if not p:return jsonify(error='İcazə yoxdur'),403
   if request.method=='POST':
    d=request.json; slot=d.get('slot',''); enabled=d.get('enabled')
    if not valid_slot(slot) or type(enabled)!=bool:return jsonify(error='Yanlış tarix və saat'),400
    if enabled:c.execute('INSERT OR IGNORE INTO slots13 VALUES(?,?)',(uid,slot))
    else:c.execute('DELETE FROM slots13 WHERE pro=? AND slot=?',(uid,slot))
   return jsonify(slots=[r[0] for r in c.execute('SELECT slot FROM slots13 WHERE pro=? ORDER BY slot',(uid,))],booked=[r[0] for r in c.execute("SELECT jobs.slot FROM jobs JOIN offers ON offers.id=jobs.chosen WHERE offers.pro=? AND jobs.status='accepted'",(uid,))])

def valid_slot(s):
 try:return datetime.strptime(s,'%Y-%m-%dT%H:%M').strftime('%Y-%m-%dT%H:%M')==s
 except (ValueError,TypeError):return False

QUESTIONS={'Ev təmiri':['Sahə (m²)','Təmirin növü'],'Təmizlik':['Otaq sayı','Sahə (m²)'],'Foto və video':['Tədbirin növü','Çəkiliş müddəti'],'Fərdi dərslər':['Səviyyə','Dərs formatı'],'Yükdaşıma':['Başlanğıc ünvan','Son ünvan'],'Gözəllik':['Xidmətin detalları','Şəxs sayı'],'Toy və tədbirlər':['Qonaq sayı','Tədbir məkanı'],'İT xidmətləri':['Cihaz və ya layihə','Texniki tələb'],'Heyvan baxımı':['Heyvan növü','Baxım müddəti'],'Biznes xidmətləri':['Biznes sahəsi','Gözlənilən nəticə']}
