"""Provider adapters. Secrets are supplied by the deployment environment."""
import os, json, base64, urllib.request, urllib.parse

def twilio_ready():
    return all(os.getenv(k) for k in ('TWILIO_ACCOUNT_SID','TWILIO_AUTH_TOKEN','TWILIO_FROM'))

def send_sms(phone, message):
    if twilio_ready():
        sid=os.environ['TWILIO_ACCOUNT_SID']; token=os.environ['TWILIO_AUTH_TOKEN']
        if not __import__('re').fullmatch(r'AC[0-9a-fA-F]{32}',sid): raise ValueError('Invalid account SID')
        url=f'https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json'
        data=urllib.parse.urlencode({'To':phone,'From':os.environ['TWILIO_FROM'],'Body':message}).encode()
        headers={'Authorization':'Basic '+base64.b64encode(f'{sid}:{token}'.encode()).decode(),'Content-Type':'application/x-www-form-urlencoded'}
    else:
        url=os.environ['BIRI_SMS_URL']; data=json.dumps({'to':phone,'message':message}).encode()
        if urllib.parse.urlsplit(url).scheme!='https': raise ValueError('HTTPS required')
        headers={'Authorization':'Bearer '+os.environ['BIRI_SMS_TOKEN'],'Content-Type':'application/json'}
    with urllib.request.urlopen(urllib.request.Request(url,data=data,headers=headers),timeout=10) as r:
        if not 200<=r.status<300: raise ValueError('Delivery rejected')

def status():
    def present(*keys): return all(os.getenv(k) for k in keys)
    return {'payment_gateway':present('BIRI_PAYMENT_URL','BIRI_PAYMENT_SECRET','PUBLIC_BASE_URL'), 'sms_twilio':twilio_ready(), 'sms_gateway':present('BIRI_SMS_URL','BIRI_SMS_TOKEN'), 'email_smtp':present('SMTP_HOST','SMTP_FROM','PUBLIC_BASE_URL'), 'push_vapid':present('BIRI_VAPID_PUBLIC','BIRI_VAPID_PRIVATE','BIRI_VAPID_SUBJECT'), 'analytics_ga4':present('BIRI_GA_ID')}

def install(app,db):
    from flask import session,jsonify
    @app.get('/api/v23/status')
    def integration_status():
        with db() as c:
            u=c.execute("SELECT u.role,COALESCE(a.role,'super') AS permission FROM users u LEFT JOIN admins18 a ON a.user=u.id WHERE u.id=? AND u.blocked=0",(session.get('uid'),)).fetchone()
        if not u or u['role']!='admin' or u['permission']!='super': return jsonify(error='Forbidden'),403
        return jsonify(configured=status(), live_verified=False)
