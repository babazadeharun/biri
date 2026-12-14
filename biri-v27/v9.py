import os, secrets, hashlib, time, smtplib
from email.message import EmailMessage
from flask import request, session, jsonify
from werkzeug.security import generate_password_hash

def install(app, db, clean_image):
 with db() as c:
  for name in ('email_verified','avatar'):
   if name not in [r[1] for r in c.execute('PRAGMA table_info(users)')]: c.execute('ALTER TABLE users ADD COLUMN '+name+(' INTEGER DEFAULT 0' if name=='email_verified' else ' TEXT'))
  c.executescript('CREATE TABLE IF NOT EXISTS account_tokens(user INTEGER, purpose TEXT, digest TEXT PRIMARY KEY, expires INTEGER); CREATE TABLE IF NOT EXISTS mail_limits(email TEXT,purpose TEXT,created INTEGER); CREATE TABLE IF NOT EXISTS message_reads(user INTEGER,offer INTEGER,last_id INTEGER,PRIMARY KEY(user,offer));')
 def digest(t): return hashlib.sha256(t.encode()).hexdigest()
 @app.post('/api/v9/<action>')
 def account(action):
  d=request.get_json(silent=True) or {}; uid=session.get('uid'); now=int(time.time())
  def fail(msg='Əməliyyat mümkün deyil',code=400): return jsonify(error=msg),code
  with db() as c:
   u=c.execute('SELECT * FROM users WHERE id=? AND blocked=0',(uid,)).fetchone()
   if action in ('reset_request','verify_request'):
    purpose='reset' if action=='reset_request' else 'verify'
    if purpose=='verify' and not u:return fail(code=401)
    email=str(d.get('email','')).strip().lower() if purpose=='reset' else u['email']
    if not os.getenv('SMTP_HOST') or not os.getenv('SMTP_FROM') or not os.getenv('PUBLIC_BASE_URL'):return fail('E-poçt xidməti konfiqurasiya edilməyib.',503)
    target=c.execute('SELECT id,email FROM users WHERE email=? AND blocked=0',(email,)).fetchone()
    c.execute('DELETE FROM mail_limits WHERE created<?',(now-3600,))
    if c.execute('SELECT count(*) FROM mail_limits WHERE email=? AND purpose=?',(email,purpose)).fetchone()[0]>=3:return jsonify(ok=True)
    c.execute('INSERT INTO mail_limits VALUES(?,?,?)',(email,purpose))
    if target:
     token=secrets.token_urlsafe(32);c.execute('DELETE FROM account_tokens WHERE user=? AND purpose=?',(target['id'],purpose));c.execute('INSERT INTO account_tokens VALUES(?,?,?,?)',(target['id'],purpose,digest(token),now+1800))
     msg=EmailMessage();msg['From']=os.environ['SMTP_FROM'];msg['To']=target['email'];msg['Subject']='BIRI.AZ hesab əməliyyatı';msg.set_content(os.environ['PUBLIC_BASE_URL'].rstrip('/')+'/?'+purpose+'='+token)
     try:
      with smtplib.SMTP(os.environ['SMTP_HOST'],int(os.getenv('SMTP_PORT','587')),timeout=10) as smtp:
       smtp.starttls()
       if os.getenv('SMTP_USER'):smtp.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD'])
       smtp.send_message(msg)
     except Exception: c.execute('DELETE FROM account_tokens WHERE digest=?',(digest(token),));return fail('E-poçt göndərişi alınmadı.',503)
    return jsonify(ok=True)
   if action in ('reset','verify'):
    token=str(d.get('token',''));r=c.execute('SELECT * FROM account_tokens WHERE digest=? AND purpose=? AND expires>?',(digest(token),action,now)).fetchone()
    if not r:return fail('Keçid etibarsızdır və ya müddəti bitib.')
    if action=='reset':
     pw=str(d.get('password',''))
     if not 12<=len(pw)<=128:return fail('Şifrə 12–128 simvol olmalıdır.')
     c.execute('UPDATE users SET password=? WHERE id=?',(generate_password_hash(pw),r['user']));session.clear()
    else:c.execute('UPDATE users SET email_verified=1 WHERE id=?',(r['user'],))
    c.execute('DELETE FROM account_tokens WHERE user=? AND purpose=?',(r['user'],action));return jsonify(ok=True)
   if not u:return fail(code=401)
   if action=='avatar':
    try: im=clean_image(d.get('image',''))
    except Exception:return fail('Şəkil düzgün deyil.')
    c.execute('UPDATE users SET avatar=? WHERE id=?',(im,uid));return jsonify(ok=True)
   if action=='read':
    offer=d.get('offer');r=c.execute('SELECT offers.id FROM offers JOIN jobs ON jobs.id=offers.job WHERE offers.id=? AND (jobs.owner=? OR offers.pro=?)',(offer,uid,uid)).fetchone()
    if not r:return fail(code=403)
    c.execute('INSERT OR REPLACE INTO message_reads VALUES(?,?,(SELECT COALESCE(MAX(id),0) FROM messages WHERE offer=?))',(uid,offer,offer));return jsonify(ok=True)
   if action=='status':
    unread=c.execute('SELECT count(*) FROM messages m JOIN offers o ON o.id=m.offer JOIN jobs j ON j.id=o.job LEFT JOIN message_reads r ON r.user=? AND r.offer=o.id WHERE (j.owner=? OR o.pro=?) AND m.sender!=? AND m.id>COALESCE(r.last_id,0)',(uid,uid,uid,uid)).fetchone()[0]
    return jsonify(unread=unread,notices=c.execute('SELECT count(*) FROM notices WHERE user=? AND seen=0',(uid,)).fetchone()[0],verified=bool(u['email_verified']),avatar=u['avatar'])
   return fail(code=404)
