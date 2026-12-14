from flask import request,session,jsonify,abort
from werkzeug.security import check_password_hash,generate_password_hash

def install(app,db):
 @app.route('/api/v7/packages',methods=['GET','POST'])
 def packages():
  with db() as c:
   uid=session.get('uid')
   if not c.execute("SELECT 1 FROM users WHERE id=? AND role='admin' AND blocked=0",(uid,)).fetchone():abort(403)
   if request.method=='POST':
    d=request.json; credits=d.get('credits'); cents=d.get('cents'); active=d.get('active'); i=d.get('id')
    if any(type(x) is not int for x in (credits,cents,active)) or not 1<=credits<=100000 or not 1<=cents<=10000000 or active not in (0,1):abort(400)
    if i is None:c.execute('INSERT INTO packages(credits,cents,active) VALUES(?,?,?)',(credits,cents,active))
    elif not c.execute('UPDATE packages SET credits=?,cents=?,active=? WHERE id=?',(credits,cents,active,i)).rowcount:abort(404)
    c.execute('INSERT INTO audit(actor,action,target) VALUES(?,?,?)',(uid,'package_save',str(i or 'new')))
   return jsonify([dict(r) for r in c.execute('SELECT * FROM packages ORDER BY id')])
 @app.get('/api/v7/finance')
 def finance():
  with db() as c:
   if not c.execute("SELECT 1 FROM users WHERE id=? AND role='admin' AND blocked=0",(session.get('uid'),)).fetchone():abort(403)
   return jsonify([dict(r) for r in c.execute('SELECT status,COUNT(*) AS count,SUM(cents) AS cents,SUM(credits) AS credits FROM purchases GROUP BY status')])
 @app.post('/api/v7/password')
 def password():
  d=request.json; old=d.get('old'); new=d.get('new')
  if not isinstance(old,str) or not isinstance(new,str) or not 12<=len(new)<=128:return jsonify(error='Yeni sifre 12-128 simvol olmalidir.'),400
  with db() as c:
   u=c.execute('SELECT id,password FROM users WHERE id=? AND blocked=0',(session.get('uid'),)).fetchone()
   if not u or not check_password_hash(u['password'],old):return jsonify(error='Cari sifre yanlisdir.'),403
   c.execute('UPDATE users SET password=? WHERE id=?',(generate_password_hash(new),u['id']))
  session.clear();return jsonify(ok=True)
