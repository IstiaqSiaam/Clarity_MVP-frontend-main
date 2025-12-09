-- Migration: Create client_therapist_relationships table
-- Run with: psql -U clarity -d clarity -f scripts/create_relationships_table.sql

-- Create table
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

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_client_therapist_client ON client_therapist_relationships(client_id);
CREATE INDEX IF NOT EXISTS idx_client_therapist_therapist ON client_therapist_relationships(therapist_id);
CREATE INDEX IF NOT EXISTS idx_client_therapist_status ON client_therapist_relationships(status);

-- Verify
SELECT 'Table created successfully!' as result
WHERE EXISTS (
    SELECT FROM information_schema.tables 
    WHERE table_name = 'client_therapist_relationships'
);
