#!/bin/bash

###############################################################################
# Lifecycle Database Backup Script
# Automated PostgreSQL/TimescaleDB backup with compression and retention
###############################################################################

set -e  # Exit on error

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/var/backups/lifecycle}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DB_NAME="${DB_NAME:-lifecycle}"
DB_USER="${DB_USER:-admin}"
DB_HOST="${DB_HOST:-timescaledb}"
DB_PORT="${DB_PORT:-5432}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Logging
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Create backup directory
log "Creating backup directory: $BACKUP_DIR"
mkdir -p "$BACKUP_DIR"

# Check if database is accessible
log "Checking database connection..."
if ! pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" > /dev/null 2>&1; then
    error "Database is not accessible!"
    exit 1
fi

# Backup filename
BACKUP_FILE="$BACKUP_DIR/lifecycle_${TIMESTAMP}.backup"
COMPRESSED_FILE="${BACKUP_FILE}.gz"

# Perform backup
log "Starting database backup..."
log "Database: $DB_NAME"
log "Host: $DB_HOST"
log "Output: $BACKUP_FILE"

if pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -F c -b -v -f "$BACKUP_FILE" "$DB_NAME" 2>&1 | tee "$BACKUP_DIR/backup_${TIMESTAMP}.log"; then
    log "Backup completed successfully"
else
    error "Backup failed!"
    exit 1
fi

# Compress backup
log "Compressing backup..."
if gzip "$BACKUP_FILE"; then
    log "Compression completed: $COMPRESSED_FILE"
    BACKUP_SIZE=$(du -h "$COMPRESSED_FILE" | cut -f1)
    log "Backup size: $BACKUP_SIZE"
else
    error "Compression failed!"
    exit 1
fi

# Calculate checksum
log "Calculating checksum..."
CHECKSUM=$(sha256sum "$COMPRESSED_FILE" | cut -d' ' -f1)
echo "$CHECKSUM  $(basename $COMPRESSED_FILE)" > "${COMPRESSED_FILE}.sha256"
log "Checksum: $CHECKSUM"

# Clean old backups
log "Cleaning old backups (older than $RETENTION_DAYS days)..."
DELETED_COUNT=$(find "$BACKUP_DIR" -name "lifecycle_*.backup.gz" -mtime +$RETENTION_DAYS -delete -print | wc -l)
if [ "$DELETED_COUNT" -gt 0 ]; then
    log "Deleted $DELETED_COUNT old backup(s)"
else
    log "No old backups to delete"
fi

# List recent backups
log "Recent backups:"
ls -lh "$BACKUP_DIR"/lifecycle_*.backup.gz 2>/dev/null | tail -5 || log "No backups found"

# Send notification (optional)
if [ -n "$SLACK_WEBHOOK_URL" ]; then
    log "Sending Slack notification..."
    curl -X POST "$SLACK_WEBHOOK_URL" \
        -H 'Content-Type: application/json' \
        -d "{\"text\":\"✅ Database backup completed\n\nFile: $(basename $COMPRESSED_FILE)\nSize: $BACKUP_SIZE\nChecksum: ${CHECKSUM:0:16}...\"}" \
        > /dev/null 2>&1 || warning "Failed to send Slack notification"
fi

log "Backup process completed successfully!"
log "Backup file: $COMPRESSED_FILE"

exit 0
