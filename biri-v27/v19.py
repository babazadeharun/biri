"""Cross-cutting API safeguards and additive database indexes."""
import os, sqlite3
from flask import request, jsonify

INDEXES = (
 ('jobs_owner_status','jobs','owner,status'),
 ('jobs_service_status','jobs','service,status'),
 ('offers_pro_job','offers','pro,job'),
 ('messages_offer_id','messages','offer,id'),
 ('reviews_pro','reviews','pro'),
 ('notices_user_id','notices','user,id'),
 ('ledger_user_id','ledger','user,id'),
 ('payments14_user_created','payments14','user,created'),
 ('jobs_created18','jobs','created18'),
)

def install(app, db):
 with db() as c:
  for name, table, columns in INDEXES:
   c.execute(f'CREATE INDEX IF NOT EXISTS {name} ON {table}({columns})')
 @app.before_request
 def validate_api():
  if not request.path.startswith('/api/') or request.method != 'POST': return
  if request.headers.get('Sec-Fetch-Site') == 'cross-site' and request.path != '/api/v14/callback':
   return jsonify(error='Cross-site request rejected'),403
  if not request.is_json:
   return jsonify(error='JSON required'),415
  if not isinstance(request.get_json(silent=True),dict):
   return jsonify(error='JSON object required'),400
 app.before_request_funcs[None].remove(validate_api)
 app.before_request_funcs[None].insert(0,validate_api)
 @app.errorhandler(413)
 def too_large(error):
  return jsonify(error='Request too large'),413
 @app.errorhandler(sqlite3.OperationalError)
 def database_error(error):
  app.logger.error('Database operation failed: %s',error)
  return jsonify(error='Database temporarily unavailable'),503
 @app.after_request
 def headers(response):
  if request.path.startswith('/api/') or request.path.startswith('/admin'):
   response.headers['Cache-Control']='no-store'
  response.headers.setdefault('X-Content-Type-Options','nosniff')
  response.headers.setdefault('X-Frame-Options','DENY')
  response.headers.setdefault('Referrer-Policy','strict-origin-when-cross-origin')
  if app.config.get('SESSION_COOKIE_SECURE'):
   response.headers['Strict-Transport-Security']='max-age=31536000'
  return response
