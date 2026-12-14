from flask import request, session, jsonify, abort

def install(app,db):
 with db() as c:
  c.execute('CREATE TABLE IF NOT EXISTS favorites(owner INTEGER, pro INTEGER, PRIMARY KEY(owner,pro))')
 @app.route('/api/v8/favorites',methods=['GET','POST'])
 def favorites():
  with db() as c:
   uid=session.get('uid')
   if not c.execute("SELECT 1 FROM users WHERE id=? AND role='customer' AND blocked=0",(uid,)).fetchone():abort(403)
   if request.method=='POST':
    d=request.get_json(silent=True) or {}; p=d.get('pro')
    if type(p) is not int or not c.execute("SELECT 1 FROM users WHERE id=? AND role='pro' AND blocked=0",(p,)).fetchone():abort(400)
    if d.get('remove') is True:c.execute('DELETE FROM favorites WHERE owner=? AND pro=?',(uid,p))
    else:c.execute('INSERT OR IGNORE INTO favorites VALUES(?,?)',(uid,p))
   return jsonify([dict(r) for r in c.execute("SELECT users.id,name,service,verified FROM favorites JOIN users ON users.id=favorites.pro WHERE owner=? AND blocked=0",(uid,))])
