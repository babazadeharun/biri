from flask import request, jsonify, session, abort, Response
from html import escape
from urllib.parse import quote, urlsplit
import os

def install(app, db):
 with db() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS packages(id INTEGER PRIMARY KEY, credits INTEGER NOT NULL, cents INTEGER NOT NULL, active INTEGER DEFAULT 1); INSERT OR IGNORE INTO packages VALUES(1,10,1000,1),(2,30,2500,1),(3,60,4500,1); CREATE TABLE IF NOT EXISTS purchases(id INTEGER PRIMARY KEY,user INTEGER NOT NULL,package INTEGER NOT NULL,credits INTEGER NOT NULL,cents INTEGER NOT NULL,status TEXT DEFAULT 'pending',created TEXT DEFAULT CURRENT_TIMESTAMP);''')
 app.config['SESSION_COOKIE_SECURE']=os.getenv('BIRI_HTTPS')=='1'
 @app.before_request
 def protect():
  if request.method=='POST':
   origin=request.headers.get('Origin')
   if origin and urlsplit(origin).netloc!=request.host:abort(403)
   if not request.is_json:abort(415)
 @app.after_request
 def headers(r):
  r.headers['X-Content-Type-Options']='nosniff';r.headers['X-Frame-Options']='DENY';r.headers['Referrer-Policy']='strict-origin-when-cross-origin'
  if request.path.startswith('/api/'):r.headers['Cache-Control']='no-store'
  return r
 @app.get('/api/v6/packages')
 def packages():
  with db() as c:return jsonify([dict(x) for x in c.execute('SELECT * FROM packages WHERE active=1')])
 @app.post('/api/v6/purchase')
 def purchase():
  with db() as c:
   uid=session.get('uid');u=c.execute("SELECT id FROM users WHERE id=? AND role='pro' AND blocked=0",(uid,)).fetchone()
   if not u:abort(403)
   p=c.execute('SELECT * FROM packages WHERE id=? AND active=1',(request.json.get('id'),)).fetchone()
   if not p:abort(404)
   i=c.execute('INSERT INTO purchases(user,package,credits,cents) VALUES(?,?,?,?)',(uid,p['id'],p['credits'],p['cents'])).lastrowid
   return jsonify(id=i,status='pending')
 @app.route('/api/v6/admin',methods=['GET','POST'])
 def admin():
  with db() as c:
   uid=session.get('uid')
   if not c.execute("SELECT 1 FROM users WHERE id=? AND role='admin' AND blocked=0",(uid,)).fetchone():abort(403)
   if request.method=='GET':return jsonify([dict(x) for x in c.execute('SELECT purchases.*,users.name FROM purchases JOIN users ON users.id=purchases.user ORDER BY purchases.id DESC')])
   c.execute('BEGIN IMMEDIATE');d=request.json;status=d.get('status')
   if status not in ('approved','rejected'):abort(400)
   p=c.execute("SELECT * FROM purchases WHERE id=? AND status='pending'",(d.get('id'),)).fetchone()
   if not p:abort(409)
   c.execute('UPDATE purchases SET status=? WHERE id=?',(status,p['id']))
   if status=='approved':
    c.execute('UPDATE users SET credits=credits+? WHERE id=?',(p['credits'],p['user']));c.execute('INSERT INTO ledger(user,amount,reason) VALUES(?,?,?)',(p['user'],p['credits'],'Manual payment #'+str(p['id'])))
   c.execute('INSERT INTO audit(actor,action,target) VALUES(?,?,?)',(uid,'purchase_'+status,str(p['id'])))
   return jsonify(ok=True)
 cities=['Bakı','Gəncə','Sumqayıt','Şəki','Lənkəran']
 def url(n,city=None):return '/xidmet/'+quote(n,safe='')+('/'+quote(city,safe='') if city else '')
 @app.route('/xidmet/<name>')
 @app.route('/xidmet/<name>/<city>')
 def service(name,city=None):
  with db() as c:
   if not c.execute('SELECT 1 FROM categories WHERE name=? AND active=1',(name,)).fetchone() or (city and city not in cities):abort(404)
  title=escape(name+(' — '+city if city else ''));links=' '.join('<a href="'+url(name,x)+'">'+escape(x)+'</a>' for x in cities)
  return '<!doctype html><html lang="az"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+' | BIRI.AZ</title><meta name="description" content="'+title+' üzrə xidmət sorğusu yaradın."><link rel="stylesheet" href="/style.css"><main class="wrap"><a href="/">BIRI.AZ</a><h1>'+title+'</h1><p>Xidmət sorğusu yaradın və mütəxəssislərdən təklif alın.</p><a href="/?service='+quote(name,safe='')+'">Pulsuz sorğu yarat</a><h2>Şəhərlər</h2>'+links+'</main></html>'
 @app.get('/sitemap.xml')
 def sitemap():
  base=os.getenv('BIRI_BASE_URL','https://biri.az').rstrip('/')
  with db() as c: paths=['/']+[url(r[0],city) for r in c.execute('SELECT name FROM categories WHERE active=1') for city in [None]+cities]
  return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+escape(base+p)+'</loc></url>' for p in paths)+'</urlset>',mimetype='application/xml')
 @app.get('/robots.txt')
 def robots():return Response('User-agent: *\nDisallow: /api/\nDisallow: /admin.html\nSitemap: '+os.getenv('BIRI_BASE_URL','https://biri.az').rstrip('/')+'/sitemap.xml\n',mimetype='text/plain')
