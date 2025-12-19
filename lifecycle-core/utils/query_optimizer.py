"""
Database Query Optimization Utilities
"""
from sqlalchemy.orm import Session, joinedload, selectinload, subqueryload
from sqlalchemy import select, func
from typing import List, Type, TypeVar, Optional
from core.database import Base

T = TypeVar('T', bound=Base)

class QueryOptimizer:
    """Helper class for optimized database queries"""
    
    @staticmethod
    def get_with_relations(
        db: Session,
        model: Type[T],
        id: int,
        relations: List[str]
    ) -> Optional[T]:
        """
        Get single record with eager loading of relations
        Prevents N+1 query problem
        
        Example:
            user = QueryOptimizer.get_with_relations(
                db, User, user_id,
                ['subscription', 'api_keys', 'positions']
            )
        """
        query = select(model).where(model.id == id)
        
        for relation in relations:
            query = query.options(joinedload(getattr(model, relation)))
        
        result = db.execute(query)
        return result.scalar_one_or_none()
    
    @staticmethod
    def get_all_with_relations(
        db: Session,
        model: Type[T],
        relations: List[str],
        filters: Optional[dict] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None
    ) -> List[T]:
        """
        Get multiple records with eager loading
        
        Example:
            users = QueryOptimizer.get_all_with_relations(
                db, User,
                relations=['subscription', 'api_keys'],
                filters={'is_active': True},
                limit=100
            )
        """
        query = select(model)
        
        # Apply filters
        if filters:
            for key, value in filters.items():
                query = query.where(getattr(model, key) == value)
        
        # Eager load relations
        for relation in relations:
            query = query.options(selectinload(getattr(model, relation)))
        
        # Pagination
        if limit:
            query = query.limit(limit)
        if offset:
            query = query.offset(offset)
        
        result = db.execute(query)
        return list(result.scalars().all())
    
    @staticmethod
    def count_with_filters(
        db: Session,
        model: Type[T],
        filters: Optional[dict] = None
    ) -> int:
        """
        Count records with filters
        Optimized for large tables
        """
        query = select(func.count()).select_from(model)
        
        if filters:
            for key, value in filters.items():
                query = query.where(getattr(model, key) == value)
        
        result = db.execute(query)
        return result.scalar_one()
    
    @staticmethod
    def paginate(
        db: Session,
        model: Type[T],
        page: int = 1,
        per_page: int = 50,
        filters: Optional[dict] = None,
        relations: Optional[List[str]] = None
    ) -> dict:
        """
        Paginate query results
        Returns items, total count, and pagination info
        
        Example:
            result = QueryOptimizer.paginate(
                db, User,
                page=2,
                per_page=50,
                filters={'is_approved': True},
                relations=['subscription']
            )
        """
        # Count total
        total = QueryOptimizer.count_with_filters(db, model, filters)
        
        # Calculate pagination
        offset = (page - 1) * per_page
        total_pages = (total + per_page - 1) // per_page
        
        # Get items
        items = QueryOptimizer.get_all_with_relations(
            db, model,
            relations=relations or [],
            filters=filters,
            limit=per_page,
            offset=offset
        )
        
        return {
            'items': items,
            'total': total,
            'page': page,
            'per_page': per_page,
            'total_pages': total_pages,
            'has_next': page < total_pages,
            'has_prev': page > 1
        }

# Index creation helpers
INDEX_RECOMMENDATIONS = {
    'users': [
        'CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)',
        'CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)',
        'CREATE INDEX IF NOT EXISTS idx_users_is_approved ON users(is_approved)',
        'CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at DESC)',
    ],
    'trades': [
        'CREATE INDEX IF NOT EXISTS idx_trades_user_id ON trades(user_id)',
        'CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trades(symbol)',
        'CREATE INDEX IF NOT EXISTS idx_trades_timestamp ON trades(timestamp DESC)',
        'CREATE INDEX IF NOT EXISTS idx_trades_status ON trades(status)',
    ],
    'positions': [
        'CREATE INDEX IF NOT EXISTS idx_positions_user_id ON positions(user_id)',
        'CREATE INDEX IF NOT EXISTS idx_positions_symbol ON positions(symbol)',
        'CREATE INDEX IF NOT EXISTS idx_positions_is_open ON positions(is_open)',
    ],
    'audit_logs': [
        'CREATE INDEX IF NOT EXISTS idx_audit_user_id ON audit_logs(user_id)',
        'CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_logs(action)',
        'CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_logs(timestamp DESC)',
        'CREATE INDEX IF NOT EXISTS idx_audit_status ON audit_logs(status)',
    ]
}

def create_recommended_indexes(db: Session):
    """Create recommended indexes for performance"""
    for table, indexes in INDEX_RECOMMENDATIONS.items():
        for index_sql in indexes:
            try:
                db.execute(index_sql)
                print(f"✅ Created index: {index_sql.split('idx_')[1].split(' ')[0]}")
            except Exception as e:
                print(f"⚠️ Index creation skipped: {e}")
    
    db.commit()
