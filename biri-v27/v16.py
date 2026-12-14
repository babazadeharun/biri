import os, json, base64, re, ipaddress
from urllib.parse import urlsplit
from flask import request, session, jsonify
from werkzeug.security import check_password_hash
import hashlib, secrets, time

def install(app, db):
 with db() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS push16(endpoint TEXT PRIMARY KEY,user INTEGER NOT NULL,subscription TEXT NOT NULL,last_notice INTEGER NOT NULL DEFAULT 0); CREATE TABLE IF NOT EXISTS tokens16(digest TEXT PRIMARY KEY,user INTEGER NOT NULL,expires INTEGER NOT NULL);''')
 def user(c):
  uid=session.get('uid'); auth=request.headers.get('Authorization','')
  if auth.startswith('Bearer '):
   row=c.execute('SELECT user FROM tokens16 WHERE digest=? AND expires>?',(hashlib.sha256(auth[7:].encode()).hexdigest(),int(time.time()))).fetchone();uid=row[0] if row else None
  return c.execute('SELECT id,name,role,service,credits,verified FROM users WHERE id=? AND blocked=0',(uid,)).fetchone()
 @app.route('/api/v1/<action>',methods=['GET','POST'])
 def mobile(action):
  d=request.get_json(silent=True) or {}; fail=lambda msg,code=400:(jsonify(error=msg),code)
  with db() as c:
   if action=='config' and request.method=='GET':return jsonify(version='1',push_public_key=os.getenv('BIRI_VAPID_PUBLIC',''),features=['catalog','profile','notices','push'])
   if action=='catalog' and request.method=='GET':return jsonify(categories=[dict(r) for r in c.execute('SELECT name,image FROM categories WHERE active=1')],pros=[dict(r) for r in c.execute("SELECT id,name,service,verified FROM users WHERE role='pro' AND blocked=0")])
   if action=='token' and request.method=='POST':
    r=c.execute('SELECT * FROM users WHERE email=? AND blocked=0',(str(d.get('email','')).strip().lower(),)).fetchone()
    if not r or not check_password_hash(r['password'],str(d.get('password',''))):return fail('Giriş məlumatları yanlışdır',401)
    token=secrets.token_urlsafe(32);c.execute('DELETE FROM tokens16 WHERE expires<=?',(int(time.time()),));c.execute('INSERT INTO tokens16 VALUES(?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),r['id'],int(time.time())+86400));return jsonify(access_token=token,token_type='Bearer',expires_in=86400)
   u=user(c)
   if not u:return fail('Daxil olun',401)
   if action=='me' and request.method=='GET':return jsonify(dict(u))
   if action=='notices' and request.method=='GET':return jsonify(items=[dict(r) for r in c.execute('SELECT id,body,seen FROM notices WHERE user=? ORDER BY id DESC LIMIT 100',(u['id'],))])
   if request.method!='POST':return fail('Method not allowed',405)
   if action=='revoke':
    auth=request.headers.get('Authorization','');c.execute('DELETE FROM tokens16 WHERE digest=? AND user=?',(hashlib.sha256(auth[7:].encode()).hexdigest(),u['id']));return jsonify(ok=True)
   if action=='notices-read':c.execute('UPDATE notices SET seen=1 WHERE user=?',(u['id'],));return jsonify(ok=True)
   if action in ('push-subscribe','push-unsubscribe'):
    endpoint=str(d.get('endpoint',''));p=urlsplit(endpoint);host=p.hostname or ''
    allowed=host in ('fcm.googleapis.com','updates.push.services.mozilla.com','web.push.apple.com') or host.endswith('.push.apple.com') or host.endswith('.notify.windows.com')
    if p.scheme!='https' or not allowed or p.username or p.password or p.port not in (None,443) or len(endpoint)>2048:return fail('Push endpoint invalid')
    if action=='push-unsubscribe':c.execute('DELETE FROM push16 WHERE endpoint=? AND user=?',(endpoint,u['id']));return jsonify(ok=True)
    keys=d.get('keys',{}); valid=lambda k,n: isinstance(k,str) and bool(re.fullmatch(r'[A-Za-z0-9_-]+',k)) and len(base64.urlsafe_b64decode(k+'='*(-len(k)%4)))==n
    try:
     if not valid(keys.get('p256dh'),65) or not valid(keys.get('auth'),16):return fail('Push keys invalid')
    except Exception:return fail('Push keys invalid')
    last=c.execute('SELECT COALESCE(MAX(id),0) FROM notices WHERE user=?',(u['id'],)).fetchone()[0]
    c.execute('INSERT INTO push16 VALUES(?,?,?,?) ON CONFLICT(endpoint) DO UPDATE SET user=excluded.user,subscription=excluded.subscription,last_notice=excluded.last_notice',(endpoint,u['id'],json.dumps({'endpoint':endpoint,'keys':keys}),last));return jsonify(ok=True)
   return fail('Not found',404)
 @app.cli.command('push-dispatch')
 def dispatch():
  from pywebpush import webpush, WebPushException
  private=os.environ['BIRI_VAPID_PRIVATE'];subject=os.environ['BIRI_VAPID_SUBJECT']
  with db() as c:
   for s in c.execute('SELECT p.* FROM push16 p JOIN users u ON u.id=p.user WHERE u.blocked=0').fetchall():
    last=c.execute('SELECT MAX(id) FROM notices WHERE user=? AND id>?',(s['user'],s['last_notice'])).fetchone()[0]
    if last is None:continue
    try:
     webpush(subscription_info=json.loads(s['subscription']),data=json.dumps({'title':'BIRI','body':'Yeni bildirişiniz var.','url':'/'}),vapid_private_key=private,vapid_claims={'sub':subject},timeout=10,ttl=300)
     c.execute('UPDATE push16 SET last_notice=? WHERE endpoint=?',(last,s['endpoint']))
    except WebPushException as e:
     if e.response is not None and e.response.status_code in (404,410):c.execute('DELETE FROM push16 WHERE endpoint=?',(s['endpoint'],))
     else:app.logger.warning('Push delivery failed')
