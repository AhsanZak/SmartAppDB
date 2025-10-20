"""
Update database to add unique constraints
"""
from sqlalchemy import text
from app.core.database import engine
from app.core.logger import logger

def update_constraints():
    """Add unique constraint to knowledge_bases table."""
    try:
        with engine.connect() as conn:
            # Check if constraint already exists
            check_query = text("""
                SELECT COUNT(*) as count
                FROM information_schema.TABLE_CONSTRAINTS
                WHERE CONSTRAINT_SCHEMA = 'smart_mijharr_db_v2'
                AND TABLE_NAME = 'knowledge_bases'
                AND CONSTRAINT_NAME = 'uq_user_kb_name'
            """)
            
            result = conn.execute(check_query)
            count = result.fetchone()[0]
            
            if count > 0:
                logger.info("✅ Unique constraint already exists")
                return
            
            # First, modify column length to 191 (MySQL UTF-8 key limit)
            logger.info("📝 Modifying name column length...")
            modify_column_query = text("""
                ALTER TABLE knowledge_bases
                MODIFY COLUMN name VARCHAR(191) NOT NULL
            """)
            conn.execute(modify_column_query)
            conn.commit()
            logger.info("✅ Column length modified")
            
            # Delete duplicate entries (keep the oldest one)
            logger.info("🗑️  Removing duplicate knowledge bases...")
            delete_duplicates_query = text("""
                DELETE kb1 FROM knowledge_bases kb1
                INNER JOIN knowledge_bases kb2
                WHERE kb1.user_id = kb2.user_id
                  AND kb1.name = kb2.name
                  AND kb1.created_at > kb2.created_at
            """)
            result = conn.execute(delete_duplicates_query)
            conn.commit()
            if result.rowcount > 0:
                logger.info(f"✅ Removed {result.rowcount} duplicate entries")
            else:
                logger.info("✅ No duplicates found")
            
            # Add unique constraint
            logger.info("📝 Adding unique constraint...")
            add_constraint_query = text("""
                ALTER TABLE knowledge_bases
                ADD CONSTRAINT uq_user_kb_name UNIQUE (user_id, name)
            """)
            
            conn.execute(add_constraint_query)
            conn.commit()
            
            logger.info("✅ Added unique constraint on (user_id, name)")
            
    except Exception as e:
        logger.error(f"❌ Error updating constraints: {e}")
        raise

if __name__ == "__main__":
    logger.info("🔧 Updating database constraints...")
    update_constraints()
    logger.info("✅ Database constraints updated successfully!")

