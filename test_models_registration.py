#!/usr/bin/env python3
"""
Test Models Registration for CivicLens Backend

This script tests if the models are properly registered with SQLAlchemy Base.
"""

import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv("backend/.env")

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

def test_models_registration():
    """Test if models are properly registered with Base.metadata."""
    print("🔍 Testing CivicLens Models Registration")
    print("=" * 40)
    
    try:
        # Import Base first
        from backend.app.core.database import Base
        print(f"📊 Base imported. Initial tables: {list(Base.metadata.tables.keys())}")
        
        # Import models
        print("📥 Importing models...")
        from backend.app.models.user import User
        from backend.app.models.issue import Issue
        from backend.app.models.ward import Ward
        from backend.app.models.fund import Fund, IssueUpdate
        
        print(f"✅ Models imported. Registered tables: {list(Base.metadata.tables.keys())}")
        
        # Check each model
        models = [User, Issue, Ward, Fund, IssueUpdate]
        for model in models:
            table_name = model.__tablename__
            if table_name in Base.metadata.tables:
                print(f"   ✅ {model.__name__} -> {table_name}")
            else:
                print(f"   ❌ {model.__name__} -> {table_name} (NOT REGISTERED)")
        
        if Base.metadata.tables:
            print(f"\n🎉 SUCCESS: {len(Base.metadata.tables)} tables registered!")
            return True
        else:
            print(f"\n❌ FAILED: No tables registered with Base.metadata")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        print(f"🔧 Error type: {type(e).__name__}")
        return False

if __name__ == "__main__":
    success = test_models_registration()
    sys.exit(0 if success else 1)