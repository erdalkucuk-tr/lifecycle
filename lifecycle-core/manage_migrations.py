#!/usr/bin/env python3
"""
Database Migration Management CLI for Lifecycle Core

This script provides command-line utilities for managing Alembic database migrations.

Usage:
    python manage_migrations.py status          # Show migration status
    python manage_migrations.py upgrade         # Apply all pending migrations
    python manage_migrations.py downgrade       # Rollback one migration
    python manage_migrations.py downgrade -n 2  # Rollback 2 migrations
    python manage_migrations.py create "message" # Create new migration
    python manage_migrations.py create "message" --empty  # Create empty migration

Requirements: 9.1, 9.2, 9.3, 9.4, 9.5
"""
import argparse
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.migration_service import (
    get_migration_status,
    run_migrations,
    rollback_migration,
    create_migration,
    check_database_connection,
    get_current_revision,
    get_pending_migrations
)


def cmd_status(args):
    """Show current migration status."""
    print("\n📊 Database Migration Status")
    print("=" * 50)
    
    # Check connection first
    connected, msg = check_database_connection()
    if not connected:
        print(f"❌ {msg}")
        return 1
    
    print(f"✅ Database connection: OK")
    
    status = get_migration_status()
    
    print(f"\n📍 Current revision: {status['current_revision'] or 'None (no migrations applied)'}")
    print(f"🎯 Head revision: {status['head_revision'] or 'None'}")
    print(f"📦 Pending migrations: {status['pending_migrations']}")
    
    if status['pending_revision_ids']:
        print("\n📋 Pending revisions:")
        for rev in status['pending_revision_ids']:
            print(f"   - {rev}")
    
    if status['is_up_to_date']:
        print("\n✅ Database is up to date!")
    else:
        print("\n⚠️  Database has pending migrations. Run 'upgrade' to apply them.")
    
    print()
    return 0


def cmd_upgrade(args):
    """Apply pending migrations."""
    print("\n🔄 Running database migrations...")
    print("=" * 50)
    
    target = args.revision if args.revision else "head"
    
    success, message = run_migrations(target)
    
    if success:
        print(f"\n✅ {message}")
        return 0
    else:
        print(f"\n❌ {message}")
        return 1


def cmd_downgrade(args):
    """Rollback migrations."""
    print(f"\n⏪ Rolling back {args.steps} migration(s)...")
    print("=" * 50)
    
    # Confirm rollback
    if not args.yes:
        confirm = input("Are you sure you want to rollback? (y/N): ")
        if confirm.lower() != 'y':
            print("Rollback cancelled.")
            return 0
    
    success, message = rollback_migration(args.steps)
    
    if success:
        print(f"\n✅ {message}")
        return 0
    else:
        print(f"\n❌ {message}")
        return 1


def cmd_create(args):
    """Create a new migration."""
    print(f"\n📝 Creating new migration: {args.message}")
    print("=" * 50)
    
    autogenerate = not args.empty
    
    success, message = create_migration(args.message, autogenerate=autogenerate)
    
    if success:
        print(f"\n✅ {message}")
        if autogenerate:
            print("   Migration was auto-generated from model changes.")
        else:
            print("   Empty migration created. Edit the file to add your changes.")
        return 0
    else:
        print(f"\n❌ {message}")
        return 1


def cmd_history(args):
    """Show migration history."""
    print("\n📜 Migration History")
    print("=" * 50)
    
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from services.migration_service import get_alembic_config, check_database_connection
    
    config = get_alembic_config()
    script = ScriptDirectory.from_config(config)
    
    # Try to get current revision, but don't fail if database is unavailable
    current = None
    connected, msg = check_database_connection()
    if connected:
        current = get_current_revision()
    else:
        print(f"\n⚠️  Database not available: {msg}")
        print("   Showing available migrations without current marker.\n")
    
    print("\nRevisions (newest first):")
    print("-" * 50)
    
    for rev in script.walk_revisions():
        marker = "→" if current and rev.revision == current else " "
        print(f"{marker} {rev.revision}: {rev.doc or 'No description'}")
    
    print()
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Lifecycle Core Database Migration Manager",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s status                    Show migration status
  %(prog)s upgrade                   Apply all pending migrations
  %(prog)s upgrade --revision 002    Upgrade to specific revision
  %(prog)s downgrade                 Rollback one migration
  %(prog)s downgrade -n 2            Rollback 2 migrations
  %(prog)s create "Add user table"   Create auto-generated migration
  %(prog)s create "Custom SQL" --empty  Create empty migration
  %(prog)s history                   Show migration history
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Status command
    status_parser = subparsers.add_parser("status", help="Show migration status")
    status_parser.set_defaults(func=cmd_status)
    
    # Upgrade command
    upgrade_parser = subparsers.add_parser("upgrade", help="Apply pending migrations")
    upgrade_parser.add_argument(
        "--revision", "-r",
        help="Target revision (default: head)"
    )
    upgrade_parser.set_defaults(func=cmd_upgrade)
    
    # Downgrade command
    downgrade_parser = subparsers.add_parser("downgrade", help="Rollback migrations")
    downgrade_parser.add_argument(
        "-n", "--steps",
        type=int,
        default=1,
        help="Number of migrations to rollback (default: 1)"
    )
    downgrade_parser.add_argument(
        "-y", "--yes",
        action="store_true",
        help="Skip confirmation prompt"
    )
    downgrade_parser.set_defaults(func=cmd_downgrade)
    
    # Create command
    create_parser = subparsers.add_parser("create", help="Create new migration")
    create_parser.add_argument(
        "message",
        help="Migration description"
    )
    create_parser.add_argument(
        "--empty",
        action="store_true",
        help="Create empty migration (no autogenerate)"
    )
    create_parser.set_defaults(func=cmd_create)
    
    # History command
    history_parser = subparsers.add_parser("history", help="Show migration history")
    history_parser.set_defaults(func=cmd_history)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
