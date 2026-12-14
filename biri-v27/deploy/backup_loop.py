import pathlib, subprocess, sys, time, logging
logging.basicConfig(level=logging.INFO)
while True:
    try:
        subprocess.run([sys.executable, '/app/backup.py', '/backups'], check=True)
        files = sorted(pathlib.Path('/backups').glob('biri-*.db'), reverse=True)
        for old in files[14:]:
            old.unlink()
    except Exception:
        logging.exception('Backup failed; retry in 5 minutes')
        time.sleep(300)
        continue
    time.sleep(86400)
