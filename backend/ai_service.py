"""
ai_service.py — Pluggable AI analysis service.

Interface contract (any implementation must satisfy):
    analyze(text: str) -> dict   # returns full analysis JSON

Current implementation: MockAIService (Rule-based keyword signal matching)
   - Parses the actual uploaded text using exact keyword / phrase matching
   - Produces document-aware, contextually relevant responses
   - Zero synthetic alerts unless matching criteria specified
"""

import re
import uuid
from datetime import datetime, timedelta

def _uid():
    return str(uuid.uuid4())[:8]

class MockAIService:
    """
    Text-aware rule-based AI service.
    Parses documents using exact keyword filters to construct alerts and metric indicators.
    """

    def analyze(self, text: str) -> dict:
        lower_text = text.lower()
        
        # Split text into sentences for localized analysis
        raw_sentences = re.split(r'[.!?\n]', text)
        sentences = [s.strip() for s in raw_sentences if len(s.strip()) > 3]
        
        alerts = []
        financial_risks = []
        compliance = []
        inventory = []
        staffing = []
        recommendations = []
        timeline = []
        
        # Ideal/default scores when all operations are running perfectly
        risk_score = 0
        compliance_score = 100
        staffing_score = 100
        inventory_score = 100
        
        def parse_amount(s):
            match = re.search(r'(?:₹|Rs\.?|INR|\b)\s*([\d,]+(?:\.\d{1,2})?)', s, re.I)
            if match:
                try:
                    return float(match.group(1).replace(',', ''))
                except ValueError:
                    pass
            return 0.0

        def parse_item_name(s):
            for word in ["tomatoes", "bread", "milk", "oil", "produce", "packaging", "water"]:
                if word in s.lower():
                    return word.title()
            return "Store SKU"
            
        matched_keywords = set()

        for sentence in sentences:
            s_lower = sentence.lower()
            
            # 1. cash shortage
            if "cash shortage" in s_lower:
                matched_keywords.add("cash shortage")
                amt = parse_amount(sentence) or 1500.0
                alerts.append({
                    "id": _uid(),
                    "title": "Financial Alert: Cash Shortage",
                    "description": sentence,
                    "severity": "critical" if amt > 1000 else "high",
                    "category": "Financial",
                    "status": "open"
                })
                financial_risks.append({
                    "id": _uid(),
                    "title": "Cash Shortage Incident",
                    "description": sentence,
                    "amount": amt,
                    "currency": "INR",
                    "risk_type": "cash_variance",
                    "severity": "critical" if amt > 1000 else "high",
                    "impact": "Direct operational cash leakage at registers."
                })
                recommendations.append({
                    "id": _uid(),
                    "title": "Reconcile Shortage",
                    "description": "Perform cash drawer reconciliation immediately. Audit transaction logs.",
                    "priority": "immediate",
                    "estimated_impact": f"Reconcile missing ₹{amt}",
                    "responsible_team": "Finance & Security",
                    "estimated_time": "1 hour",
                    "category": "Financial"
                })
                risk_score += 20
                compliance_score -= 10
            
            # 2. cash variance
            if "cash variance" in s_lower:
                matched_keywords.add("cash variance")
                amt = parse_amount(sentence) or 4200.0
                alerts.append({
                    "id": _uid(),
                    "title": "Financial Alert: Cash Variance",
                    "description": sentence,
                    "severity": "high",
                    "category": "Financial",
                    "status": "open"
                })
                financial_risks.append({
                    "id": _uid(),
                    "title": "Reconciliation Cash Variance",
                    "description": sentence,
                    "amount": amt,
                    "currency": "INR",
                    "risk_type": "cash_variance",
                    "severity": "high",
                    "impact": "End-of-day register audit discrepancy."
                })
                recommendations.append({
                    "id": _uid(),
                    "title": "Audit Cash Register",
                    "description": "Suspend register, review transaction logs and cross-match with cash drops.",
                    "priority": "immediate",
                    "estimated_impact": f"Identify root cause of ₹{amt} variance",
                    "responsible_team": "Finance",
                    "estimated_time": "2 hours",
                    "category": "Financial"
                })
                risk_score += 15
                compliance_score -= 5
                
            # 3. inventory low
            if "inventory low" in s_lower:
                matched_keywords.add("inventory low")
                item = parse_item_name(sentence)
                alerts.append({
                    "id": _uid(),
                    "title": "Inventory Warning: Low Stock",
                    "description": sentence,
                    "severity": "medium",
                    "category": "Inventory",
                    "status": "open"
                })
                inventory.append({
                    "id": _uid(),
                    "item_name": item,
                    "category": "Produce" if item in ["Tomatoes", "Produce"] else "Grocery",
                    "current_stock": 10,
                    "required_stock": 100,
                    "unit": "kg" if item == "Tomatoes" else "units",
                    "status": "low",
                    "action_required": "Prepare replenishment order."
                })
                recommendations.append({
                    "id": _uid(),
                    "title": "Replenish Low Inventory",
                    "description": f"Standard reorder of {item} is required to replenish stock levels.",
                    "priority": "today",
                    "estimated_impact": "Avoid potential stockout and sales interruption",
                    "responsible_team": "Procurement",
                    "estimated_time": "1 hour",
                    "category": "Inventory"
                })
                risk_score += 5
                inventory_score -= 15
                
            # 4. out of stock
            if "out of stock" in s_lower:
                matched_keywords.add("out of stock")
                item = parse_item_name(sentence)
                alerts.append({
                    "id": _uid(),
                    "title": "Stockout Alert: Out of Stock",
                    "description": sentence,
                    "severity": "critical",
                    "category": "Inventory",
                    "status": "open"
                })
                inventory.append({
                    "id": _uid(),
                    "item_name": item,
                    "category": "Produce" if item in ["Tomatoes", "Produce"] else "Grocery",
                    "current_stock": 0,
                    "required_stock": 100,
                    "unit": "kg" if item == "Tomatoes" else "units",
                    "status": "critical",
                    "action_required": "Emergency reorder required."
                })
                recommendations.append({
                    "id": _uid(),
                    "title": "Emergency Stock Reorder",
                    "description": f"Place emergency purchase order for {item} to end current store stockout.",
                    "priority": "immediate",
                    "estimated_impact": "End stockout, satisfy customer foot traffic requests",
                    "responsible_team": "Procurement",
                    "estimated_time": "30 minutes",
                    "category": "Inventory"
                })
                risk_score += 25
                inventory_score -= 35
                
            # 5. employee absent
            if "employee absent" in s_lower:
                matched_keywords.add("employee absent")
                alerts.append({
                    "id": _uid(),
                    "title": "Staffing Issue: Employee Absent",
                    "description": sentence,
                    "severity": "high",
                    "category": "Staffing",
                    "status": "open"
                })
                staffing.append({
                    "id": _uid(),
                    "role": "Floor Associate",
                    "department": "Operations",
                    "issue_type": "absence",
                    "description": sentence,
                    "severity": "high",
                    "affected_count": 1
                })
                recommendations.append({
                    "id": _uid(),
                    "title": "Manage Employee Absence",
                    "description": "Adjust shift roles and roster on-call associates to cover absence.",
                    "priority": "today",
                    "estimated_impact": "Maintain planned floor coverage",
                    "responsible_team": "HR & Store Manager",
                    "estimated_time": "45 minutes",
                    "category": "Staffing"
                })
                risk_score += 15
                staffing_score -= 20
                
            # 6. shift uncovered
            if "shift uncovered" in s_lower:
                matched_keywords.add("shift uncovered")
                alerts.append({
                    "id": _uid(),
                    "title": "Critical Staffing Alert: Shift Uncovered",
                    "description": sentence,
                    "severity": "critical",
                    "category": "Staffing",
                    "status": "open"
                })
                staffing.append({
                    "id": _uid(),
                    "role": "Cashier / Associate",
                    "department": "Operations",
                    "issue_type": "shortage",
                    "description": sentence,
                    "severity": "critical",
                    "affected_count": 2
                })
                recommendations.append({
                    "id": _uid(),
                    "title": "Cover Uncovered Shifts",
                    "description": "Activate backup register roster and float supervisor level staff to floor tasks.",
                    "priority": "immediate",
                    "estimated_impact": "Prevent customer flow bottlenecks at checkouts",
                    "responsible_team": "Store Manager",
                    "estimated_time": "30 minutes",
                    "category": "Staffing"
                })
                risk_score += 20
                staffing_score -= 30
                
            # 7. slip and fall
            if "slip and fall" in s_lower:
                matched_keywords.add("slip and fall")
                alerts.append({
                    "id": _uid(),
                    "title": "Safety Incident: Slip and Fall",
                    "description": sentence,
                    "severity": "critical",
                    "category": "Safety",
                    "status": "open"
                })
                recommendations.append({
                    "id": _uid(),
                    "title": "Investigate Slip and Fall",
                    "description": "Log injury report, check CCTV for floor hazard warnings, and inspect area.",
                    "priority": "immediate",
                    "estimated_impact": "Document liability, ensure safety hazards are cleared",
                    "responsible_team": "Operations & Facilities",
                    "estimated_time": "1 hour",
                    "category": "Safety"
                })
                risk_score += 30
                compliance_score -= 25
                
            # 8. customer complaint
            if "customer complaint" in s_lower:
                matched_keywords.add("customer complaint")
                alerts.append({
                    "id": _uid(),
                    "title": "Customer Issue: Customer Complaint",
                    "description": sentence,
                    "severity": "medium",
                    "category": "Customer",
                    "status": "open"
                })
                recommendations.append({
                    "id": _uid(),
                    "title": "Resolve Customer Complaint",
                    "description": "Follow up with customer, review transaction delay, and verify cashier response.",
                    "priority": "this_week",
                    "estimated_impact": "Improve customer satisfaction and NPS score",
                    "responsible_team": "Store Manager",
                    "estimated_time": "2 hours",
                    "category": "Customer"
                })
                risk_score += 10
                
            # 9. delivery delayed
            if "delivery delayed" in s_lower:
                matched_keywords.add("delivery delayed")
                alerts.append({
                    "id": _uid(),
                    "title": "Supply Chain Alert: Delivery Delayed",
                    "description": sentence,
                    "severity": "medium",
                    "category": "Supply Chain",
                    "status": "open"
                })
                recommendations.append({
                    "id": _uid(),
                    "title": "Follow up on Delayed Delivery",
                    "description": "Contact logistics supervisor to get updated ETA and inform stocking teams.",
                    "priority": "this_week",
                    "estimated_impact": "Adjust stocking schedules to accommodate late delivery shift",
                    "responsible_team": "Procurement / Logistics",
                    "estimated_time": "1 hour",
                    "category": "Supply Chain"
                })
                risk_score += 10
                inventory_score -= 10
                
            # 10. overtime
            if "overtime" in s_lower:
                matched_keywords.add("overtime")
                alerts.append({
                    "id": _uid(),
                    "title": "Compliance Warning: Overtime Limit Breach",
                    "description": sentence,
                    "severity": "high",
                    "category": "Compliance",
                    "status": "open"
                })
                compliance.append({
                    "id": _uid(),
                    "regulation": "Labour Act Regulations",
                    "description": "Maximum weekly working hour cap rules",
                    "status": "non_compliant",
                    "priority": "high",
                    "notes": sentence,
                    "due_date": (datetime.utcnow() + timedelta(days=2)).strftime("%Y-%m-%d")
                })
                recommendations.append({
                    "id": _uid(),
                    "title": "Track Overtime Limits",
                    "description": "Review timesheets, adjust schedules to prevent staff exceeding the 48-hour week cap.",
                    "priority": "this_week",
                    "estimated_impact": "Maintain compliance, avoid labor penalties",
                    "responsible_team": "HR & Admin",
                    "estimated_time": "2 days",
                    "category": "Compliance"
                })
                risk_score += 15
                compliance_score -= 20

        # Adjust scores to keep them bounded
        risk_score = min(max(risk_score, 0), 100)
        compliance_score = min(max(compliance_score, 0), 100)
        staffing_score = min(max(staffing_score, 0), 100)
        inventory_score = min(max(inventory_score, 0), 100)

        # Build timeline dynamically from alerts
        for idx, alert in enumerate(alerts):
            event_hour = 9 + idx * 2
            timeline.append({
                "id": _uid(),
                "timestamp": f"{datetime.utcnow().strftime('%Y-%m-%dT')}{event_hour:02d}:30:00Z",
                "event": alert["title"],
                "category": alert["category"],
                "severity": alert["severity"],
                "details": alert["description"]
            })

        # Generate Executive Summary based on matched keywords
        if not matched_keywords:
            summary = "No operational issues detected. All systems operating within normal parameters."
        else:
            summary = f"Document analysis identifies {len(alerts)} active operational event{'s' if len(alerts) != 1 else ''} across the store. "
            summaries = []
            if "cash shortage" in matched_keywords or "cash variance" in matched_keywords:
                summaries.append("reconciliation issues at checkout registers")
            if "inventory low" in matched_keywords or "out of stock" in matched_keywords:
                summaries.append("inventory shortages in replenishment queues")
            if "employee absent" in matched_keywords or "shift uncovered" in matched_keywords:
                summaries.append("unplanned shift coverage gaps")
            if "slip and fall" in matched_keywords:
                summaries.append("a safety or physical liability incident")
            if "overtime" in matched_keywords:
                summaries.append("compliance working hours limits threshold risk")
            if "customer complaint" in matched_keywords:
                summaries.append("customer queue or checkout delays")
            if "delivery delayed" in matched_keywords:
                summaries.append("supply chain delivery schedule lateness")
            
            summary += "Issues include " + ", ".join(summaries) + ". "
            summary += f"Urgent action is recommended to resolve the priority alert{'s' if len(alerts) != 1 else ''}."

        kpis = {
            "risk_score": risk_score,
            "compliance_score": compliance_score,
            "staffing_score": staffing_score,
            "inventory_score": inventory_score,
        }

        return {
            "executive_summary": summary,
            "critical_alerts": alerts,
            "financial_risks": financial_risks,
            "compliance": compliance,
            "inventory": inventory,
            "staffing": staffing,
            "timeline": timeline,
            "recommendations": recommendations,
            "kpis": kpis,
        }

def get_ai_service():
    return MockAIService()

ai_service = get_ai_service()
