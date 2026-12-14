import os, re, secrets, time
from urllib.parse import quote
from xml.sax.saxutils import escape
from flask import request, session, jsonify, abort, render_template_string, Response

BASE='''<!doctype html><html lang="az"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{{title}} | BIRI</title><meta name="description" content="{{description}}"><meta property="og:title" content="{{title}} | BIRI"><meta property="og:description" content="{{description}}">{% if canonical %}<link rel="canonical" href="{{canonical}}">{% endif %}{% if noindex %}<meta name="robots" content="noindex,follow">{% endif %}<link rel="stylesheet" href="/style.css"></head><body><main class="wrap"><nav><a href="/">BIRI</a> · <a href="/xidmetler">Xidmətlər</a> · <a href="/bloq">Bloq</a></nav><h1>{{title}}</h1><p>{{description}}</p>{% for label,url in links %}<p><a href="{{url}}">{{label}}</a></p>{% endfor %}{% if body %}<article style="white-space:pre-wrap">{{body}}</article>{% endif %}<p><a href="/">Xidmət sorğusu yarat</a></p></main><script src="/v17.js" defer></script></body></html>'''
def path(*parts): return '/'+ '/'.join(quote(str(x),safe='') for x in parts)
def install(app,db):
 with db() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS blog17(slug TEXT PRIMARY KEY,title TEXT NOT NULL,description TEXT NOT NULL,body TEXT NOT NULL,published INTEGER NOT NULL DEFAULT 0); CREATE TABLE IF NOT EXISTS referral17(user INTEGER PRIMARY KEY,code TEXT UNIQUE NOT NULL); CREATE TABLE IF NOT EXISTS referral_claim17(invitee INTEGER PRIMARY KEY,inviter INTEGER NOT NULL,rewarded INTEGER DEFAULT 0); CREATE TABLE IF NOT EXISTS promo17(code TEXT PRIMARY KEY,credits INTEGER NOT NULL,expires INTEGER NOT NULL,lim INTEGER NOT NULL,active INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS promo_claim17(code TEXT,user INTEGER,PRIMARY KEY(code,user));''')
 def base(): return os.getenv('PUBLIC_BASE_URL','').rstrip('/')
 def page(title,description,links=(),body='',noindex=False): return render_template_string(BASE,title=title,description=description,links=links,body=body,noindex=noindex,canonical=base()+quote(request.path,safe='/') if base() else '')
 def catalog(c): return [(r[0],) for r in c.execute('SELECT name FROM categories WHERE active=1 ORDER BY name')]
 def areas(c): return [(r[0],r[1]) for r in c.execute("SELECT DISTINCT city,district FROM users WHERE role='pro' AND blocked=0 AND city<>'' ORDER BY city,district")]
 @app.get('/xidmetler')
 def services():
  with db() as c: return page('Xidmətlər','BIRI xidmət kataloqu və ərazi üzrə axtarış.',[(s,path('xidmet',s)) for s, in catalog(c)]+[(city,path('erazi',city)) for city in sorted({a[0] for a in areas(c)})])
 @app.get('/xidmet/<service>')
 @app.get('/erazi/<city>/<district>/xidmet/<service>')
 @app.get('/erazi/<city>/xidmet/<service>')
 def service_page(service,city='',district=''):
  with db() as c:
   if (service,) not in catalog(c): abort(404)
   if city and not any(a==city and (not district or b==district) for a,b in areas(c)): abort(404)
   pros=c.execute("SELECT id,name FROM users WHERE role='pro' AND blocked=0 AND service=? AND (?='' OR city=?) AND (?='' OR district=?) ORDER BY sponsor_until>unixepoch() DESC,premium_until>unixepoch() DESC,id",(service,city,city,district,district)).fetchall()
   links=[(r['name'],path('pro',r['id'])) for r in pros]
   if not city: links += [(a+((' / '+b) if b else ''),path('erazi',a,b,'xidmet',service) if b else path('erazi',a,'xidmet',service)) for a,b in areas(c)]
   title=' — '.join(x for x in (service,city,district) if x)
   return page(title, title+' üzrə mütəxəssisləri tapın və təklifləri müqayisə edin. '+('Mövcud mütəxəssislər:' if pros else 'Hazırda uyğun profil yoxdur.'),links,noindex=bool(city and not pros))
 @app.get('/erazi/<city>')
 @app.get('/erazi/<city>/<district>')
 def area(city,district=''):
  with db() as c:
   if not any(a==city and (not district or b==district) for a,b in areas(c)): abort(404)
   links=[(s,path('erazi',city,district,'xidmet',s) if district else path('erazi',city,'xidmet',s)) for s, in catalog(c)]
   if not district: links += [(b,path('erazi',city,b)) for a,b in areas(c) if a==city and b]
   return page(city+(' / '+district if district else ''),'Ərazi üzrə xidmət kataloqu.',links)
 @app.get('/bloq')
 def blog():
  with db() as c: return page('Bloq','Xidmətlər və platformadan istifadə haqqında məqalələr.',[(r['title'],path('bloq',r['slug'])) for r in c.execute('SELECT * FROM blog17 WHERE published=1 ORDER BY slug')])
 @app.get('/bloq/<slug>')
 def post(slug):
  with db() as c:
   r=c.execute('SELECT * FROM blog17 WHERE slug=? AND published=1',(slug,)).fetchone()
   if not r: abort(404)
   return page(r['title'],r['description'],body=r['body'])
 @app.get('/robots.txt')
 def robots(): return Response('User-agent: *\nDisallow: /api/\nDisallow: /admin.html\n'+('Sitemap: '+base()+'/sitemap.xml\n' if base() else ''),mimetype='text/plain')
 @app.get('/sitemap.xml')
 def sitemap():
  if not base(): abort(503)
  with db() as c:
   urls=['/','/xidmetler','/bloq']+[path('xidmet',s) for s, in catalog(c)]+[path('bloq',r[0]) for r in c.execute('SELECT slug FROM blog17 WHERE published=1')]
   for a,b in areas(c):
    urls.append(path('erazi',a));
    if b: urls.append(path('erazi',a,b))
   for r in c.execute("SELECT DISTINCT service,city,district FROM users WHERE role='pro' AND blocked=0 AND city<>'' AND service IN (SELECT name FROM categories WHERE active=1)"):
    urls.append(path('erazi',r['city'],'xidmet',r['service']))
    if r['district']: urls.append(path('erazi',r['city'],r['district'],'xidmet',r['service']))
  return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+escape(base()+u)+'</loc></url>' for u in sorted(set(urls)))+'</urlset>',mimetype='application/xml')
 @app.get('/api/v17/tracking')
 def tracking():
  ga=os.getenv('BIRI_GA_ID',''); meta=os.getenv('BIRI_META_PIXEL_ID',''); return jsonify(ga=ga if re.fullmatch(r'G-[A-Z0-9]+',ga) else '',meta=meta if re.fullmatch(r'[0-9]{5,25}',meta) else '')
 @app.route('/api/v17/<action>',methods=['GET','POST'])
 def marketing(action):
  d=request.get_json(silent=True) or {}; uid=session.get('uid')
  with db() as c:
   u=c.execute('SELECT * FROM users WHERE id=? AND blocked=0',(uid,)).fetchone()
   if not u: abort(401)
   if action.startswith('admin'):
    if u['role']!='admin': abort(403)
    if request.method=='POST':
     if action=='admin_blog':
      vals=[d.get(k) for k in ('slug','title','description','body')]; pub=d.get('published')
      if any(not isinstance(v,str) or not v.strip() or len(v)>m for v,m in zip(vals,(100,180,300,30000))) or not re.fullmatch(r'[a-z0-9-]+',vals[0]) or type(pub)!=int or pub not in (0,1): abort(400)
      c.execute('INSERT OR REPLACE INTO blog17 VALUES(?,?,?,?,?)',(*vals,pub))
     elif action=='admin_promo':
      code=str(d.get('code','')).upper(); vals=[d.get(k) for k in ('credits','expires','lim','active')]
      if not re.fullmatch(r'[A-Z0-9-]{3,32}',code) or any(type(v)!=int for v in vals) or not 1<=vals[0]<=1000 or not 1<=vals[2]<=100000 or vals[3] not in (0,1): abort(400)
      c.execute('INSERT OR REPLACE INTO promo17 VALUES(?,?,?,?,?)',(code,*vals))
     else: abort(404)
     c.execute('INSERT INTO audit(actor,action,target) VALUES(?,?,?)',(uid,action,str(d.get('slug',d.get('code','')))))
    return jsonify(blog=[dict(r) for r in c.execute('SELECT * FROM blog17')],promos=[dict(r) for r in c.execute('SELECT * FROM promo17')])
   if action=='referral':
    c.execute('INSERT OR IGNORE INTO referral17 VALUES(?,?)',(uid,secrets.token_hex(8)))
    return jsonify(code=c.execute('SELECT code FROM referral17 WHERE user=?',(uid,)).fetchone()[0],invites=c.execute('SELECT count(*) FROM referral_claim17 WHERE inviter=?',(uid,)).fetchone()[0])
   if action=='redeem' and request.method=='POST' and u['role']=='pro':
    code=str(d.get('code','')).strip().upper(); c.execute('BEGIN IMMEDIATE'); p=c.execute('SELECT * FROM promo17 WHERE code=? AND active=1 AND expires>?',(code,int(time.time()))).fetchone()
    if not p or c.execute('SELECT count(*) FROM promo_claim17 WHERE code=?',(code,)).fetchone()[0]>=p['lim'] or c.execute('SELECT 1 FROM promo_claim17 WHERE code=? AND user=?',(code,uid)).fetchone(): return jsonify(error='Promokod etibarlı deyil və ya istifadə olunub.'),400
    c.execute('INSERT INTO promo_claim17 VALUES(?,?)',(code,uid)); c.execute('UPDATE users SET credits=credits+? WHERE id=?',(p['credits'],uid)); c.execute('INSERT INTO ledger(user,amount,reason) VALUES(?,?,?)',(uid,p['credits'],'Promokod '+code)); return jsonify(ok=True,credits=p['credits'])
   abort(404)

def register_referral(c,uid,code):
 if not isinstance(code,str) or not re.fullmatch(r'[a-f0-9]{16}',code): return
 r=c.execute('SELECT user FROM referral17 JOIN users ON users.id=referral17.user WHERE code=? AND blocked=0',(code,)).fetchone()
 if r and r[0]!=uid: c.execute('INSERT OR IGNORE INTO referral_claim17(invitee,inviter) VALUES(?,?)',(uid,r[0]))
