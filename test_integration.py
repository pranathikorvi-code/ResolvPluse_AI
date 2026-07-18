import httpx
import json
import random
import sys

BASE_URL = "http://localhost:8000"

def log(msg):
    print(f"[TEST LOG] {msg}", flush=True)

def run_tests():
    # 1. Register a test user
    rand_id = random.randint(1000, 9999)
    email = f"operator_{rand_id}@resolvpulse.local"
    password = "securepass123!"
    displayName = f"Operator Test {rand_id}"

    log(f"Registering new user: {email}")
    register_payload = {
        "email": email,
        "password": password,
        "displayName": displayName
    }
    
    with httpx.Client() as client:
        r = client.post(f"{BASE_URL}/api/auth/register", json=register_payload)
        assert r.status_code == 200, f"Registration failed: {r.text}"
        res = r.json()
        token = res["token"]
        user_info = res["user"]
        assert user_info["email"] == email
        log("✅ Registration test passed.")

        # Set auth header
        headers = {"Authorization": f"Bearer {token}"}

        # 2. Retrieve initial empty dashboard state
        r = client.get(f"{BASE_URL}/api/dashboard", headers=headers)
        assert r.status_code == 200, f"Dashboard fetch failed: {r.text}"
        dash = r.json()
        assert dash["totalReports"] == 0, f"Expected 0 reports, got: {dash['totalReports']}"
        assert dash["riskScore"] == 0
        assert dash["complianceScore"] == 100
        log("✅ Dashboard initial empty state test passed.")

        # 3. Upload c:\Users\Admin\OneDrive\Desktop\MyProject\FlowZint_AI_Hackathon\sample_operational_log.txt
        log("Uploading sample operational log file...")
        with open("sample_operational_log.txt", "rb") as f:
            files = {"file": ("sample_operational_log.txt", f, "text/plain")}
            r = client.post(f"{BASE_URL}/api/upload", files=files, headers=headers)
        assert r.status_code == 200, f"File upload failed: {r.text}"
        upload_res = r.json()
        file_id = upload_res["file_id"]
        assert upload_res["filename"] == "sample_operational_log.txt"
        log(f"✅ Upload success. File ID: {file_id}")

        # 4. Trigger Analysis
        log(f"Running rule-based analysis on file_id: {file_id}")
        r = client.post(f"{BASE_URL}/api/analyze/{file_id}", headers=headers)
        assert r.status_code == 200, f"Analysis failed: {r.text}"
        analysis_res = r.json()
        report_id = analysis_res["report_id"]
        analysis = analysis_res["analysis"]
        log(f"✅ Analysis success. Report ID: {report_id}")

        # 5. Assert parsed contents mapping
        log("Asserting parsed metrics...")
        kpis = analysis["kpis"]
        log(f"KPIs Extracted -> Risk: {kpis['risk_score']}, Compliance: {kpis['compliance_score']}, Staffing: {kpis['staffing_score']}, Inventory: {kpis['inventory_score']}")
        
        # Verify matching logic
        # Check cashier / absent / uncovered triggers
        assert kpis["risk_score"] > 0
        assert kpis["compliance_score"] < 100
        assert kpis["staffing_score"] < 100
        assert kpis["inventory_score"] < 100

        # Check collections
        assert len(analysis["critical_alerts"]) > 0
        assert len(analysis["financial_risks"]) > 0
        assert len(analysis["compliance"]) > 0
        assert len(analysis["inventory"]) > 0
        assert len(analysis["staffing"]) > 0
        assert len(analysis["recommendations"]) > 0
        assert len(analysis["timeline"]) > 0

        # Validate the specific cash variance value
        cash_variance_risk = next(f for f in analysis["financial_risks"] if f["risk_type"] == "cash_variance")
        assert cash_variance_risk["amount"] == 4200.0, f"Expected 4200.0, got {cash_variance_risk['amount']}"

        # Validate staff absence
        absence_issue = next(s for s in analysis["staffing"] if s["issue_type"] == "absence")
        assert "absent" in absence_issue["description"].lower()

        # Validate overtime compliance item
        overtime_comp = next(c for c in analysis["compliance"] if "overtime" in c["notes"].lower())
        assert overtime_comp["status"] == "non_compliant"

        # Validate inventory replenishment recommendations
        bread_rec = next(r for r in analysis["recommendations"] if "bread" in r["description"].lower())
        assert bread_rec["category"] == "Inventory"

        log("✅ Analysis rule-based validations passed.")

        # 6. Retrieve dashboard state again and verify updates
        r = client.get(f"{BASE_URL}/api/dashboard", headers=headers)
        assert r.status_code == 200
        dash_after = r.json()
        assert dash_after["totalReports"] == 1
        assert dash_after["riskScore"] == kpis["risk_score"]
        assert dash_after["complianceScore"] == kpis["compliance_score"]
        log("✅ Dashboard updated state test passed.")

        log("🎉 All operational backend integration tests completed successfully!")

if __name__ == "__main__":
    try:
        run_tests()
    except Exception as e:
        print(f"❌ Integration test failed: {e}", file=sys.stderr)
        sys.exit(1)
