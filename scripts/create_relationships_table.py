#!/usr/bin/env python3
"""
Create client_therapist_relationships table

Run this script to add the new table for therapist-client relationships.
"""
import asyncio
import asyncpg
import os

DATABASE_URL = os.getenv("POSTGRES_URL", "postgresql://clarity:clarity@localhost:5432/clarity")


async def create_table():
    """Create the client_therapist_relationships table"""
    # Parse connection string
    conn = await asyncpg.connect(DATABASE_URL)
    
    try:
        print("Creating client_therapist_relationships table...")
        
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS client_therapist_relationships (
                id SERIAL PRIMARY KEY,
                client_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                therapist_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                status VARCHAR(20) NOT NULL DEFAULT 'pending',
                permissions JSONB NOT NULL DEFAULT '{"read_journals": true, "view_analytics": true, "add_notes": true}'::jsonb,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(client_id, therapist_id)
            );
        """)
        
        print("✓ Table created successfully")
        
        print("Creating indexes...")
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_client_therapist_client 
            ON client_therapist_relationships(client_id);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_client_therapist_therapist 
            ON client_therapist_relationships(therapist_id);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_client_therapist_status 
            ON client_therapist_relationships(status);
        """)
        
        print("✓ Indexes created successfully")
        
        # Verify table exists
        result = await conn.fetchval("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'client_therapist_relationships'
            );
        """)
        
        if result:
            print("✅ Migration completed successfully!")
        else:
            print("❌ Migration failed - table not found")
        
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(create_table())
