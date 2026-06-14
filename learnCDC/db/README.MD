pg_restore \
  --clean --if-exists --no-owner \
  --no-privileges \
  -U postgres \
  -d dreamchaserhub \
  /backups/dreamchaserhub_backup_db.dump
