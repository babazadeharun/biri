from flask import request, session, jsonify
from v13 import eligible

def ranked(c, job):
    candidates=[]
    for p in c.execute("SELECT * FROM users WHERE role='pro' AND blocked=0 AND service=?",(job['service'],)).fetchall():
        if not eligible(c,p,job): continue
        rating,n=c.execute('SELECT COALESCE(AVG(score),0),COUNT(*) FROM reviews WHERE pro=?',(p['id'],)).fetchone()
        done=c.execute("SELECT COUNT(*) FROM jobs JOIN offers ON offers.id=jobs.chosen WHERE offers.pro=? AND jobs.status='completed'",(p['id'],)).fetchone()[0]
        score=30+15*bool(p['city'] and p['city']==job['city'])+10*bool(p['district'] and p['district']==job['district'])+10*bool(p['specialty'] and p['specialty']==job['specialty'])+15*rating/5+min(done,10)+10*bool(p['verified'])
        candidates.append((score,p['id']))
    return [pid for _,pid in sorted(candidates,key=lambda x:(-x[0],x[1]))]

def install(app,db):
    with db() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS offer_cost22(offer INTEGER PRIMARY KEY,cost INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS refunds22(offer INTEGER PRIMARY KEY,reason TEXT NOT NULL,status TEXT DEFAULT 'pending',created TEXT DEFAULT CURRENT_TIMESTAMP); CREATE TABLE IF NOT EXISTS packages22(id INTEGER PRIMARY KEY,pro INTEGER,title TEXT NOT NULL,price INTEGER NOT NULL,description TEXT NOT NULL); CREATE TABLE IF NOT EXISTS routes22(job INTEGER,pro INTEGER,PRIMARY KEY(job,pro));''')
    @app.post('/api/v22/<action>')
    def market22(action):
        d=request.get_json(silent=True); d=d if isinstance(d,dict) else {}; uid=session.get('uid')
        def fail(msg='Məlumat düzgün deyil',code=400): return jsonify(error=msg),code
        with db() as c:
            u=c.execute('SELECT * FROM users WHERE id=? AND blocked=0',(uid,)).fetchone()
            if not u:return fail('Giriş tələb olunur',401)
            def rows(q,p=()):return [dict(r) for r in c.execute(q,p)]
            if action=='refund_admin' and u['role']=='admin':
                if 'offer' in d:
                    if d.get('status') not in ('approved','rejected'):return fail()
                    c.execute('BEGIN IMMEDIATE')
                    r=c.execute("SELECT refunds22.*,offers.pro,offer_cost22.cost FROM refunds22 JOIN offers ON offers.id=refunds22.offer JOIN offer_cost22 USING(offer) WHERE offer=? AND status='pending'",(d['offer'],)).fetchone()
                    if not r:return fail('Sorğu artıq işlənib və ya mövcud deyil')
                    c.execute('UPDATE refunds22 SET status=? WHERE offer=?',(d['status'],r['offer']))
                    if d['status']=='approved':
                        c.execute('UPDATE users SET credits=credits+? WHERE id=?',(r['cost'],r['pro']))
                        c.execute('INSERT INTO ledger(user,amount,reason) VALUES(?,?,?)',(r['pro'],r['cost'],'V22 refund #'+str(r['offer'])))
                    c.execute('INSERT INTO audit(actor,action,target) VALUES(?,?,?)',(uid,'refund22_'+d['status'],str(r['offer'])))
                return jsonify(items=rows('SELECT refunds22.*,offers.pro,offer_cost22.cost FROM refunds22 JOIN offers ON offers.id=refunds22.offer JOIN offer_cost22 USING(offer) ORDER BY created DESC'))
            if u['role']!='pro':return fail('İcazə yoxdur',403)
            if action=='refund':
                reason=d.get('reason'); oid=d.get('offer')
                if not isinstance(reason,str) or not 5<=len(reason.strip())<=1000:return fail()
                if not c.execute('SELECT 1 FROM offers JOIN offer_cost22 ON offer=offers.id WHERE offers.id=? AND pro=? AND cost>0',(oid,uid)).fetchone():return fail('Yalnız V22-də ödənilmiş öz təklifiniz üçün mümkündür')
                if not c.execute('INSERT OR IGNORE INTO refunds22(offer,reason) VALUES(?,?)',(oid,reason.strip())).rowcount:return fail('Artıq müraciət edilib')
            elif action=='package':
                title,price,desc=d.get('title'),d.get('price'),d.get('description')
                if not isinstance(title,str) or not 1<=len(title.strip())<=100 or type(price)!=int or not 1<=price<=100000000 or not isinstance(desc,str) or len(desc)>1000:return fail()
                c.execute('INSERT INTO packages22(pro,title,price,description) VALUES(?,?,?,?)',(uid,title.strip(),price,desc))
            elif action=='package_delete':c.execute('DELETE FROM packages22 WHERE id=? AND pro=?',(d.get('id'),uid))
            elif action!='overview':return fail(code=404)
            return jsonify(stats=dict(c.execute("SELECT COUNT(*) offers,COALESCE(SUM(CASE WHEN jobs.chosen=offers.id THEN 1 ELSE 0 END),0) won,COALESCE(SUM(CASE WHEN jobs.chosen=offers.id AND jobs.status='completed' THEN 1 ELSE 0 END),0) completed FROM offers JOIN jobs ON jobs.id=offers.job WHERE offers.pro=?",(uid,)).fetchone()),offers=rows('SELECT offers.id,jobs.service,offer_cost22.cost,refunds22.status FROM offers JOIN jobs ON jobs.id=offers.job JOIN offer_cost22 ON offer_cost22.offer=offers.id LEFT JOIN refunds22 ON refunds22.offer=offers.id WHERE offers.pro=?',(uid,)),packages=rows('SELECT * FROM packages22 WHERE pro=?',(uid,)))
    @app.get('/api/v22/packages/<int:pid>')
    def public_packages22(pid):
        with db() as c:return jsonify([dict(r) for r in c.execute("SELECT title,price,description FROM packages22 JOIN users ON users.id=packages22.pro WHERE pro=? AND users.blocked=0 AND users.role='pro'",(pid,))])
