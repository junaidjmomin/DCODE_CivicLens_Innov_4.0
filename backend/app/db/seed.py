"""
CivicLens Database Seeder

Seeds initial data for wards, sample users, and test issues.
Run with: python -m app.db.seed
"""

import asyncio
import uuid
from datetime import datetime, timedelta
import random
from passlib.context import CryptContext

from app.core.database import async_session_maker, engine, Base
from app.models import User, Ward, Issue, Fund

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# Ward data for 16 wards (as per architecture)
WARD_DATA = [
    {"code": "W01", "name": "Central Zone", "zone": "North", "population": 45000, "area_sq_km": 12.5},
    {"code": "W02", "name": "Market District", "zone": "North", "population": 38000, "area_sq_km": 8.3},
    {"code": "W03", "name": "Residential East", "zone": "East", "population": 52000, "area_sq_km": 15.2},
    {"code": "W04", "name": "Industrial Area", "zone": "East", "population": 28000, "area_sq_km": 22.1},
    {"code": "W05", "name": "University Zone", "zone": "South", "population": 35000, "area_sq_km": 10.8},
    {"code": "W06", "name": "Hospital District", "zone": "South", "population": 42000, "area_sq_km": 9.5},
    {"code": "W07", "name": "Heritage Area", "zone": "West", "population": 31000, "area_sq_km": 7.2},
    {"code": "W08", "name": "Commercial Hub", "zone": "West", "population": 48000, "area_sq_km": 11.4},
    {"code": "W09", "name": "Green Belt", "zone": "North", "population": 25000, "area_sq_km": 18.6},
    {"code": "W10", "name": "Tech Park", "zone": "East", "population": 33000, "area_sq_km": 14.3},
    {"code": "W11", "name": "Lakeside Colony", "zone": "South", "population": 29000, "area_sq_km": 13.7},
    {"code": "W12", "name": "Railway Zone", "zone": "West", "population": 41000, "area_sq_km": 6.9},
    {"code": "W13", "name": "Outer Ring", "zone": "North", "population": 22000, "area_sq_km": 25.4},
    {"code": "W14", "name": "Airport Area", "zone": "East", "population": 18000, "area_sq_km": 32.1},
    {"code": "W15", "name": "Suburban South", "zone": "South", "population": 27000, "area_sq_km": 19.8},
    {"code": "W16", "name": "New Development", "zone": "West", "population": 15000, "area_sq_km": 28.5},
]

# Base coordinates for wards (Mumbai area as example)
BASE_LAT = 19.0760
BASE_LNG = 72.8777


async def seed_database():
    """Seed the database with initial data."""
    
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    print("📦 Starting database seeding...")
    
    async with async_session_maker() as session:
        try:
            # 1. Seed Wards
            print("🏘️ Seeding wards...")
            ward_ids = []
            for i, ward_data in enumerate(WARD_DATA):
                ward = Ward(
                    id=str(uuid.uuid4()),
                    code=ward_data["code"],
                    name=ward_data["name"],
                    zone=ward_data["zone"],
                    city="Mumbai",
                    state="Maharashtra",
                    center_lat=BASE_LAT + (random.uniform(-0.1, 0.1)),
                    center_lng=BASE_LNG + (random.uniform(-0.1, 0.1)),
                    area_sq_km=ward_data["area_sq_km"],
                    population=ward_data["population"],
                    households=ward_data["population"] // 4,
                    road_length_km=random.uniform(20, 80),
                    streetlights_count=random.randint(200, 800),
                    drainage_length_km=random.uniform(10, 40),
                    annual_budget=random.uniform(5000000, 20000000),
                    created_at=datetime.utcnow()
                )
                session.add(ward)
                ward_ids.append(ward.id)
            
            await session.flush()
            print(f"   ✅ Created {len(WARD_DATA)} wards")
            
            # 2. Seed Users
            print("👥 Seeding users...")
            
            # Admin user
            admin = User(
                id=str(uuid.uuid4()),
                email="admin@civiclens.gov",
                password_hash=pwd_context.hash("admin123"),
                name="System Administrator",
                role="admin",
                is_active=True,
                created_at=datetime.utcnow()
            )
            session.add(admin)
            
            # Officials (one per zone)
            officials = []
            zones = ["North", "East", "South", "West"]
            for zone in zones:
                official = User(
                    id=str(uuid.uuid4()),
                    email=f"official.{zone.lower()}@civiclens.gov",
                    password_hash=pwd_context.hash("official123"),
                    name=f"{zone} Zone Official",
                    role="official",
                    is_active=True,
                    created_at=datetime.utcnow()
                )
                session.add(official)
                officials.append(official)
            
            # Surveyors
            surveyors = []
            for i in range(4):
                surveyor = User(
                    id=str(uuid.uuid4()),
                    email=f"surveyor{i+1}@civiclens.gov",
                    password_hash=pwd_context.hash("surveyor123"),
                    name=f"Field Surveyor {i+1}",
                    role="surveyor",
                    is_active=True,
                    created_at=datetime.utcnow()
                )
                session.add(surveyor)
                surveyors.append(surveyor)
            
            # Sample citizens
            citizens = []
            for i in range(10):
                citizen = User(
                    id=str(uuid.uuid4()),
                    email=f"citizen{i+1}@example.com",
                    password_hash=pwd_context.hash("citizen123"),
                    name=f"Citizen User {i+1}",
                    role="citizen",
                    trust_score=random.uniform(40, 90),
                    total_reports=random.randint(0, 20),
                    verified_reports=random.randint(0, 15),
                    is_active=True,
                    created_at=datetime.utcnow()
                )
                session.add(citizen)
                citizens.append(citizen)
            
            await session.flush()
            print(f"   ✅ Created 1 admin, {len(officials)} officials, {len(surveyors)} surveyors, {len(citizens)} citizens")
            
            # 3. Seed Sample Issues
            print("📋 Seeding sample issues...")
            
            issue_types = ["pothole", "open_manhole", "water_leakage", "broken_streetlight", 
                          "garbage_overflow", "road_damage", "drainage_block"]
            statuses = ["reported", "ai_verified", "under_review", "assigned", "in_progress", 
                       "work_completed", "verified_resolved"]
            priorities = ["critical", "high", "medium", "low"]
            
            issues_created = 0
            for i in range(50):  # Create 50 sample issues
                issue_type = random.choice(issue_types)
                status = random.choice(statuses)
                priority = random.choice(priorities)
                ward_id = random.choice(ward_ids)
                reporter = random.choice(citizens)
                assignee = random.choice(officials) if status in ["assigned", "in_progress", "work_completed", "verified_resolved"] else None
                
                created_date = datetime.utcnow() - timedelta(days=random.randint(1, 60))
                
                issue = Issue(
                    id=str(uuid.uuid4()),
                    tracking_id=f"CL-2024-{10000 + i}",
                    issue_type=issue_type,
                    status=status,
                    priority=priority,
                    latitude=BASE_LAT + random.uniform(-0.05, 0.05),
                    longitude=BASE_LNG + random.uniform(-0.05, 0.05),
                    address=f"Street {random.randint(1, 100)}, Ward Area",
                    ward_id=ward_id,
                    title=f"{issue_type.replace('_', ' ').title()} Issue #{i+1}",
                    description=f"Reported {issue_type.replace('_', ' ')} requiring attention.",
                    risk_score=random.uniform(20, 95),
                    severity_score=random.uniform(30, 100),
                    reporter_id=reporter.id,
                    assignee_id=assignee.id if assignee else None,
                    estimated_cost=random.uniform(5000, 50000) if priority in ["critical", "high"] else random.uniform(1000, 10000),
                    created_at=created_date,
                    updated_at=datetime.utcnow(),
                    ai_analysis={
                        "confidence": random.uniform(0.7, 0.99),
                        "detected_type": issue_type,
                        "severity": priority,
                        "authenticity_score": random.uniform(0.8, 1.0)
                    }
                )
                
                if status == "verified_resolved":
                    issue.resolved_at = datetime.utcnow() - timedelta(days=random.randint(0, 5))
                
                session.add(issue)
                issues_created += 1
            
            await session.flush()
            print(f"   ✅ Created {issues_created} sample issues")
            
            # Commit all changes
            await session.commit()
            print("\n✅ Database seeding completed successfully!")
            print("\n📊 Summary:")
            print(f"   - Wards: {len(WARD_DATA)}")
            print(f"   - Users: {1 + len(officials) + len(surveyors) + len(citizens)}")
            print(f"   - Issues: {issues_created}")
            print("\n🔑 Test Credentials:")
            print("   - Admin: admin@civiclens.gov / admin123")
            print("   - Official: official.north@civiclens.gov / official123")
            print("   - Surveyor: surveyor1@civiclens.gov / surveyor123")
            print("   - Citizen: citizen1@example.com / citizen123")
            
        except Exception as e:
            await session.rollback()
            print(f"❌ Seeding failed: {e}")
            raise


if __name__ == "__main__":
    asyncio.run(seed_database())
