#!/bin/bash

###############################################################################
# Lifecycle Database Restore Script
# Restore PostgreSQL/TimescaleDB from backup file
###############################################################################

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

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

# Check arguments
if [ -z "$1" ]; then
    error "Usage: $0 <backup_file>"
    echo "Example: $0 /var/backups/lifecycle/lifecycle_20241216_120000.backup.gz"
    exit 1
fi

BACKUP_FILE="$1"
DB_NAME="${DB_NAME:-lifecycle}"
DB_USER="${DB_USER:-admin}"
DB_HOST="${DB_HOST:-timescaledb}"
DB_PORT="${DB_PORT:-5432}"

# Verify backup file exists
if [ ! -f "$BACKUP_FILE" ]; then
    error "Backup file not found: $BACKUP_FILE"
    exit 1
fi

log "Restore Configuration:"
log "  Backup File: $BACKUP_FILE"
log "  Database: $DB_NAME"
log "  Host: $DB_HOST"
log "  User: $DB_USER"

# Verify checksum if available
CHECKSUM_FILE="${BACKUP_FILE}.sha256"
if [ -f "$CHECKSUM_FILE" ]; then
    log "Verifying backup integrity..."
    if sha256sum -c "$CHECKSUM_FILE" > /dev/null 2>&1; then
        log "✓ Checksum verified"
    else
        error "Checksum verification failed!"
        exit 1
    fi
else
    warning "No checksum file found, skipping verification"
fi

# Decompress if needed
TEMP_BACKUP=""
if [[ "$BACKUP_FILE" == *.gz ]]; then
    log "Decompressing backup..."
    TEMP_BACKUP="/tmp/lifecycle_restore_$(date +%s).backup"
    gunzip -c "$BACKUP_FILE" > "$TEMP_BACKUP"
    RESTORE_FILE="$TEMP_BACKUP"
else
    RESTORE_FILE="$BACKUP_FILE"
fi

# Confirmation
warning "⚠️  WARNING: This will DROP and RECREATE the database!"
warning "All existing data will be LOST!"
read -p "Are you sure you want to continue? (yes/no): " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
    log "Restore cancelled by user"
    [ -n "$TEMP_BACKUP" ] && rm -f "$TEMP_BACKUP"
    exit 0
fi

# Terminate existing connections
log "Terminating existing database connections..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d postgres -c "
    SELECT pg_terminate_backend(pg_stat_activity.pid)
    FROM pg_stat_activity
    WHERE pg_stat_activity.datname = '$DB_NAME'
    AND pid <> pg_backend_pid();
" > /dev/null 2>&1 || warning "Could not terminate connections"

# Drop existing database
log "Dropping existing database..."
dropdb -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" --if-exists "$DB_NAME" || error "Failed to drop database"

# Create new database
log "Creating new database..."
createdb -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" "$DB_NAME" || error "Failed to create database"

# Restore backup
log "Restoring backup..."
if pg_restore -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -v "$RESTORE_FILE" 2>&1 | tee "/tmp/restore_$(date +%s).log"; then
    log "✓ Restore completed successfully"
else
    error "Restore failed!"
    [ -n "$TEMP_BACKUP" ] && rm -f "$TEMP_BACKUP"
    exit 1
fi

# Cleanup temporary file
if [ -n "$TEMP_BACKUP" ]; then
    log "Cleaning up temporary files..."
    rm -f "$TEMP_BACKUP"
fi

# Verify restore
log "Verifying restore..."
TABLE_COUNT=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';" | tr -d ' ')
log "Tables restored: $TABLE_COUNT"

log "✅ Database restore completed successfully!"

exit 0
