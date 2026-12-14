from flask import request, session, jsonify, abort, render_template_string

def matches(pro, job):
    return (pro['service']==job['service'] and (not pro['city'] or pro['city']==job['city']) and (not pro['district'] or not job['district'] or pro['district']==job['district']) and (not pro['specialty'] or not job['specialty'] or pro['specialty']==job['specialty']))

def install(app, db):
    with db() as c:
        for table, cols in [('users', ['district','specialty','schedule']),('jobs',['district','specialty'])]:
            existing={r[1] for r in c.execute('PRAGMA table_info('+table+')')}
            for col in cols:
                if col not in existing: c.execute(f"ALTER TABLE {table} ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
        c.execute('CREATE TABLE IF NOT EXISTS service_rates(service TEXT PRIMARY KEY,cost INTEGER NOT NULL CHECK(cost BETWEEN 0 AND 1000))')
    def actor(c, role):
        u=c.execute('SELECT * FROM users WHERE id=? AND blocked=0 AND role=?',(session.get('uid'),role)).fetchone()
        if not u: abort(403)
        return u
    @app.route('/api/v12/preferences',methods=['GET','POST'])
    def preferences():
        with db() as c:
            u=actor(c,'pro')
            if request.method=='POST':
                d=request.get_json(silent=True) or {}; vals=[d.get(k,'') for k in ('district','specialty','schedule')]
                if any(not isinstance(v,str) or len(v)>200 for v in vals): abort(400)
                c.execute('UPDATE users SET district=?,specialty=?,schedule=? WHERE id=?',(*[v.strip() for v in vals],u['id']))
                return jsonify(ok=True)
            return jsonify({k:u[k] for k in ('district','specialty','schedule')})
    @app.route('/api/v12/rates',methods=['GET','POST'])
    def rates():
        with db() as c:
            u=actor(c,'admin')
            if request.method=='POST':
                d=request.get_json(silent=True) or {}; cost=d.get('cost'); service=d.get('service')
                if type(cost) is not int or not 0<=cost<=1000 or not c.execute('SELECT 1 FROM categories WHERE name=?',(service,)).fetchone(): abort(400)
                c.execute('INSERT INTO service_rates VALUES(?,?) ON CONFLICT(service) DO UPDATE SET cost=excluded.cost',(service,cost))
                c.execute('INSERT INTO audit(actor,action,target) VALUES(?,?,?)',(u['id'],'service_rate',service))
            return jsonify([dict(r) for r in c.execute("SELECT name,COALESCE(cost,(SELECT value FROM settings WHERE key='offer_cost')) cost FROM categories LEFT JOIN service_rates ON service=name WHERE active=1")])
    @app.get('/pro/<int:pid>')
    def public_profile(pid):
        with db() as c:
            p=c.execute("SELECT name,service,city,district,specialty,schedule,bio,experience,verified FROM users WHERE id=? AND role='pro' AND blocked=0",(pid,)).fetchone()
            if not p: abort(404)
            photos=c.execute('SELECT image FROM portfolio WHERE pro=?',(pid,)).fetchall(); reviews=c.execute('SELECT score,body FROM reviews WHERE pro=?',(pid,)).fetchall()
        return render_template_string('''<!doctype html><html lang="az"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{{p.name}} | BIRI</title><link rel="stylesheet" href="/style.css"><main class="wrap"><a href="/">BIRI — Ana səhifə</a><h1>{{p.name}} {% if p.verified %}✓{% endif %}</h1><p>{{p.service}} · {{p.specialty}} · {{p.city}} {{p.district}}</p><p>{{p.experience}} il təcrübə</p><p>{{p.bio}}</p><h2>İş qrafiki</h2><p>{{p.schedule or 'Qeyd edilməyib'}}</p><h2>Portfolio</h2><div class="steps">{% for x in photos %}<img style="width:100%;max-width:300px" src="{{x.image}}" alt="İş nümunəsi">{% endfor %}</div><h2>Rəylər</h2>{% for r in reviews %}<p>{{r.score}} / 5 — {{r.body}}</p>{% else %}<p>Hələ rəy yoxdur.</p>{% endfor %}<a href="/">Xidmət sorğusu yarat</a></main></html>''',p=p,photos=photos,reviews=reviews)
