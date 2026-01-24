"""
Minimal test version of fund disbursement service
"""

class FundDisbursementService:
    """Test class"""
    
    def __init__(self):
        self.test = True
    
    def test_method(self):
        return "test"

# Test the class
if __name__ == "__main__":
    service = FundDisbursementService()
    print(f"Test successful: {service.test_method()}")