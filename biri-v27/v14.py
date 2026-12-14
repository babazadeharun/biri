import os, time, secrets, hmac, hashlib, json, urllib.request, urllib.parse
from flask import request, session, jsonify

def install(app,db):
 with db() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS payments14(id TEXT PRIMARY KEY,user INTEGER,kind TEXT,cents INTEGER,credits INTEGER,days INTEGER,status TEXT DEFAULT 'pending',created TEXT DEFAULT CURRENT_TIMESTAMP,paid TEXT); CREATE TABLE IF NOT EXISTS campaigns14(package INTEGER PRIMARY KEY,bonus INTEGER NOT NULL DEFAULT 0,until INTEGER NOT NULL DEFAULT 0); INSERT OR IGNORE INTO settings VALUES('welcome14',5),('premium14',1500),('sponsor14',500);''')
  for col in ('premium_until','sponsor_until'):
   if col not in [r[1] for r in c.execute('PRAGMA table_info(users)')]:c.execute('ALTER TABLE users ADD COLUMN '+col+' INTEGER NOT NULL DEFAULT 0')
  c.executescript('''CREATE TRIGGER IF NOT EXISTS welcome14 AFTER INSERT ON users WHEN NEW.role='pro' BEGIN UPDATE users SET credits=credits+(SELECT value FROM settings WHERE key='welcome14') WHERE id=NEW.id; INSERT INTO ledger(user,amount,reason) SELECT NEW.id,value,'Welcome bonus' FROM settings WHERE key='welcome14' AND value>0; END;''')
 def config():return all(os.getenv(k) for k in ('BIRI_PAYMENT_URL','BIRI_PAYMENT_SECRET','PUBLIC_BASE_URL')) and os.getenv('BIRI_PAYMENT_URL','').startswith('https://') and os.getenv('PUBLIC_BASE_URL','').startswith('https://')
 def sign(raw):return hmac.new(os.environ['BIRI_PAYMENT_SECRET'].encode(),raw,hashlib.sha256).hexdigest()
 @app.post('/api/v14/<action>')
 def finance14(action):
  d=request.get_json(silent=True) or {}; now=int(time.time()); uid=session.get('uid')
  def fail(msg='Əməliyyat mümkün deyil',code=400):return jsonify(error=msg),code
  with db() as c:
   def rows(sql,args=()):return [dict(r) for r in c.execute(sql,args)]
   def setting(k):return c.execute('SELECT value FROM settings WHERE key=?',(k,)).fetchone()[0]
   if action=='callback':
    if not config() or not hmac.compare_digest(sign(request.get_data()),request.headers.get('X-Biri-Signature','')):return fail(code=403)
    c.execute('BEGIN IMMEDIATE');p=c.execute('SELECT * FROM payments14 WHERE id=?',(d.get('id'),)).fetchone()
    if not p or type(d.get('cents')) is not int or d['cents']!=p['cents'] or d.get('currency')!='AZN' or d.get('status')!='paid':return fail()
    if p['status']=='paid':return jsonify(ok=True)
    c.execute("UPDATE payments14 SET status='paid',paid=CURRENT_TIMESTAMP WHERE id=?",(p['id'],))
    if p['kind']=='credits':
     c.execute('UPDATE users SET credits=credits+? WHERE id=?',(p['credits'],p['user']));c.execute('INSERT INTO ledger(user,amount,reason) VALUES(?,?,?)',(p['user'],p['credits'],'Kart ödənişi '+p['id']))
    else:
     col={'premium':'premium_until','sponsor':'sponsor_until'}[p['kind']];c.execute(f'UPDATE users SET {col}=MAX({col},?)+? WHERE id=?',(now,p['days']*86400,p['user']))
    return jsonify(ok=True)
   u=c.execute('SELECT * FROM users WHERE id=? AND blocked=0',(uid,)).fetchone()
   if not u:return fail(code=401)
   if action.startswith('admin'):
    if u['role']!='admin':return fail(code=403)
    if action=='admin_save':
     for k in ('welcome14','premium14','sponsor14'):
      v=d.get(k)
      if type(v) is not int or not (0 if k=='welcome14' else 1)<=v<=1000000:return fail()
     for k in ('welcome14','premium14','sponsor14'):c.execute('UPDATE settings SET value=? WHERE key=?',(d[k],k))
    elif action=='admin_campaign':
     p,b,t=(d.get(k) for k in ('package','bonus','until'))
     if any(type(x) is not int for x in (p,b,t)) or not 0<=b<=100000 or not c.execute('SELECT 1 FROM packages WHERE id=?',(p,)).fetchone():return fail()
     c.execute('INSERT OR REPLACE INTO campaigns14 VALUES(?,?,?)',(p,b,t))
    elif action!='admin_report':return fail(code=404)
    return jsonify(settings={k:setting(k) for k in ('welcome14','premium14','sponsor14')},packages=rows('SELECT p.*,COALESCE(b.bonus,0) bonus,COALESCE(b.until,0) until FROM packages p LEFT JOIN campaigns14 b ON b.package=p.id'),report=rows('SELECT kind,status,COUNT(*) count,SUM(cents) cents FROM payments14 GROUP BY kind,status'),payments=rows('SELECT * FROM payments14 ORDER BY created DESC'),manual=rows('SELECT status,COUNT(*) count,SUM(cents) cents FROM purchases GROUP BY status'))
   if u['role']!='pro':return fail(code=403)
   if action=='wallet':return jsonify(balance=u['credits'],premium=u['premium_until'],sponsor=u['sponsor_until'],enabled=bool(config()),premium_price=setting('premium14'),sponsor_price=setting('sponsor14'),packages=rows('SELECT p.*,CASE WHEN b.until>? THEN b.bonus ELSE 0 END bonus FROM packages p LEFT JOIN campaigns14 b ON b.package=p.id WHERE p.active=1',(now,)),payments=rows('SELECT * FROM payments14 WHERE user=? ORDER BY created DESC',(uid,)),manual=rows('SELECT * FROM purchases WHERE user=? ORDER BY id DESC',(uid,)),ledger=rows('SELECT * FROM ledger WHERE user=? ORDER BY id DESC',(uid,)))
   if action!='checkout':return fail(code=404)
   if not config():return fail('Kart ödənişi provayderi qoşulmayıb.',503)
   kind=d.get('kind');credits=days=0
   if kind=='credits':
    p=c.execute('SELECT p.*,CASE WHEN b.until>? THEN b.bonus ELSE 0 END bonus FROM packages p LEFT JOIN campaigns14 b ON b.package=p.id WHERE p.id=? AND p.active=1',(now,d.get('package'))).fetchone()
    if not p:return fail()
    cents=p['cents'];credits=p['credits']+p['bonus']
   elif kind in ('premium','sponsor'):cents=setting(kind+'14');days=30 if kind=='premium' else 7
   else:return fail()
   ident=secrets.token_hex(16);c.execute('INSERT INTO payments14(id,user,kind,cents,credits,days) VALUES(?,?,?,?,?,?)',(ident,uid,kind,cents,credits,days));c.commit()
  base=os.environ['PUBLIC_BASE_URL'].rstrip('/');raw=json.dumps(dict(id=ident,cents=cents,currency='AZN',callback=base+'/api/v14/callback',return_url=base+'/?payment14=1')).encode()
  try:
   req=urllib.request.Request(os.environ['BIRI_PAYMENT_URL'],data=raw,headers={'Content-Type':'application/json','X-Biri-Signature':sign(raw)})
   with urllib.request.urlopen(req,timeout=10) as r: url=json.load(r)['checkout_url']
   if urllib.parse.urlsplit(url).scheme!='https':raise ValueError()
  except Exception:return fail('Ödəniş səhifəsi açılmadı. Tarixçəni yoxlayın.',502)
  return jsonify(url=url,id=ident)
