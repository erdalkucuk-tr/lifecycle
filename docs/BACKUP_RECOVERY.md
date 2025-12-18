# Database Backup & Recovery - Implementation Guide

## Overview
Automated backup system for PostgreSQL/TimescaleDB with disaster recovery procedures.

## Backup Strategy

### 1. Automated Daily Backups
```bash
#!/bin/bash
# scripts/backup_database.sh

BACKUP_DIR="/var/backups/lifecycle"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DB_NAME="lifecycle"
DB_USER="admin"
DB_HOST="timescaledb"

# Create backup directory
mkdir -p $BACKUP_DIR

# Perform backup
pg_dump -h $DB_HOST -U $DB_USER -F c -b -v -f "$BACKUP_DIR/lifecycle_$TIMESTAMP.backup" $DB_NAME

# Compress backup
gzip "$BACKUP_DIR/lifecycle_$TIMESTAMP.backup"

# Delete backups older than 30 days
find $BACKUP_DIR -name "*.backup.gz" -mtime +30 -delete

echo "Backup completed: lifecycle_$TIMESTAMP.backup.gz"
```

### 2. Cron Job Setup
```bash
# Add to crontab
# Daily backup at 2 AM
0 2 * * * /path/to/scripts/backup_database.sh

# Weekly full backup on Sunday at 3 AM
0 3 * * 0 /path/to/scripts/full_backup.sh
```

### 3. Docker Compose Backup Service
```yaml
# docker-compose.yml
services:
  backup:
    image: prodrigestivill/postgres-backup-local
    environment:
      POSTGRES_HOST: timescaledb
      POSTGRES_DB: lifecycle
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: ${DB_PASSWORD}
      SCHEDULE: "@daily"
      BACKUP_KEEP_DAYS: 30
      BACKUP_KEEP_WEEKS: 8
      BACKUP_KEEP_MONTHS: 12
    volumes:
      - ./backups:/backups
    depends_on:
      - timescaledb
```

## Recovery Procedures

### 1. Restore from Backup
```bash
#!/bin/bash
# scripts/restore_database.sh

BACKUP_FILE=$1
DB_NAME="lifecycle"
DB_USER="admin"
DB_HOST="timescaledb"

if [ -z "$BACKUP_FILE" ]; then
    echo "Usage: ./restore_database.sh <backup_file>"
    exit 1
fi

# Decompress if needed
if [[ $BACKUP_FILE == *.gz ]]; then
    gunzip -c $BACKUP_FILE > temp_backup.backup
    BACKUP_FILE="temp_backup.backup"
fi

# Drop existing database (CAUTION!)
dropdb -h $DB_HOST -U $DB_USER $DB_NAME

# Create new database
createdb -h $DB_HOST -U $DB_USER $DB_NAME

# Restore backup
pg_restore -h $DB_HOST -U $DB_USER -d $DB_NAME -v $BACKUP_FILE

# Cleanup
rm -f temp_backup.backup

echo "Database restored from $BACKUP_FILE"
```

### 2. Point-in-Time Recovery (PITR)
```bash
# Enable WAL archiving in postgresql.conf
wal_level = replica
archive_mode = on
archive_command = 'test ! -f /var/lib/postgresql/wal_archive/%f && cp %p /var/lib/postgresql/wal_archive/%f'
```

## Cloud Backup (AWS S3)

### 1. Upload to S3
```bash
#!/bin/bash
# scripts/backup_to_s3.sh

BACKUP_FILE=$1
S3_BUCKET="lifecycle-backups"
AWS_REGION="eu-central-1"

aws s3 cp $BACKUP_FILE s3://$S3_BUCKET/$(basename $BACKUP_FILE) \
    --region $AWS_REGION \
    --storage-class GLACIER
```

### 2. Automated S3 Sync
```bash
# Add to backup script
/path/to/scripts/backup_database.sh
/path/to/scripts/backup_to_s3.sh "$BACKUP_DIR/lifecycle_$TIMESTAMP.backup.gz"
```

## Monitoring & Alerts

### 1. Backup Verification
```python
# services/backup_monitor.py
import os
from datetime import datetime, timedelta

def check_backup_health(backup_dir: str) -> bool:
    """Check if recent backup exists"""
    latest_backup = max(
        [os.path.join(backup_dir, f) for f in os.listdir(backup_dir)],
        key=os.path.getctime
    )
    
    backup_age = datetime.now() - datetime.fromtimestamp(os.path.getctime(latest_backup))
    
    if backup_age > timedelta(days=1):
        # Alert: No recent backup!
        send_alert("No backup in last 24 hours!")
        return False
    
    return True
```

### 2. Slack/Email Alerts
```python
def send_backup_alert(status: str, message: str):
    """Send backup status alert"""
    if status == "success":
        email_service.send_email(
            to="admin@lifecycle.tr",
            subject="✅ Backup Successful",
            body=message
        )
    else:
        email_service.send_email(
            to="admin@lifecycle.tr",
            subject="🚨 Backup Failed",
            body=message
        )
```

## Disaster Recovery Plan

### Scenario 1: Database Corruption
1. Stop application
2. Restore from latest backup
3. Verify data integrity
4. Restart application

### Scenario 2: Complete Server Loss
1. Provision new server
2. Install PostgreSQL/TimescaleDB
3. Restore from S3 backup
4. Update DNS/connection strings
5. Restart application

### Scenario 3: Partial Data Loss
1. Identify affected time range
2. Restore to temporary database
3. Export affected data
4. Import to production
5. Verify consistency

## Testing Recovery

### Monthly Recovery Drill
```bash
# Test restore on staging environment
./restore_database.sh latest_backup.backup.gz
# Verify application functionality
# Document any issues
```

## Status: ⚠️ READY FOR IMPLEMENTATION
All scripts provided. Setup required:
1. Configure backup directory
2. Set up cron jobs
3. Configure S3 (optional)
4. Test recovery procedure
