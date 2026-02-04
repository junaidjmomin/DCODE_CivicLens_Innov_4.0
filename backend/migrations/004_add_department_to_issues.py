"""
Migration: Add department field to issues table
"""

from sqlalchemy import text


async def upgrade(db):
    """Add department column to issues table."""
    await db.execute(text("""
        ALTER TABLE issues ADD COLUMN department VARCHAR(100) DEFAULT NULL;
    """))
    
    # Update existing issues with department based on issue_type
    department_map = {
        'pothole': 'Roads & Infrastructure',
        'road_damage': 'Roads & Infrastructure',
        'broken_streetlight': 'Electrical Department',
        'open_manhole': 'Sewage & Drainage',
        'drainage_block': 'Sewage & Drainage',
        'garbage_overflow': 'Sanitation Department',
        'water_leakage': 'Water Supply',
        'illegal_construction': 'Town Planning',
        'encroachment': 'Town Planning',
        'noise_pollution': 'Environmental Department',
        'air_pollution': 'Environmental Department',
        'other': 'General Administration',
    }
    
    for issue_type, department in department_map.items():
        await db.execute(text(f"""
            UPDATE issues 
            SET department = '{department}' 
            WHERE issue_type = '{issue_type}' AND department IS NULL;
        """))
    
    await db.commit()
    print("✅ Migration 004: Added department column to issues table")


async def downgrade(db):
    """Remove department column from issues table."""
    await db.execute(text("""
        ALTER TABLE issues DROP COLUMN department;
    """))
    await db.commit()
    print("✅ Migration 004: Removed department column from issues table")
