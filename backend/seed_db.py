
import asyncio
import uuid
import random
import string
from datetime import datetime, timedelta
from app.core.database import engine, Base, async_session_maker
from app.models.user import User, UserRole
from app.models.ward import Ward
from app.models.issue import Issue, IssueType, IssueStatus, IssuePriority
from app.core.security import get_password_hash

async def seed_data():
    print("🧹 Cleaning database...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_maker() as db:
        print("🏙️ Parsing Municipal KML for Wards...")
        kml_path = "app/data/mumbai_wards.kml"
        import xml.etree.ElementTree as ET
        
        wards = []
        try:
            tree = ET.parse(kml_path)
            root = tree.getroot()
            ns = {'kml': 'http://www.opengis.net/kml/2.2'}
            
            for placemark in root.findall('.//kml:Placemark', ns):
                name_node = placemark.find('kml:name', ns)
                if name_node is None: continue
                ward_name = name_node.text.strip()
                
                # Extract OBJECTID as ward number
                obj_id = "0"
                schema_data = placemark.find('.//kml:SchemaData', ns)
                if schema_data is not None:
                    for simple_data in schema_data.findall('kml:SimpleData', ns):
                        if simple_data.get('name') == 'OBJECTID':
                            obj_id = simple_data.text.strip()
                
                ward_code = f"W{int(obj_id):03d}"
                
                # Check if already added (KML sometimes has duplicates)
                if any(w.code == ward_code for w in wards): continue

                ward = Ward(
                    id=str(uuid.uuid4()),
                    code=ward_code,
                    name=ward_name,
                    zone="Mumbai Central" if int(obj_id) < 10 else "Mumbai Suburban",
                    city="Mumbai",
                    state="Maharashtra",
                    population=random.randint(200000, 800000),
                    area_sq_km=random.uniform(10.0, 40.0),
                    current_risk_score=random.uniform(20.0, 75.0),
                    total_issues=random.randint(50, 200),
                    pending_issues=random.randint(10, 40),
                    resolved_issues=random.randint(100, 500),
                    critical_issues=random.randint(5, 20),
                    predictions={
                        "monsoon_risk": random.randint(30, 95),
                        "infrastructure_degradation": random.randint(20, 80),
                        "predicted_issues_next_month": random.randint(15, 60)
                    }
                )
                db.add(ward)
                wards.append(ward)
                print(f"   + Prepared Ward {ward.name} ({ward.code})")
        except Exception as e:
            print(f"❌ KML Parse Error: {e}")
            # Fallback to some basic data if KML fails
            return

        await db.commit()
        print(f"✅ Successfully Seeded {len(wards)} Wards from KML")

        print("👥 Seeding Users (Engineers and Surveyors)...")
        # 1. Global Surveyor
        surveyor = User(
            id=str(uuid.uuid4()),
            email="surveyor@civiclens.com",
            password_hash=get_password_hash("demo123"),
            name="Field Surveyor Alpha",
            role="surveyor",
            trust_score=88.5
        )
        db.add(surveyor)

        # 2. Ward Engineers
        engineers = []
        for ward in wards:
            engineer = User(
                id=str(uuid.uuid4()),
                email=f"engineer.{ward.code.lower()}@civiclens.com",
                password_hash=get_password_hash("demo123"),
                name=f"Engineer {ward.name}",
                role="official",
                assigned_ward_id=ward.id,
                is_active=True
            )
            db.add(engineer)
            engineers.append(engineer)
            print(f"   - Created Engineer for {ward.name}: engineer.{ward.code.lower()}@civiclens.com")

        # 3. Admin
        admin = User(
            email="admin@civiclens.com",
            password_hash=get_password_hash("demo123"),
            name="System Admin",
            role="admin"
        )
        db.add(admin)

        await db.commit()
        print("✅ Created Users")

        print("🚧 Seeding Sample Issues...")
        issue_types = list(IssueType)
        
        for i in range(12):
            ward = random.choice(wards)
            # Find the engineer for this ward
            engineer = next((e for e in engineers if e.assigned_ward_id == ward.id), None)
            
            tracking_id = f"CL-2026-{''.join(random.choices(string.ascii_uppercase + string.digits, k=6))}"
            
            issue = Issue(
                id=str(uuid.uuid4()),
                tracking_id=tracking_id,
                title=f"Repair needed for {random.choice(['Main Road', 'Pipeline', 'Drainage'])}",
                description="Observed during routine check. Immediate attention required for public safety.",
                issue_type=random.choice(issue_types).value,
                status=random.choice(["ai_verified", "assigned", "work_completed"]),
                priority=random.choice(["high", "critical", "medium"]),
                latitude=19.0760 + random.uniform(-0.01, 0.01),
                longitude=72.8777 + random.uniform(-0.01, 0.01),
                address=f"{random.randint(100, 999)} Ward {ward.name} Link Road",
                risk_score=random.uniform(40.0, 95.0),
                ward_id=ward.id,
                assignee_id=engineer.id if engineer else None,
                reporter_id=surveyor.id,
                image_urls=["https://images.unsplash.com/photo-1541625602330-2277a1cd13a1?w=800&q=80"],
                ai_analysis={
                    "confidence": 0.89,
                    "technical_assessment": "Severe structural anomaly detected. Potential hazard to vehicular traffic.",
                    "detected_type": "pothole",
                    "severity_assessment": "critical"
                },
                created_at=datetime.utcnow() - timedelta(days=random.randint(1, 5))
            )
            db.add(issue)

        await db.commit()
        print("✅ Created 12 Sample Issues")

if __name__ == "__main__":
    import sys
    import os
    sys.path.append(os.getcwd())
    asyncio.run(seed_data())
