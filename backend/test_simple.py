#!/usr/bin/env python3

import sys
import os

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test individual imports to isolate the issue."""
    
    print("Testing individual imports...")
    
    try:
        print("1. Testing budget_analysis import...")
        from app.services.budget_analysis import BudgetAnalysisService
        print("   ✅ BudgetAnalysisService imported successfully")
    except Exception as e:
        print(f"   ❌ BudgetAnalysisService import failed: {e}")
        return False
    
    try:
        print("2. Testing fund_disbursement module import...")
        import app.services.fund_disbursement
        print("   ✅ fund_disbursement module imported successfully")
        
        print("3. Checking module contents...")
        contents = dir(app.services.fund_disbursement)
        print(f"   Module contents: {[c for c in contents if not c.startswith('_')]}")
        
        if 'FundDisbursementService' in contents:
            print("   ✅ FundDisbursementService found in module")
        else:
            print("   ❌ FundDisbursementService NOT found in module")
            return False
            
    except Exception as e:
        print(f"   ❌ fund_disbursement module import failed: {e}")
        return False
    
    try:
        print("4. Testing direct class import...")
        from app.services.fund_disbursement import FundDisbursementService
        print("   ✅ FundDisbursementService imported successfully")
    except Exception as e:
        print(f"   ❌ FundDisbursementService import failed: {e}")
        return False
    
    try:
        print("5. Testing class instantiation...")
        service = FundDisbursementService()
        print("   ✅ FundDisbursementService instantiated successfully")
    except Exception as e:
        print(f"   ❌ FundDisbursementService instantiation failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = test_imports()
    if success:
        print("\n🎉 All imports successful!")
        exit(0)
    else:
        print("\n❌ Import test failed!")
        exit(1)