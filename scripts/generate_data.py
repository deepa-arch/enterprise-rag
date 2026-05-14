#!/usr/bin/env python3
"""
Synthetic Enterprise Dataset Generator
Creates realistic PDFs, CSVs, JSONs, and policy files for RAG testing.
"""

import json
import csv
import os
import random
from datetime import datetime, timedelta
from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────
BASE = Path(__file__).parent.parent / "data"
(BASE / "pdfs").mkdir(parents=True, exist_ok=True)
(BASE / "csv").mkdir(parents=True, exist_ok=True)
(BASE / "json").mkdir(parents=True, exist_ok=True)
(BASE / "policies").mkdir(parents=True, exist_ok=True)


# ── Helpers ───────────────────────────────────────────────────────────────────
def rand_date(start_days_ago=365):
    return (datetime.now() - timedelta(days=random.randint(0, start_days_ago))).strftime("%Y-%m-%d")


# ── 1. Fake "PDF" text documents (saved as .txt for simplicity) ───────────────
TECH_REPORTS = [
    {
        "filename": "Q4_2024_Infrastructure_Report.txt",
        "title": "Q4 2024 Infrastructure Performance Report",
        "department": "IT Operations",
        "access_level": "internal",
        "content": """
QUARTERLY INFRASTRUCTURE REPORT - Q4 2024
Department: IT Operations | Prepared by: Ops Team | Date: 2024-12-31

EXECUTIVE SUMMARY
The infrastructure team successfully migrated 3 on-prem data centers to hybrid cloud,
reducing operational costs by 34% and improving uptime from 99.5% to 99.97%.

KEY METRICS
- Average CPU Utilization: 62% (target: <75%)
- Storage Used: 847 TB / 1.2 PB available
- Network Throughput: 42 Gbps peak
- Incidents (P1): 2 | MTTR: 47 minutes
- Incidents (P2): 14 | MTTR: 3.2 hours

CLOUD MIGRATION PROGRESS
Phase 1 (ERP systems): COMPLETE - migrated Jan 2024
Phase 2 (Data warehouses): COMPLETE - migrated Aug 2024
Phase 3 (Dev/Test environments): IN PROGRESS - 70% complete

RECOMMENDATIONS
1. Upgrade network switches in Building C (EOL: Q2 2025)
2. Implement auto-scaling for analytics workloads
3. Review backup retention policies - current 90-day retention exceeds compliance minimum
""",
    },
    {
        "filename": "Security_Audit_Report_2024.txt",
        "title": "Annual Security Audit Report 2024",
        "department": "Security",
        "access_level": "confidential",
        "content": """
ANNUAL SECURITY AUDIT REPORT 2024
Classification: CONFIDENTIAL | Auditor: External Security Firm | Date: 2024-11-15

SCOPE
Full penetration test and compliance review covering 847 endpoints, 12 cloud services,
and all IAM policies.

FINDINGS SUMMARY
Critical:   0 (resolved from last audit: 1)
High:       3 (resolved: 2, in-progress: 1)
Medium:     11
Low:        24

CRITICAL FINDING REMEDIATION (from 2023)
CVE-2023-44487 (HTTP/2 Rapid Reset) - PATCHED on all servers by Jan 2024

HIGH FINDINGS (current)
H-001: MFA not enforced for 12 privileged accounts in legacy AD domain
  Status: Remediation in progress, target Q1 2025
H-002: Unencrypted S3 bucket containing archived logs
  Status: Encrypted - resolved Oct 2024
H-003: SSH keys not rotated in > 365 days on 4 production servers
  Status: Key rotation policy implemented, ongoing

COMPLIANCE STATUS
- SOC 2 Type II: COMPLIANT
- ISO 27001: COMPLIANT (renewal due March 2025)
- GDPR: COMPLIANT
- PCI-DSS: NOT APPLICABLE

NEXT AUDIT: Q4 2025
""",
    },
    {
        "filename": "Employee_Handbook_2024.txt",
        "title": "Employee Handbook 2024",
        "department": "HR",
        "access_level": "public",
        "content": """
EMPLOYEE HANDBOOK 2024
Acme Corporation | Human Resources Department

WORKING HOURS
Standard hours: 9:00 AM - 6:00 PM, Monday to Friday
Flexible work: Employees may adjust start/end times by ±2 hours with manager approval
Remote work: Up to 3 days per week for eligible roles

LEAVE POLICY
Annual Leave: 18 days per year (prorated for new hires)
Sick Leave: 10 days per year (non-cumulative)
Maternity Leave: 26 weeks fully paid
Paternity Leave: 4 weeks fully paid
Bereavement: 5 days for immediate family, 2 days for extended family

COMPENSATION & BENEFITS
Salary Review: Annual, effective April 1st
Performance Bonus: Up to 20% of base salary based on individual and company performance
Health Insurance: Full family coverage, zero premium for employee
Provident Fund: 12% employer contribution

CODE OF CONDUCT
All employees must complete Ethics & Compliance training annually.
Conflicts of interest must be disclosed to HR within 30 days of arising.
Zero tolerance for harassment, discrimination, or retaliation.

IT ACCEPTABLE USE
Company devices are for business use. Personal use is permitted within reason.
Prohibited: Installing unlicensed software, accessing torrent sites, crypto mining.
""",
    },
    {
        "filename": "Product_Roadmap_2025.txt",
        "title": "Product Roadmap 2025 - Confidential",
        "department": "Product",
        "access_level": "restricted",
        "content": """
PRODUCT ROADMAP 2025
Classification: RESTRICTED - Internal Use Only
Product Management | Last Updated: 2025-01-10

Q1 2025 - FOUNDATION
[x] Launch v3.0 of customer portal (mobile-first redesign)
[ ] Integrate AI-powered search into core product
[ ] Release public API v2 with GraphQL support
[ ] Migrate 50% of customers to new billing system

Q2 2025 - GROWTH
[ ] Launch enterprise SSO integration (SAML 2.0, OIDC)
[ ] Introduce usage-based pricing tier
[ ] Beta launch: Predictive analytics dashboard
[ ] Expand to 3 new APAC markets (Singapore, Japan, Australia)

Q3 2025 - SCALE  
[ ] GA release: AI analytics module
[ ] Launch partner marketplace (20 initial integrations)
[ ] Achieve SOC 2 Type II for new AI features
[ ] 99.99% SLA for enterprise tier

Q4 2025 - INNOVATION
[ ] Research preview: Multi-modal data input
[ ] Self-serve onboarding (reduce time-to-value from 14 days to 2 days)
[ ] Launch loyalty & referral program

REVENUE TARGETS
ARR Goal: $48M (current: $31M)
Enterprise customers: 150 (current: 89)
NPS Target: 65 (current: 52)
""",
    },
]

for doc in TECH_REPORTS:
    path = BASE / "pdfs" / doc["filename"]
    with open(path, "w") as f:
        f.write(doc["content"].strip())
    # Save metadata sidecar
    meta_path = BASE / "pdfs" / (doc["filename"] + ".meta.json")
    with open(meta_path, "w") as f:
        json.dump({
            "title": doc["title"],
            "department": doc["department"],
            "access_level": doc["access_level"],
            "filename": doc["filename"],
            "source_type": "document"
        }, f, indent=2)

print("✅ Documents created")


# ── 2. CSV / SQL-style data ───────────────────────────────────────────────────
# Employees table
employees = []
names = ["Priya Sharma", "Rahul Mehta", "Ananya Iyer", "Kiran Patel", "Siddharth Rao",
         "Neha Joshi", "Arjun Nair", "Pooja Verma", "Vikram Singh", "Divya Krishnan",
         "Alice Johnson", "Bob Chen", "Carol White", "David Kim", "Eve Martinez"]
departments = ["Engineering", "Product", "Sales", "HR", "Finance", "IT Operations", "Security", "Marketing"]
roles_by_dept = {
    "Engineering": ["Software Engineer", "Senior SWE", "Tech Lead", "Engineering Manager"],
    "Product": ["Product Manager", "Senior PM", "Head of Product"],
    "Sales": ["Sales Rep", "Account Executive", "Sales Manager", "VP Sales"],
    "HR": ["HR Specialist", "HR Manager", "Recruiter"],
    "Finance": ["Analyst", "Senior Analyst", "Finance Manager", "CFO"],
    "IT Operations": ["SysAdmin", "DevOps Engineer", "IT Manager"],
    "Security": ["Security Analyst", "Security Engineer", "CISO"],
    "Marketing": ["Marketing Specialist", "Content Writer", "Marketing Manager"],
}

for i, name in enumerate(names):
    dept = random.choice(departments)
    role = random.choice(roles_by_dept[dept])
    employees.append({
        "employee_id": f"EMP{1000 + i}",
        "name": name,
        "email": name.lower().replace(" ", ".") + "@acme.com",
        "department": dept,
        "role": role,
        "location": random.choice(["Mumbai", "Bangalore", "Pune", "Delhi", "Remote"]),
        "join_date": rand_date(1500),
        "salary_band": random.choice(["L3", "L4", "L5", "L6", "L7"]),
        "manager_id": f"EMP{random.randint(1000, 1005)}" if i > 5 else None,
        "active": True,
    })

with open(BASE / "csv" / "employees.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=employees[0].keys())
    w.writeheader()
    w.writerows(employees)

# Incidents table
incidents = []
severities = ["P1", "P2", "P3", "P4"]
systems = ["ERP", "Customer Portal", "Data Warehouse", "Email Gateway", "VPN", "CI/CD Pipeline", "Authentication Service"]
statuses = ["RESOLVED", "IN PROGRESS", "OPEN", "CLOSED"]

for i in range(30):
    sev = random.choice(severities)
    created = rand_date(180)
    incidents.append({
        "incident_id": f"INC-{2024000 + i}",
        "title": f"{random.choice(systems)} {random.choice(['outage', 'degradation', 'latency spike', 'auth failure', 'disk full'])}",
        "severity": sev,
        "status": "RESOLVED" if random.random() > 0.3 else random.choice(statuses),
        "created_date": created,
        "resolved_date": rand_date(90) if random.random() > 0.3 else None,
        "assigned_to": random.choice(employees)["email"],
        "affected_system": random.choice(systems),
        "mttr_hours": round(random.uniform(0.5, 72), 1) if sev in ["P1", "P2"] else None,
    })

with open(BASE / "csv" / "incidents.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=incidents[0].keys())
    w.writeheader()
    w.writerows(incidents)

# Financial summary
quarters = []
for year in [2023, 2024]:
    for q in [1, 2, 3, 4]:
        base_rev = 6_000_000 + (year - 2023) * 2_000_000 + q * 500_000
        quarters.append({
            "period": f"Q{q} {year}",
            "revenue_usd": base_rev + random.randint(-200000, 300000),
            "expenses_usd": int(base_rev * random.uniform(0.65, 0.75)),
            "headcount": 80 + (year - 2023) * 20 + q * 3,
            "new_customers": random.randint(8, 25),
            "churn_rate_pct": round(random.uniform(1.5, 4.0), 2),
            "nps": random.randint(42, 65),
        })

with open(BASE / "csv" / "financials.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=quarters[0].keys())
    w.writeheader()
    w.writerows(quarters)

print("✅ CSV data created")


# ── 3. JSON logs & audit trails ───────────────────────────────────────────────
audit_logs = []
actions = ["LOGIN", "LOGOUT", "FILE_ACCESS", "QUERY", "EXPORT", "PERMISSION_CHANGE", "FAILED_LOGIN"]
for i in range(50):
    emp = random.choice(employees)
    action = random.choice(actions)
    audit_logs.append({
        "log_id": f"LOG-{100000 + i}",
        "timestamp": (datetime.now() - timedelta(minutes=random.randint(0, 43200))).isoformat(),
        "user_id": emp["employee_id"],
        "user_email": emp["email"],
        "action": action,
        "resource": random.choice(["HR_DOCS", "FINANCE_REPORTS", "SECURITY_AUDIT", "PRODUCT_ROADMAP", "EMPLOYEE_DATA"]),
        "ip_address": f"10.{random.randint(0,5)}.{random.randint(1,254)}.{random.randint(1,254)}",
        "success": action != "FAILED_LOGIN",
        "details": f"User performed {action.lower()} on enterprise system",
    })

with open(BASE / "json" / "audit_logs.json", "w") as f:
    json.dump(audit_logs, f, indent=2)

# System alerts
alerts = []
alert_types = ["CPU_HIGH", "DISK_FULL", "MEM_PRESSURE", "LATENCY_SPIKE", "ERROR_RATE_HIGH", "CERT_EXPIRING"]
for i in range(20):
    alerts.append({
        "alert_id": f"ALT-{5000 + i}",
        "timestamp": (datetime.now() - timedelta(hours=random.randint(0, 720))).isoformat(),
        "type": random.choice(alert_types),
        "severity": random.choice(["critical", "warning", "info"]),
        "host": f"server-{random.choice(['prod', 'staging'])}-{random.randint(1,20):02d}",
        "metric_value": round(random.uniform(70, 99), 1),
        "threshold": 85.0,
        "acknowledged": random.random() > 0.4,
        "resolved": random.random() > 0.3,
    })

with open(BASE / "json" / "system_alerts.json", "w") as f:
    json.dump(alerts, f, indent=2)

print("✅ JSON logs created")


# ── 4. Metadata & access policies ─────────────────────────────────────────────
access_policies = {
    "version": "1.0",
    "last_updated": datetime.now().isoformat(),
    "data_sources": {
        "HR_DOCS": {
            "allowed_roles": ["hr_admin", "hr_viewer", "executive"],
            "description": "Employee records, handbook, org charts",
            "sensitivity": "confidential"
        },
        "FINANCE_REPORTS": {
            "allowed_roles": ["finance_team", "executive", "auditor"],
            "description": "P&L statements, budgets, forecasts",
            "sensitivity": "restricted"
        },
        "SECURITY_AUDIT": {
            "allowed_roles": ["security_team", "executive", "auditor"],
            "description": "Penetration test results, vulnerability reports",
            "sensitivity": "confidential"
        },
        "PRODUCT_ROADMAP": {
            "allowed_roles": ["product_team", "engineering", "executive"],
            "description": "Product plans, feature specs, release timelines",
            "sensitivity": "restricted"
        },
        "EMPLOYEE_DATA": {
            "allowed_roles": ["hr_admin", "executive"],
            "description": "Salary data, performance reviews, disciplinary records",
            "sensitivity": "highly_confidential"
        },
        "OPERATIONAL_DATA": {
            "allowed_roles": ["it_ops", "engineering", "security_team", "executive"],
            "description": "Infrastructure metrics, incidents, system alerts",
            "sensitivity": "internal"
        },
        "PUBLIC_DOCS": {
            "allowed_roles": ["*"],
            "description": "Employee handbook, public policies, onboarding docs",
            "sensitivity": "public"
        },
    }
}

with open(BASE / "policies" / "access_policies.json", "w") as f:
    json.dump(access_policies, f, indent=2)


# ── 5. User-role mappings ──────────────────────────────────────────────────────
user_roles = {
    "users": {
        "alice.johnson@acme.com": {
            "name": "Alice Johnson",
            "roles": ["executive", "finance_team"],
            "department": "Finance",
        },
        "bob.chen@acme.com": {
            "name": "Bob Chen",
            "roles": ["engineering", "it_ops"],
            "department": "Engineering",
        },
        "carol.white@acme.com": {
            "name": "Carol White",
            "roles": ["hr_admin", "hr_viewer"],
            "department": "HR",
        },
        "david.kim@acme.com": {
            "name": "David Kim",
            "roles": ["security_team", "auditor"],
            "department": "Security",
        },
        "eve.martinez@acme.com": {
            "name": "Eve Martinez",
            "roles": ["product_team"],
            "department": "Product",
        },
        "demo.user@acme.com": {
            "name": "Demo User",
            "roles": ["*"],  # admin - sees everything
            "department": "IT",
        }
    }
}

with open(BASE / "policies" / "user_roles.json", "w") as f:
    json.dump(user_roles, f, indent=2)

print("✅ Policies and user-role mappings created")
print("\n🎉 All synthetic enterprise datasets generated successfully!")
print(f"   Location: {BASE.resolve()}")
