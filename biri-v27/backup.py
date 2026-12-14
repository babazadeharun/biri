import sqlite3, pathlib, sys, datetime, os
root=pathlib.Path(__file__).resolve().parent
source=pathlib.Path(os.getenv('BIRI_DB_PATH',str(root/'biri.db'))).resolve()
if not source.is_file(): sys.exit('Database not found')
folder=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'backups'
folder.mkdir(mode=0o700,parents=True,exist_ok=True)
target=folder/('biri-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f')+'.db')
with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src, sqlite3.connect(target) as dst:
 src.backup(dst)
 if dst.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise RuntimeError('Backup integrity check failed')
target.chmod(0o600)
print(target)
