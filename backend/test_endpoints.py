import httpx
import sys

URL = "http://localhost:8000"

def run_tests():
    print("=== Testing FastAPI Local Backend ===")
    
    # 1. Health check
    print("\n1. GET / (Health Check)")
    r = httpx.get(f"{URL}/")
    print(r.status_code, r.json())
    
    # 2. Login with demo user
    print("\n2. POST /api/auth/login (Demo User)")
    r = httpx.post(f"{URL}/api/auth/login", json={
        "email": "demo@resolvpulse.ai",
        "password": "Demo@123"
    })
    print(r.status_code)
    login_data = r.json()
    token = login_data.get("token")
    print("Token returned:", token is not None)
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # 3. Fetch profile
    print("\n3. GET /api/auth/me")
    r = httpx.get(f"{URL}/api/auth/me", headers=headers)
    print(r.status_code, r.json())
    
    # 4. Fetch dashboard stats
    print("\n4. GET /api/dashboard")
    r = httpx.get(f"{URL}/api/dashboard", headers=headers)
    print(r.status_code, r.json())
    
    # 5. Analyze mock text
    print("\n5. POST /api/analyze")
    sample_text = """
    DAILY INCIDENT REPORT - REGION 4 - STORE 12
    Date: 2026-07-16
    Time of Incident: 17:30
    Reported by: Supervisor Ramesh Kumar
    
    SECTION 1: STAFFING OUTAGE
    Floor associate Satish Patel was absent due to unplanned sick leave. No replacement cover was scheduled.
    This caused operations to run short-staffed during the evening peak hour.
    
    SECTION 2: CASH DESK DISCREPANCY
    At EOD, Register #3 operated by Cashier Satish Patel showed a total cash discrepancy.
    Expected cash: Rs. 14,500. Actual cash in drawer: Rs. 12,200.
    A cash variance of Rs. 2,300 is logged. Audit of Transaction logs shows irregular return voids.
    
    SECTION 3: OUT OF STOCK
    Tomatoes: 0 units. Stock depleted at 14:00. Emergency reorder is pending.
    Milk (1L): 4 units remaining. Below threshold risk of stockout.
    
    SECTION 4: REGULATORY breach
    Fire safety inspection notes that the emergency fire exit path in Aisle 4 was blocked with delivery cartons.
    This is a critical FSSAI and municipality regulation breach. Clear immediate path is required.
    """
    r = httpx.post(f"{URL}/api/analyze", headers=headers, json={"text": sample_text})
    print(r.status_code)
    analysis_data = r.json()
    print("Executive Summary:", analysis_data.get("analysis", {}).get("executive_summary"))
    print("Number of Alerts:", len(analysis_data.get("analysis", {}).get("critical_alerts", [])))
    print("Financial Risks:", analysis_data.get("analysis", {}).get("financial_risks", []))
    print("KPIs:", analysis_data.get("analysis", {}).get("kpis", {}))
    
    # 6. Fetch dashboard stats again (should have 1 report!)
    print("\n6. GET /api/dashboard (Updated)")
    r = httpx.get(f"{URL}/api/dashboard", headers=headers)
    print(r.status_code, r.json())

    # 7. List reports
    print("\n7. GET /api/reports")
    r = httpx.get(f"{URL}/api/reports", headers=headers)
    print(r.status_code, r.json())

if __name__ == "__main__":
    try:
        run_tests()
    except Exception as e:
        print("API test failed:", e)
        sys.exit(1)
