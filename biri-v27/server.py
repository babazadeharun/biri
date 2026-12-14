from flask import Flask, request, session, jsonify, send_from_directory
import sqlite3, os, secrets, base64, io
from v13 import eligible, valid_slot
from v22 import ranked
import json
from PIL import Image
from werkzeug.security import generate_password_hash, check_password_hash
class BiriFlask(Flask):
 def add_url_rule(self, rule, endpoint=None, view_func=None, **options):
  if endpoint is None and view_func is not None:
   endpoint=view_func.__module__+'.'+view_func.__qualname__
  return super().add_url_rule(rule, endpoint, view_func, **options)
app=BiriFlask(__name__,static_folder='public',static_url_path='')
app.secret_key=os.environ.get('SECRET_KEY') or secrets.token_hex(32)
if (os.getenv('BIRI_HTTPS')=='1' or os.getenv('VERCEL')) and len(os.getenv('SECRET_KEY',''))<32:
 raise RuntimeError('Production requires SECRET_KEY of at least 32 characters')
def db():
 if os.getenv("DATABASE_URL"):
  from cloud_db import Connection
  return Connection(os.environ["DATABASE_URL"])
 if os.getenv("VERCEL"): raise RuntimeError("DATABASE_URL required on Vercel")
 c=sqlite3.connect(os.getenv('BIRI_DB_PATH',os.path.join(os.path.dirname(__file__),'biri.db')),timeout=10);c.row_factory=sqlite3.Row;return c
with db() as c:
 c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,password TEXT,role TEXT,service TEXT);CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY,owner INTEGER,service TEXT,city TEXT,details TEXT,status TEXT DEFAULT 'open',chosen INTEGER);CREATE TABLE IF NOT EXISTS offers(id INTEGER PRIMARY KEY,job INTEGER,pro INTEGER,price REAL,note TEXT,UNIQUE(job,pro));CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,offer INTEGER,sender INTEGER,body TEXT);CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY,job INTEGER UNIQUE,pro INTEGER,service TEXT,score INTEGER,body TEXT);''')
with db() as c:
 if 'blocked' not in [r[1] for r in c.execute('PRAGMA table_info(users)')]:c.execute('ALTER TABLE users ADD COLUMN blocked INTEGER NOT NULL DEFAULT 0')
 c.execute('CREATE TABLE IF NOT EXISTS categories(name TEXT PRIMARY KEY, active INTEGER NOT NULL DEFAULT 1)')
 c.execute('CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, actor INTEGER, action TEXT, target TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)')
 for n in json.load(open(os.path.join(app.root_path,'catalog13.json'))):c.execute('INSERT OR IGNORE INTO categories(name) VALUES(?)',(n,))
with db() as c:
 for col,typ in [('bio',"TEXT DEFAULT ''"),('experience','INTEGER DEFAULT 0'),('verified','INTEGER DEFAULT 0'),('credits','INTEGER DEFAULT 0')]:
  if col not in [r[1] for r in c.execute('PRAGMA table_info(users)')]:c.execute('ALTER TABLE users ADD COLUMN '+col+' '+typ)
 c.executescript("""CREATE TABLE IF NOT EXISTS portfolio(id INTEGER PRIMARY KEY, pro INTEGER, image TEXT); CREATE TABLE IF NOT EXISTS ledger(id INTEGER PRIMARY KEY, user INTEGER, amount INTEGER, reason TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP); CREATE TABLE IF NOT EXISTS notices(id INTEGER PRIMARY KEY, user INTEGER, body TEXT, seen INTEGER DEFAULT 0); CREATE TABLE IF NOT EXISTS complaints(id INTEGER PRIMARY KEY, user INTEGER, body TEXT, resolved INTEGER DEFAULT 0); CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value INTEGER); INSERT OR IGNORE INTO settings VALUES('offer_cost',1);""")
 if 'image' not in [r[1] for r in c.execute('PRAGMA table_info(categories)')]:c.execute('ALTER TABLE categories ADD COLUMN image TEXT')
app.config.update(MAX_CONTENT_LENGTH=5*1024*1024,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax')
def clean_image(value):
 raw=base64.b64decode(value.split(',',1)[1],validate=True)
 if len(raw)>3*1024*1024:raise ValueError()
 im=Image.open(io.BytesIO(raw));im.thumbnail((1200,1200));out=io.BytesIO();im.convert('RGB').save(out,format='JPEG',quality=85)
 return 'data:image/jpeg;base64,'+base64.b64encode(out.getvalue()).decode()
@app.cli.command('create-admin')
def create_admin():
 import click
 email=click.prompt('Email').strip().lower();pw=click.prompt('Password',hide_input=True,confirmation_prompt=True)
 if len(pw)<12:raise click.ClickException('Minimum 12 characters')
 with db() as c:c.execute('INSERT INTO users(name,email,password,role,service) VALUES(?,?,?,?,?)',('Admin',email,generate_password_hash(pw),'admin',''))
@app.get('/')
def home():return send_from_directory(app.static_folder,'index.html')
@app.route('/api/<action>',methods=['GET','POST'])
def api(action):
 d=request.get_json(silent=True) or {}; uid=session.get('uid')
 with db() as c:
  u=c.execute('SELECT id,name,role,service,bio,experience,verified,credits FROM users WHERE id=? AND blocked=0',(uid,)).fetchone()
  def rows(sql,args=()):return [dict(r) for r in c.execute(sql,args)]
  def fail(s='Əməliyyat mümkün deyil',code=400):return jsonify(error=s),code
  if action=='catalog':return jsonify(reviews=rows('SELECT service,score,body,pro FROM reviews'),pros=rows("SELECT id,name,service,verified,premium_until>unixepoch() AS premium,sponsor_until>unixepoch() AS sponsored FROM users WHERE role='pro' AND blocked=0 ORDER BY sponsored DESC,premium DESC,id"),categories=rows('SELECT name,image FROM categories WHERE active=1'))
  if action=='profile':
   p=c.execute("SELECT id,name,service,bio,experience,verified FROM users WHERE id=? AND role='pro' AND blocked=0",(request.args.get('id'),)).fetchone()
   if not p:return fail(code=404)
   return jsonify(profile=dict(p),portfolio=rows('SELECT id,image FROM portfolio WHERE pro=?',(p['id'],)),reviews=rows('SELECT score,body FROM reviews WHERE pro=?',(p['id'],)))
  if action=='me':return jsonify(dict(u) if u else None)
  if request.method!='POST':return fail(code=405)
  if action=='register':
   name=str(d.get('name','')).strip();email=str(d.get('email','')).strip().lower();pw=str(d.get('password',''));role=d.get('role');service=str(d.get('service',''))
   if not name or len(name)>120 or len(email)>254 or '@' not in email or not 8<=len(pw)<=256 or role not in ('customer','pro') or (role=='pro' and not c.execute('SELECT 1 FROM categories WHERE name=? AND active=1',(service,)).fetchone()):return fail('Məlumatları düzgün daxil edin.')
   try:uid=c.execute('INSERT INTO users(name,email,password,role,service) VALUES(?,?,?,?,?)',(name,email,generate_password_hash(pw),role,service)).lastrowid
   except sqlite3.IntegrityError:return fail('Bu e-poçt artıq qeydiyyatdadır.')
   from v17 import register_referral
   register_referral(c,uid,d.get('referral'))
   session.clear();session['uid']=uid;return jsonify(ok=True)
  if action=='login':
   if len(str(d.get('password','')))>256 or len(str(d.get('email','')))>254:return fail('Giriş məlumatları yanlışdır.',401)
   r=c.execute('SELECT * FROM users WHERE email=?',(str(d.get('email','')).lower().strip(),)).fetchone()
   if not r or r['blocked'] or not check_password_hash(r['password'],str(d.get('password',''))):return fail('Giriş məlumatları yanlışdır.',401)
   session.clear();session['uid']=r['id'];return jsonify(ok=True)
  if action=='logout':session.clear();return jsonify(ok=True)
  if not u:return fail('Əvvəlcə daxil olun.',401)
  if action=='profile_save' and u['role']=='pro':
   exp=d.get('experience');bio=str(d.get('bio',''))
   if type(exp) is not int or not 0<=exp<=80 or len(bio)>3000:return fail()
   c.execute('UPDATE users SET bio=?,experience=? WHERE id=?',(bio,exp,uid));return jsonify(ok=True)
  if action=='portfolio_add' and u['role']=='pro':
   if c.execute('SELECT count(*) FROM portfolio WHERE pro=?',(uid,)).fetchone()[0]>=12:return fail('Maksimum 12 şəkil.')
   try:im=clean_image(d.get('image',''))
   except Exception:return fail('Şəkil düzgün deyil.')
   c.execute('INSERT INTO portfolio(pro,image) VALUES(?,?)',(uid,im));return jsonify(ok=True)
  if action=='portfolio_delete' and u['role']=='pro':
   c.execute('DELETE FROM portfolio WHERE id=? AND pro=?',(d.get('id'),uid));return jsonify(ok=True)
  if action=='wallet' and u['role']=='pro':return jsonify(balance=u['credits'],cost=c.execute("SELECT value FROM settings WHERE key='offer_cost'").fetchone()[0],ledger=rows('SELECT amount,reason,created FROM ledger WHERE user=? ORDER BY id DESC',(uid,)))
  if action=='notices':return jsonify(items=rows('SELECT * FROM notices WHERE user=? ORDER BY id DESC',(uid,)))
  if action=='notices_read':c.execute('UPDATE notices SET seen=1 WHERE user=?',(uid,));return jsonify(ok=True)
  if action=='complaint':
   body=str(d.get('body','')).strip()
   if not body or len(body)>2000:return fail()
   c.execute('INSERT INTO complaints(user,body) VALUES(?,?)',(uid,body));return jsonify(ok=True)
  if action.startswith('admin_'):
   if u['role']!='admin':return fail(code=403)
   if action=='admin_data':return jsonify(users=rows('SELECT id,name,email,role,service,blocked,verified,credits FROM users'),jobs=rows('SELECT id,owner,service,city,status FROM jobs'),categories=rows('SELECT * FROM categories'),audit=rows('SELECT * FROM audit ORDER BY id DESC LIMIT 100'),complaints=rows('SELECT * FROM complaints'),cost=c.execute("SELECT value FROM settings WHERE key='offer_cost'").fetchone()[0])
   if action=='admin_credit':
    target=d.get('id');amount=d.get('amount')
    if type(amount) is not int or not 1<=amount<=100000:return fail()
    if not c.execute("UPDATE users SET credits=credits+? WHERE id=? AND role='pro'",(amount,target)).rowcount:return fail()
    c.execute('INSERT INTO ledger(user,amount,reason) VALUES(?,?,?)',(target,amount,'Admin balans əlavəsi'))
   elif action=='admin_cost':
    target=d.get('cost')
    if type(target) is not int or not 0<=target<=1000:return fail()
    c.execute("UPDATE settings SET value=? WHERE key='offer_cost'",(target,))
   elif action=='admin_verify':
    target=d.get('id');v=d.get('verified')
    if type(v) is not int or v not in (0,1):return fail()
    
    if v:return fail("V15 təsdiqləmə panelindən istifadə edin.")
    c.execute("UPDATE users SET verified=0 WHERE id=? AND role='pro'",(target,))
   elif action=='admin_resolve':
    target=d.get('id');c.execute('UPDATE complaints SET resolved=1 WHERE id=?',(target,))
   elif action=='admin_image':
    target=d.get('name')
    try:im=clean_image(d.get('image',''))
    except Exception:return fail('Şəkil düzgün deyil.')
    c.execute('UPDATE categories SET image=? WHERE name=?',(im,target))
   elif action=='admin_block':
    target=d.get('id');v=d.get('blocked')
    if type(v) is not int or v not in (0,1):return fail()
    if not c.execute("UPDATE users SET blocked=? WHERE id=? AND role!='admin'",(v,target)).rowcount:return fail()
   elif action=='admin_category':
    target=str(d.get('name','')).strip();v=d.get('active')
    if not target or len(target)>80 or type(v) is not int or v not in (0,1):return fail()
    c.execute('INSERT INTO categories(name,active) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET active=excluded.active',(target,v))
   elif action=='admin_cancel':
    target=d.get('id')
    if not c.execute("UPDATE jobs SET status='cancelled' WHERE id=? AND status IN ('open','accepted')",(target,)).rowcount:return fail()
   else:return fail(code=404)
   c.execute('INSERT INTO audit(actor,action,target) VALUES(?,?,?)',(uid,action,str(target)));return jsonify(ok=True)
  if action=='dashboard':
   jobs=rows('SELECT * FROM jobs WHERE owner=?',(uid,)) if u['role']=='customer' else rows("SELECT * FROM jobs WHERE (status='open' AND service=?) OR id IN (SELECT job FROM offers WHERE pro=?)",(u['service'],uid))
   if u['role']=='pro':
    pro=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
    jobs=[j for j in jobs if eligible(c,pro,j) or c.execute('SELECT 1 FROM offers WHERE job=? AND pro=?',(j['id'],uid)).fetchone()]
   for j in jobs:
    if u['role']=='pro' and j['status']=='open':
     j['details']=__import__('re').sub(r'(?i)[\w.+-]+@[\w.-]+\.[a-z]{2,}|(?:\+?\d[\d ()-]{7,}\d)', '[gizli]', j['details'])
     j.pop('answers',None);j.pop('owner',None)
    j['offers']=rows('SELECT offers.*,users.name,users.verified,users.experience,(SELECT AVG(score) FROM reviews WHERE reviews.pro=offers.pro) rating FROM offers JOIN users ON users.id=offers.pro WHERE job=?'+(' AND pro=?' if u['role']=='pro' else ''),(j['id'],uid) if u['role']=='pro' else (j['id'],))
   return jsonify(user=dict(u),jobs=jobs)
  if action=='create' and u['role']=='customer':
   vals=[str(d.get(k,'')).strip() for k in ('service','city','details')]
   if not all(vals) or len(vals[1])>100 or len(vals[2])>5000 or not c.execute('SELECT 1 FROM categories WHERE name=? AND active=1',(vals[0],)).fetchone():return fail()
   district=str(d.get('district','')).strip()[:100]; specialty=str(d.get('specialty','')).strip()[:100]
   slot=d.get('slot',''); answers=d.get('answers',[])
   if not valid_slot(slot):return fail('Tarix və saat tələb olunur.')
   sub=c.execute('SELECT questions FROM subs13 WHERE service=? AND name=? AND active=1',(vals[0],specialty)).fetchone()
   if not sub or not isinstance(answers,list) or len(answers)!=len(json.loads(sub[0])) or any(not isinstance(a,str) or not a.strip() or len(a)>1000 for a in answers):return fail('Anketi tamamlayın.')
   details=vals[2]+' · '+' · '.join(q+': '+a for q,a in zip(json.loads(sub[0]),answers))
   jid=c.execute('INSERT INTO jobs(owner,service,city,details,district,specialty,slot,answers) VALUES(?,?,?,?,?,?,?,?)',(uid,vals[0],vals[1],details,district,specialty,slot,json.dumps(answers,ensure_ascii=False))).lastrowid
   job=c.execute('SELECT * FROM jobs WHERE id=?',(jid,)).fetchone()
   for pid in ranked(c,job)[:5]:
    c.execute("INSERT INTO routes22 VALUES(?,?)",(jid,pid))
    c.execute("INSERT INTO notices(user,body) VALUES(?,?)",(pid,"Yeni uyğun sifariş: "+vals[0]))
   return jsonify(ok=True)
  j=c.execute('SELECT * FROM jobs WHERE id=?',(d.get('job'),)).fetchone()
  if action=='offer' and u['role']=='pro' and j and j['status']=='open' and j['service']==u['service']:
   try:
    price=float(d.get('price'))
    if isinstance(d.get('price'),bool) or not 0<price<=1000000 or len(str(d.get('note','')))>2000:raise ValueError()
   except (ValueError,TypeError):return fail('Qiymət düzgün deyil.')
   c.execute('BEGIN IMMEDIATE')
   pro=c.execute('SELECT * FROM users WHERE id=? AND blocked=0',(uid,)).fetchone()
   if not pro or not eligible(c,pro,j):return fail('Bu sifariş profilinizə uyğun deyil.',403)
   rate=c.execute('SELECT cost FROM service_rates WHERE service=?',(j['service'],)).fetchone()
   cost=rate[0] if rate else c.execute("SELECT value FROM settings WHERE key='offer_cost'").fetchone()[0]
   if c.execute('SELECT credits FROM users WHERE id=?',(uid,)).fetchone()[0]<cost:return fail('Kredit balansı kifayət deyil.')
   if not c.execute("SELECT 1 FROM jobs WHERE id=? AND status='open'",(j['id'],)).fetchone():return fail()
   try:oid=c.execute('INSERT INTO offers(job,pro,price,note) VALUES(?,?,?,?)',(j['id'],uid,price,str(d.get('note','')))).lastrowid
   except sqlite3.IntegrityError:return fail('Artıq təklif göndərmisiniz.')
   c.execute('INSERT INTO offer_cost22 VALUES(?,?)',(oid,cost))
   c.execute('UPDATE users SET credits=credits-? WHERE id=?',(cost,uid));c.execute('INSERT INTO ledger(user,amount,reason) VALUES(?,?,?)',(uid,-cost,'Qiymət təklifi'))
   c.execute('INSERT INTO notices(user,body) VALUES(?,?)',(j['owner'],'Yeni qiymət təklifi gəldi.'))
   return jsonify(ok=True)
  o=c.execute('SELECT offers.*,jobs.owner,jobs.status,jobs.chosen FROM offers JOIN jobs ON jobs.id=offers.job WHERE offers.id=?',(d.get('offer'),)).fetchone()
  if action in ('messages','message') and o and uid in (o['owner'],o['pro']):
   if action=='message':
    body=str(d.get('body','')).strip()
    if not body or len(body)>2000:return fail()
    c.execute('INSERT INTO messages(offer,sender,body) VALUES(?,?,?)',(o['id'],uid,body))
    c.execute('INSERT INTO notices(user,body) VALUES(?,?)',(o['pro'] if uid==o['owner'] else o['owner'],'Yeni mesajınız var.'))
   return jsonify(messages=rows('SELECT messages.*,users.name FROM messages JOIN users ON users.id=messages.sender WHERE offer=? ORDER BY messages.id',(o['id'],)))
  if action=='accept' and o and o['owner']==uid and o['status']=='open':
   c.execute('BEGIN IMMEDIATE')
   job=c.execute('SELECT * FROM jobs WHERE id=?',(o['job'],)).fetchone(); pro=c.execute('SELECT * FROM users WHERE id=? AND blocked=0',(o['pro'],)).fetchone()
   if job['status']!='open' or not pro or not eligible(c,pro,job):return fail('Bu vaxt artıq uyğun deyil.')
   c.execute("UPDATE jobs SET status='accepted',chosen=? WHERE id=?",(o['id'],o['job']));return jsonify(ok=True)
  if action=='complete' and j and j['owner']==uid and j['status']=='accepted':
   if not c.execute("UPDATE jobs SET status='completed' WHERE id=? AND status='accepted'",(j['id'],)).rowcount:return fail()
   return jsonify(ok=True)
  if action=='review' and j and j['owner']==uid and j['status']=='completed' and type(d.get('score')) is int and 1<=d['score']<=5:
   if not c.execute('SELECT 1 FROM trust15 WHERE user=? AND phone_ok=1',(uid,)).fetchone():return fail('Rəy üçün telefon təsdiqi tələb olunur.')
   body=str(d.get('body','')).strip()
   if len(body)>2000:return fail()
   chosen=c.execute('SELECT pro FROM offers WHERE id=? AND job=?',(j['chosen'],j['id'])).fetchone()
   if not chosen:return fail('Seçilmiş təklif tapılmadı.',409)
   pro=chosen['pro']
   if pro==uid:return fail()
   try:c.execute('INSERT INTO reviews(job,pro,service,score,body) VALUES(?,?,?,?,?)',(j['id'],pro,j['service'],d['score'],str(d.get('body',''))))
   except sqlite3.IntegrityError:return fail('Bu iş artıq qiymətləndirilib.')
   return jsonify(ok=True)
  return fail(code=403)
from v6 import install
install(app,db)
from v7 import install as install_v7
install_v7(app,db)
from v8 import install as install_v8
install_v8(app,db)
from v9 import install as install_v9
install_v9(app,db,clean_image)
from v10 import install as install_v10
install_v10(app,db)
from v12 import install as install_v12
install_v12(app,db)
from v13 import install as install_v13
install_v13(app,db)
from v14 import install as install_v14
install_v14(app,db)
from v15 import install as install_v15
install_v15(app,db)
from v16 import install as install_v16
install_v16(app,db)
from v17 import install as install_v17
install_v17(app,db)
from v18 import install as install_v18
install_v18(app,db)
from v19 import install as install_v19
install_v19(app,db)
from v21 import install as install_v21
install_v21(app,db)
with db() as c:
 if not c.execute("SELECT 1 FROM meta13 WHERE key='event27'").fetchone():
  for n in ['Təmizlik', 'Heyvan baxımı', 'Gözəllik', 'İT xidmətləri', 'Biznes xidmətləri', 'Yükdaşıma', 'Fərdi dərslər', 'Toy və tədbirlər', 'Ev təmiri']:c.execute('UPDATE categories SET active=0 WHERE name=?',(n,))
  for x in json.load(open(os.path.join(app.root_path,'catalog21.json')))['items']:
   c.execute('INSERT OR IGNORE INTO subs13 VALUES(?,?,1,?)',(x['service'],x['name'],json.dumps(x['questions'],ensure_ascii=False)))
   c.execute('INSERT OR IGNORE INTO aliases21 VALUES(?,?,?)',(x['service'],x['name'],'[]'))
  c.execute("INSERT INTO meta13 VALUES('event27')")
from v22 import install as install_v22
install_v22(app,db)
from integrations23 import install as install_v23
install_v23(app,db)
@app.get('/health/live')
def health_live():
 return jsonify(status='ok')
@app.get('/health/ready')
def health_ready():
 try:
  with db() as c:
   c.execute('SELECT id FROM users LIMIT 1').fetchone()
  return jsonify(status='ready')
 except sqlite3.Error:
  return jsonify(status='unavailable'),503
app.config['SESSION_COOKIE_SECURE']=bool(os.getenv('VERCEL')) or os.getenv('BIRI_HTTPS')=='1'
if __name__=='__main__':app.run(port=8000)
