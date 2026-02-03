
import asyncio
import uuid
import random
import string
from datetime import datetime, timedelta
from app.core.database import engine, Base, async_session_maker
from app.models.user import User, UserRole
from app.models.ward import Ward
from app.models.issue import Issue, IssueType, IssueStatus, IssuePriority
from app.models.budget import Budget, FundDisbursement
from app.models.fund import Fund, FundStatus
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
                role="engineer",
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
        issue_titles = [
            "Pothole on main road causing accidents",
            "Open manhole cover near school",
            "Water pipeline leakage",
            "Broken streetlight",
            "Garbage overflow at collection point",
            "Road surface damage",
            "Drainage blockage causing flooding",
            "Damaged footpath tiles",
            "Traffic signal malfunction",
            "Sewage overflow",
            "Electric pole leaning dangerously",
            "Road cave-in near market",
            "Waterlogging on major junction",
            "Broken water meter",
            "Illegal dumping site",
            "Damaged road divider",
            "Non-functional hand pump",
            "Cracked bridge railing",
            "Overflowing public toilet",
            "Missing manhole cover"
        ]
        
        issues_created = []
        for i in range(25):
            ward = random.choice(wards)
            # Find the engineer for this ward
            engineer = next((e for e in engineers if e.assigned_ward_id == ward.id), None)
            
            tracking_id = f"CL-2026-{''.join(random.choices(string.ascii_uppercase + string.digits, k=6))}"
            
            # Pick status with realistic distribution
            status_choice = random.choices(
                ["reported", "ai_verified", "under_review", "assigned", "in_progress", "work_completed", "verified_resolved"],
                weights=[5, 15, 10, 20, 20, 15, 15],
                k=1
            )[0]
            
            priority_choice = random.choices(
                ["low", "medium", "high", "critical"],
                weights=[10, 30, 40, 20],
                k=1
            )[0]
            
            resolved_at = None
            if status_choice in ["work_completed", "verified_resolved"]:
                resolved_at = datetime.utcnow() - timedelta(days=random.randint(0, 3))
            
            issue = Issue(
                id=str(uuid.uuid4()),
                tracking_id=tracking_id,
                title=random.choice(issue_titles),
                description="Observed during routine check. Immediate attention required for public safety. Multiple complaints from residents.",
                issue_type=random.choice(issue_types).value,
                status=status_choice,
                priority=priority_choice,
                latitude=19.0760 + random.uniform(-0.05, 0.05),
                longitude=72.8777 + random.uniform(-0.05, 0.05),
                address=f"{random.randint(100, 999)} Ward {ward.name} Link Road",
                risk_score=random.uniform(40.0, 95.0),
                ward_id=ward.id,
                assignee_id=engineer.id if engineer else None,
                reporter_id=surveyor.id,
                estimated_cost=random.uniform(10000, 500000),
                allocated_amount=random.uniform(10000, 400000) if random.random() > 0.4 else None,
                image_urls=["https://images.unsplash.com/photo-1541625602330-2277a1cd13a1?w=800&q=80"],
                ai_analysis={
                    "confidence": round(random.uniform(0.75, 0.98), 2),
                    "technical_assessment": "Severe structural anomaly detected. Potential hazard to vehicular traffic.",
                    "detected_type": random.choice(["pothole", "drainage_block", "water_leakage"]),
                    "severity_assessment": priority_choice
                },
                created_at=datetime.utcnow() - timedelta(days=random.randint(1, 30)),
                resolved_at=resolved_at
            )
            db.add(issue)
            issues_created.append(issue)

        await db.commit()
        print(f"✅ Created {len(issues_created)} Sample Issues")
        
        print("💰 Seeding Budgets...")
        departments = ["PWD", "Sanitation", "Water", "Electrical", "Drainage"]
        categories = ["Infrastructure", "Maintenance", "Emergency", "Capital Works"]
        current_year = datetime.now().year
        
        budgets = []
        for dept in departments:
            for cat in categories:
                allocated = random.uniform(5000000, 50000000)  # 50L to 5Cr
                spent = random.uniform(allocated * 0.1, allocated * 0.6)
                reserved = random.uniform(allocated * 0.05, allocated * 0.15)
                available = allocated - spent - reserved
                
                budget = Budget(
                    id=str(uuid.uuid4()),
                    fiscal_year=str(current_year),
                    department=dept,
                    category=cat,
                    allocated_amount=allocated,
                    spent_amount=spent,
                    reserved_amount=reserved,
                    available_amount=available,
                    description=f"{dept} {cat} budget for FY {current_year}",
                    efficiency_score=random.uniform(60, 95),
                    governance_rating=random.uniform(70, 98),
                    ai_recommendations={
                        "optimize_spending": True,
                        "priority_areas": ["road_repairs", "drainage"],
                        "predicted_shortfall": random.uniform(0, 15)
                    },
                    spending_pattern={
                        "monthly_avg": spent / 12,
                        "trend": random.choice(["increasing", "stable", "decreasing"]),
                        "peak_month": random.choice(["June", "July", "August"])
                    }
                )
                db.add(budget)
                budgets.append(budget)
        
        await db.commit()
        print(f"✅ Created {len(budgets)} Budget Records")
        
        print("📋 Seeding Fund Requests...")
        funds = []
        for issue in issues_created[:10]:  # Create funds for first 10 issues
            estimated = random.uniform(10000, 500000)  # 10K to 5L
            approved = estimated * random.uniform(0.8, 1.0) if random.random() > 0.3 else None
            status = random.choice(["pending", "allocated", "escrowed", "work_verified", "released"])
            
            fund = Fund(
                id=str(uuid.uuid4()),
                fund_reference=f"FND-{current_year}-{uuid.uuid4().hex[:8].upper()}",
                issue_id=issue.id,
                estimated_amount=estimated,
                approved_amount=approved,
                released_amount=approved * random.uniform(0.5, 1.0) if approved and status == "released" else 0,
                status=status,
                contractor_name=f"{random.choice(['ABC', 'XYZ', 'PQR', 'MNO'])} Construction Co.",
                approval_notes="AI-verified cost estimate within acceptable range" if approved else None,
                created_at=datetime.utcnow() - timedelta(days=random.randint(1, 30))
            )
            db.add(fund)
            funds.append(fund)
        
        await db.commit()
        print(f"✅ Created {len(funds)} Fund Records")
        
        print("💸 Seeding Fund Disbursements...")
        disbursements = []
        for fund in funds[:7]:  # Create disbursements for first 7 funds
            budget = random.choice(budgets)
            amount = fund.approved_amount or fund.estimated_amount * 0.8
            
            disbursement = FundDisbursement(
                id=str(uuid.uuid4()),
                issue_id=fund.issue_id,
                budget_id=budget.id,
                amount=amount,
                disbursement_type=random.choice(["automatic", "manual", "emergency"]),
                status=random.choice(["pending", "approved", "disbursed"]),
                ai_cost_estimate={
                    "estimated_cost": amount,
                    "confidence": random.uniform(0.75, 0.95),
                    "breakdown": {
                        "materials": amount * 0.4,
                        "labor": amount * 0.35,
                        "equipment": amount * 0.15,
                        "overhead": amount * 0.1
                    }
                },
                ai_approval_score=random.uniform(70, 95),
                gemini_quality_score=random.uniform(75, 95),
                llama_governance_score=random.uniform(80, 98),
                notes=f"Fund disbursement for issue resolution"
            )
            db.add(disbursement)
            disbursements.append(disbursement)
        
        await db.commit()
        print(f"✅ Created {len(disbursements)} Fund Disbursement Records")

if __name__ == "__main__":
    import sys
    import os
    sys.path.append(os.getcwd())
    asyncio.run(seed_data())
