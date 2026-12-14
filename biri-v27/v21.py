import json, unicodedata
from pathlib import Path
from flask import request, jsonify, session

def norm(s):
 return ''.join(x for x in unicodedata.normalize('NFKD',str(s).casefold().replace('ı','i').replace('ə','e')) if not unicodedata.combining(x))

def install(app,db):
 data=json.loads(Path(app.root_path,'catalog21.json').read_text())
 with db() as c:
  c.executescript('CREATE TABLE IF NOT EXISTS regions21(city TEXT PRIMARY KEY, districts TEXT NOT NULL, active INTEGER DEFAULT 1); CREATE TABLE IF NOT EXISTS aliases21(service TEXT,name TEXT,aliases TEXT,PRIMARY KEY(service,name));')
  if not c.execute("SELECT 1 FROM meta13 WHERE key='seed21'").fetchone():
   for x in data['items']:
    c.execute('INSERT OR IGNORE INTO subs13 VALUES(?,?,1,?)',(x['service'],x['name'],json.dumps(x['questions'],ensure_ascii=False)))
    c.execute('INSERT OR IGNORE INTO aliases21 VALUES(?,?,?)',(x['service'],x['name'],json.dumps(x['aliases'],ensure_ascii=False)))
   for city,d in data['regions'].items():c.execute('INSERT OR IGNORE INTO regions21 VALUES(?,?,1)',(city,json.dumps(d,ensure_ascii=False)))
   c.execute("INSERT INTO meta13 VALUES('seed21')")
 @app.get('/api/v21/catalog')
 def catalog21():
  q=norm(request.args.get('q','').strip()[:100]); out=[]
  with db() as c:
   for r in c.execute('SELECT s.service,s.name,s.questions,a.aliases FROM subs13 s JOIN categories c ON c.name=s.service LEFT JOIN aliases21 a ON a.service=s.service AND a.name=s.name WHERE s.active=1 AND c.active=1 ORDER BY s.service,s.name'):
    x=dict(r);x['aliases']=json.loads(x['aliases'] or '[]');x['questions']=json.loads(x['questions']);
    if not q or q in norm(' '.join([x['service'],x['name'],*x['aliases']])):out.append(x)
   return jsonify(items=out,regions={r['city']:json.loads(r['districts']) for r in c.execute('SELECT * FROM regions21 WHERE active=1 ORDER BY city')})
 @app.route('/api/v21/regions',methods=['GET','POST'])
 def regions21():
  with db() as c:
   if not c.execute("SELECT 1 FROM users WHERE id=? AND role='admin' AND blocked=0",(session.get('uid'),)).fetchone():return jsonify(error='Forbidden'),403
   if request.method=='POST':
    d=request.json;city=d.get('city'); districts=d.get('districts');active=d.get('active')
    if not isinstance(city,str) or not city.strip() or len(city)>80 or not isinstance(districts,list) or len(districts)>200 or any(not isinstance(x,str) or not x.strip() or len(x)>100 for x in districts) or type(active)!=int or active not in (0,1):return jsonify(error='Invalid data'),400
    c.execute('INSERT INTO regions21 VALUES(?,?,?) ON CONFLICT(city) DO UPDATE SET districts=excluded.districts,active=excluded.active',(city.strip(),json.dumps(districts,ensure_ascii=False),active))
   return jsonify([dict(r,districts=json.loads(r['districts'])) for r in c.execute('SELECT * FROM regions21 ORDER BY city')])
