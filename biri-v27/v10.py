from flask import request, jsonify

def install(app, db):
 with db() as c:
  if 'city' not in [r[1] for r in c.execute('PRAGMA table_info(users)')]: c.execute("ALTER TABLE users ADD COLUMN city TEXT DEFAULT ''")
 @app.get('/api/v10/search')
 def search():
  q=request.args.get('q','').strip().casefold(); city=request.args.get('city',''); verified=request.args.get('verified')=='1'
  with db() as c:
   rows=c.execute("SELECT u.id,u.name,u.service,u.city,u.verified,u.premium_until>unixepoch() premium,u.sponsor_until>unixepoch() sponsored,AVG(r.score) rating,COUNT(r.id) reviews FROM users u LEFT JOIN reviews r ON r.pro=u.id WHERE u.role='pro' AND u.blocked=0 GROUP BY u.id ORDER BY sponsored DESC,premium DESC,u.verified DESC,rating DESC,u.id").fetchall()
  return jsonify([dict(r) for r in rows if (not q or q in (r['name']+' '+(r['service'] or '')).casefold()) and (not city or city==r['city']) and (not verified or r['verified'])][:100])
 @app.post('/api/v10/city')
 def city():
  from flask import session, abort
  value=request.json.get('city','')
  if not isinstance(value,str) or len(value)>80: abort(400)
  with db() as c:
   if not c.execute("SELECT 1 FROM users WHERE id=? AND role='pro' AND blocked=0",(session.get('uid'),)).fetchone(): abort(403)
   c.execute('UPDATE users SET city=? WHERE id=?',(value.strip(),session['uid']))
  return jsonify(ok=True)
