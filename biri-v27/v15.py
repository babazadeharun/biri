from integrations23 import send_sms, twilio_ready
import os, re, time, secrets, hashlib, hmac, json, urllib.request
from flask import request, session, jsonify

def install(app,db):
 with db() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS trust15(user INTEGER PRIMARY KEY, phone TEXT UNIQUE, phone_ok INTEGER DEFAULT 0, identity TEXT DEFAULT 'none', reference TEXT UNIQUE, otp TEXT, expires INTEGER DEFAULT 0, attempts INTEGER DEFAULT 0, sent INTEGER DEFAULT 0); CREATE TABLE IF NOT EXISTS cases15(id INTEGER PRIMARY KEY,user INTEGER,target INTEGER,body TEXT,status TEXT DEFAULT 'open',resolution TEXT DEFAULT '',created TEXT DEFAULT CURRENT_TIMESTAMP); CREATE TABLE IF NOT EXISTS flags15(id INTEGER PRIMARY KEY,user INTEGER,reason TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,closed INTEGER DEFAULT 0);''')
  c.execute('UPDATE users SET verified=0 WHERE verified=1 AND id NOT IN (SELECT user FROM trust15 WHERE phone_ok=1 AND identity=\'approved\')')
 def digest(uid,code):return hmac.new(app.secret_key.encode() if isinstance(app.secret_key,str) else app.secret_key,f'{uid}:{code}'.encode(),hashlib.sha256).hexdigest()
 @app.after_request
 def privacy(r):
  r.headers['X-Content-Type-Options']='nosniff';r.headers['Referrer-Policy']='no-referrer';r.headers['X-Frame-Options']='DENY'
  if request.path.startswith('/api/'):r.headers['Cache-Control']='no-store'
  return r
 @app.before_request
 def protect():
  if request.path.startswith('/api/') and request.method=='POST' and request.path!='/api/v14/callback':
   origin=request.headers.get('Origin')
   if origin and origin.rstrip('/')!=request.host_url.rstrip('/'):return jsonify(error='Origin rejected'),403
 @app.post('/api/v15/<action>')
 def trust(action):
  d=request.get_json(silent=True) or {};uid=session.get('uid');now=int(time.time())
  def fail(msg='Əməliyyat mümkün deyil',status=400):return jsonify(error=msg),status
  with db() as c:
   u=c.execute('SELECT id,role FROM users WHERE id=? AND blocked=0',(uid,)).fetchone()
   if not u:return fail('Daxil olun',401)
   c.execute('INSERT OR IGNORE INTO trust15(user) VALUES(?)',(uid,));t=c.execute('SELECT * FROM trust15 WHERE user=?',(uid,)).fetchone()
   def rows(q,a=()):return [dict(r) for r in c.execute(q,a)]
   if action=='status':return jsonify(phone=bool(t['phone_ok']),identity=t['identity'],cases=rows('SELECT id,status,resolution,body FROM cases15 WHERE user=?',(uid,)))
   if action=='send':
    phone=str(d.get('phone','')).strip();url=os.getenv('BIRI_SMS_URL');token=os.getenv('BIRI_SMS_TOKEN')
    if not re.fullmatch(r'\+994[0-9]{9}',phone):return fail('Telefon formatı: +994XXXXXXXXX')
    if not twilio_ready() and (not url or not url.startswith('https://') or not token):return fail('SMS provayderi qoşulmayıb',503)
    if now-t['sent']<60:return fail('60 saniyə gözləyin',429)
    if c.execute('SELECT 1 FROM trust15 WHERE phone=? AND user!=? AND phone_ok=1',(phone,uid)).fetchone():
     c.execute('INSERT INTO flags15(user,reason) VALUES(?,?)',(uid,'Təkrar təsdiqlənmiş telefon cəhdi'));return fail('Telefon istifadə edilə bilməz')
    code=f'{secrets.randbelow(1000000):06d}'
    try:
     c.execute('UPDATE trust15 SET phone=?,phone_ok=0,otp=?,expires=?,attempts=0,sent=? WHERE user=?',(phone,digest(uid,code),now+300,now,uid))
    except Exception:return fail('Telefon istifadə edilə bilməz')
    c.execute('UPDATE users SET verified=0 WHERE id=?',(uid,))
    try:
     send_sms(phone,f'BIRI kod: {code}')
    except Exception:c.rollback();return fail('SMS göndərilmədi',503)
    return jsonify(ok=True)
   if action=='confirm':
    if not t['otp'] or t['expires']<now or t['attempts']>=5:return fail('Yeni kod tələb olunur')
    c.execute('UPDATE trust15 SET attempts=attempts+1 WHERE user=?',(uid,))
    if not hmac.compare_digest(t['otp'],digest(uid,str(d.get('code','')))):return fail('Kod yanlışdır')
    c.execute('UPDATE trust15 SET phone_ok=1,otp=NULL WHERE user=?',(uid,));c.execute("UPDATE users SET verified=1 WHERE id=? AND role='pro' AND EXISTS(SELECT 1 FROM trust15 WHERE user=? AND identity='approved')",(uid,uid));return jsonify(ok=True)
   if action=='identity':
    if not t['phone_ok']:return fail('Əvvəl telefonu təsdiqləyin')
    if t['identity']=='approved':return fail('Artıq təsdiqlənib')
    c.execute("UPDATE trust15 SET identity='pending' WHERE user=?",(uid,));return jsonify(ok=True)
   if action=='case':
    body=str(d.get('body','')).strip();target=d.get('target') or None
    if not body or len(body)>2000 or (target is not None and not c.execute('SELECT 1 FROM users WHERE id=?',(target,)).fetchone()):return fail()
    c.execute('INSERT INTO cases15(user,target,body) VALUES(?,?,?)',(uid,target,body));return jsonify(ok=True)
   if u['role']!='admin':return fail('İcazə yoxdur',403)
   if action=='admin':return jsonify(identities=rows('SELECT t.user,u.name,t.identity,t.phone_ok FROM trust15 t JOIN users u ON u.id=t.user WHERE t.identity!=\'none\''),cases=rows('SELECT * FROM cases15 ORDER BY id DESC'),flags=rows('SELECT * FROM flags15 ORDER BY id DESC'))
   if action=='decision':
    target=d.get('user');status=d.get('status');ref=str(d.get('reference','')).strip()
    if status not in ('approved','rejected') or (status=='approved' and not 8<=len(ref)<=128):return fail('Xarici yoxlama istinadı tələb olunur')
    hashed=hashlib.sha256(ref.encode()).hexdigest() if status=='approved' else None
    if hashed and c.execute('SELECT 1 FROM trust15 WHERE reference=? AND user!=?',(hashed,target)).fetchone():
     c.execute('INSERT INTO flags15(user,reason) VALUES(?,?)',(target,'Təkrar şəxsiyyət yoxlama istinadı'));return fail('Təkrar istinad')
    if not c.execute("UPDATE trust15 SET identity=?,reference=? WHERE user=? AND identity='pending' AND phone_ok=1",(status,hashed,target)).rowcount:return fail()
    c.execute("UPDATE users SET verified=? WHERE id=? AND role='pro'",(int(status=='approved'),target))
   elif action=='resolve':
    target=d.get('id');status=d.get('status');note=str(d.get('resolution','')).strip()
    if status not in ('investigating','resolved','dismissed') or not note or len(note)>2000:return fail()
    if not c.execute('UPDATE cases15 SET status=?,resolution=? WHERE id=?',(status,note,target)).rowcount:return fail()
   elif action=='flag_close':
    target=d.get('id');c.execute('UPDATE flags15 SET closed=1 WHERE id=?',(target,))
   else:return fail()
   c.execute('INSERT INTO audit(actor,action,target) VALUES(?,?,?)',(uid,'v15_'+action,str(target)));return jsonify(ok=True)
