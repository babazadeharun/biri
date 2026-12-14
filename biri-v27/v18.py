from flask import request, session, jsonify
from datetime import date
from werkzeug.security import generate_password_hash
import sqlite3

ROLES={'super':{'finance','analytics','marketing','roles'},'finance':{'finance'},'marketing':{'marketing','analytics'},'analyst':{'analytics'}}

def install(app,db):
 with db() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS admins18(user INTEGER PRIMARY KEY, role TEXT NOT NULL); CREATE TABLE IF NOT EXISTS expenses18(id INTEGER PRIMARY KEY, cents INTEGER NOT NULL CHECK(cents>0), day TEXT NOT NULL, note TEXT NOT NULL); CREATE TABLE IF NOT EXISTS campaigns18(id INTEGER PRIMARY KEY, name TEXT NOT NULL, channel TEXT NOT NULL, start TEXT NOT NULL, end TEXT NOT NULL, budget INTEGER NOT NULL, status TEXT NOT NULL); CREATE TABLE IF NOT EXISTS activity18(user INTEGER PRIMARY KEY, last_seen TEXT NOT NULL);''')
  for t in ('users','jobs','offers'):
   if 'created18' not in [r[1] for r in c.execute('PRAGMA table_info('+t+')')]:
    c.execute('ALTER TABLE '+t+' ADD COLUMN created18 TEXT')
   c.execute('CREATE TRIGGER IF NOT EXISTS stamp18_'+t+' AFTER INSERT ON '+t+' BEGIN UPDATE '+t+' SET created18=CURRENT_TIMESTAMP WHERE id=NEW.id; END')
 @app.before_request
 def guard18():
  uid=session.get('uid')
  if not uid or not request.path.startswith('/api/'):return
  with db() as c:
   u=c.execute('SELECT role,blocked FROM users WHERE id=?',(uid,)).fetchone()
   if not u or u['blocked']:return
   if u['role']=='admin':
    r=c.execute('SELECT role FROM admins18 WHERE user=?',(uid,)).fetchone()
    if r and r[0]!='super' and not (request.path.startswith('/api/v18/') or request.path in ('/api/me','/api/logout','/api/login')):return jsonify(error='Bu bölməyə icazə yoxdur'),403
   else:c.execute('INSERT INTO activity18 VALUES(?,CURRENT_TIMESTAMP) ON CONFLICT(user) DO UPDATE SET last_seen=CURRENT_TIMESTAMP',(uid,))
 @app.route('/api/v18/<action>',methods=['POST'])
 def admin18(action):
  d=request.get_json(silent=True) or {}; uid=session.get('uid')
  def fail(msg='Məlumat düzgün deyil',code=400):return jsonify(error=msg),code
  with db() as c:
   u=c.execute("SELECT id FROM users WHERE id=? AND role='admin' AND blocked=0",(uid,)).fetchone()
   if not u:return fail('Admin girişi tələb olunur',403)
   r=c.execute('SELECT role FROM admins18 WHERE user=?',(uid,)).fetchone(); role=r[0] if r else 'super'; perms=ROLES.get(role,set())
   def rows(q,p=()):return [dict(x) for x in c.execute(q,p)]
   def audit(target):c.execute('INSERT INTO audit(actor,action,target) VALUES(?,?,?)',(uid,'v18_'+action,str(target)))
   if action=='me':return jsonify(role=role,permissions=sorted(perms))
   need={'stats':'analytics','finance':'finance','expense':'finance','campaigns':'marketing','campaign':'marketing','admins':'roles','admin_create':'roles','admin_role':'roles'}.get(action)
   if need not in perms:return fail('İcazə yoxdur',403)
   try:
    if action in ('stats','finance'):
     start=date.fromisoformat(d.get('start','2000-01-01')).isoformat(); end=date.fromisoformat(d.get('end',date.today().isoformat())).isoformat()
     if start>end:return fail()
     p=(start,end)
     if action=='stats':return jsonify(users=rows("SELECT role,count(*) total,sum(CASE WHEN date(last_seen) BETWEEN ? AND ? THEN 1 ELSE 0 END) active FROM users LEFT JOIN activity18 ON users.id=activity18.user WHERE role IN ('customer','pro') GROUP BY role",p),services=rows('SELECT service,count(*) total FROM jobs WHERE date(created18) BETWEEN ? AND ? GROUP BY service ORDER BY total DESC',p),regions=rows('SELECT city,district,count(*) total FROM jobs WHERE date(created18) BETWEEN ? AND ? GROUP BY city,district ORDER BY total DESC',p),unknown_jobs=c.execute('SELECT count(*) FROM jobs WHERE created18 IS NULL').fetchone()[0])
     income=c.execute("SELECT COALESCE(sum(cents),0) FROM payments14 WHERE status='paid' AND date(paid) BETWEEN ? AND ?",p).fetchone()[0]
     legacy=c.execute("SELECT COALESCE(sum(cents),0) FROM purchases WHERE status='approved' AND date(created) BETWEEN ? AND ?",p).fetchone()[0]
     expenses=rows('SELECT * FROM expenses18 WHERE day BETWEEN ? AND ? ORDER BY day DESC,id DESC',p); total=sum(x['cents'] for x in expenses)
     return jsonify(income=income,legacy=legacy,expense=total,net=income+legacy-total,expenses=expenses)
    if action=='expense':
     cents=d['cents']; day=date.fromisoformat(d['day']).isoformat(); note=str(d['note']).strip()
     if type(cents)!=int or not 0<cents<=1000000000 or not 0<len(note)<=500:return fail()
     audit(c.execute('INSERT INTO expenses18(cents,day,note) VALUES(?,?,?)',(cents,day,note)).lastrowid)
    if action=='campaigns':return jsonify(items=rows('SELECT * FROM campaigns18 ORDER BY id DESC'))
    if action=='campaign':
     name=str(d['name']).strip(); channel=str(d['channel']).strip(); start=date.fromisoformat(d['start']).isoformat(); end=date.fromisoformat(d['end']).isoformat(); budget=d['budget']; status=d['status']; ident=d.get('id')
     if not 0<len(name)<=150 or not 0<len(channel)<=80 or start>end or type(budget)!=int or not 0<=budget<=1000000000 or status not in ('draft','active','paused','completed'):return fail()
     if ident:
      if not c.execute('UPDATE campaigns18 SET name=?,channel=?,start=?,end=?,budget=?,status=? WHERE id=?',(name,channel,start,end,budget,status,ident)).rowcount:return fail()
     else:ident=c.execute('INSERT INTO campaigns18(name,channel,start,end,budget,status) VALUES(?,?,?,?,?,?)',(name,channel,start,end,budget,status)).lastrowid
     audit(ident)
    if action=='admins':return jsonify(items=rows("SELECT users.id,name,email,COALESCE(admins18.role,'super') role FROM users LEFT JOIN admins18 ON users.id=admins18.user WHERE users.role='admin'"))
    if action in ('admin_create','admin_role'):
     newrole=d['role'];
     if newrole not in ROLES:return fail()
     if action=='admin_create':
      email=str(d['email']).strip().lower(); name=str(d['name']).strip(); pw=d['password']
      if '@' not in email or not name or not isinstance(pw,str) or not 12<=len(pw)<=256:return fail()
      ident=c.execute("INSERT INTO users(name,email,password,role,service) VALUES(?,?,?,'admin','')",(name,email,generate_password_hash(pw))).lastrowid
     else:
      ident=d['id']
      if ident==uid or not c.execute("SELECT 1 FROM users WHERE id=? AND role='admin'",(ident,)).fetchone():return fail()
     c.execute('INSERT INTO admins18 VALUES(?,?) ON CONFLICT(user) DO UPDATE SET role=excluded.role',(ident,newrole));audit(ident)
    return jsonify(ok=True)
   except (ValueError,TypeError,KeyError,sqlite3.IntegrityError):return fail()
