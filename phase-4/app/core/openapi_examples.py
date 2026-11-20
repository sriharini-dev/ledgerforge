from typing import Any, Dict
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

ENDPOINT_REAL_EXAMPLES: Dict[str, Dict[str, Dict[str, Any]]] = {
    "/health": {
        "get": {
            "summary": "System Health & Database Connectivity Check",
            "response": {
                "status": "ok",
                "health": "healthy",
                "database": "connected",
                "timestamp": "2026-11-20T10:00:00Z",
                "version": "1.0.0-rc1",
            },
        }
    },
    "/ui": {
        "get": {
            "summary": "Web Management Portal UI",
            "response": "<html><body><h1>LedgerForge Cloud Portal</h1></body></html>",
        }
    },
    "/": {
        "get": {
            "summary": "API Service Root Information",
            "response": {
                "name": "LedgerForge API",
                "status": "online",
                "docs": "/docs",
                "version": "1.0.0-rc1",
            },
        }
    },
    "/api/v1/auth/login": {
        "post": {
            "summary": "Authenticate User and Issue JWT Bearer Token",
            "request": {
                "email": "admin@ledgerforge.io",
                "password": "AdminSecurePassword@123",
            },
            "response": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "expires_in": 86400,
                "role": "ADMIN",
                "user_id": "USR-ADMIN-01",
            },
        }
    },
    "/api/v1/departments": {
        "get": {
            "summary": "List All Corporate Departments",
            "response": {
                "count": 6,
                "departments": [
                    {"department_id": "D00", "department_name": "Executive Management"},
                    {"department_id": "D01", "department_name": "Engineering & Technology"},
                    {"department_id": "D02", "department_name": "Product & Design"},
                    {"department_id": "D03", "department_name": "Finance & Accounting"},
                    {"department_id": "D04", "department_name": "People Operations (HR)"},
                    {"department_id": "D05", "department_name": "Sales & Marketing"},
                ],
            },
        }
    },
    "/api/v1/employees": {
        "get": {
            "summary": "List Paginated Workforce Directory",
            "response": {
                "total": 745,
                "page": 1,
                "size": 10,
                "employees": [
                    {
                        "employee_id": "EMP-001",
                        "first_name": "Aarav",
                        "last_name": "Sharma",
                        "full_name": "Aarav Sharma",
                        "work_email": "aarav.sharma@ledgerforge.io",
                        "department_id": "D01",
                        "role_id": "R01",
                        "employment_status": "Active",
                        "employment_type": "Permanent",
                        "work_mode": "Hybrid",
                        "hire_date": "2023-04-01",
                    }
                ],
            },
        },
        "post": {
            "summary": "Onboard a New Employee",
            "request": {
                "first_name": "Priya",
                "last_name": "Nair",
                "work_email": "priya.nair@ledgerforge.io",
                "gender": "Female",
                "date_of_birth": "1994-08-15",
                "hire_date": "2025-01-15",
                "employment_status": "Active",
                "employment_type": "Permanent",
                "department_id": "D01",
                "role_id": "R02",
                "work_location": "Bengaluru",
                "work_mode": "Hybrid",
                "pf_applicable": "Y",
                "esi_applicable": "N",
            },
            "response": {
                "employee_id": "EMP-746",
                "full_name": "Priya Nair",
                "work_email": "priya.nair@ledgerforge.io",
                "status": "CREATED",
                "created_at": "2025-01-15T09:30:00Z",
            },
        },
    },
    "/api/v1/employees/{employee_id}": {
        "get": {
            "summary": "Fetch Comprehensive Employee Record",
            "response": {
                "employee_id": "EMP-001",
                "full_name": "Aarav Sharma",
                "work_email": "aarav.sharma@ledgerforge.io",
                "department_id": "D01",
                "role_id": "R01",
                "manager_id": "EMP-000",
                "employment_status": "Active",
                "hire_date": "2023-04-01",
                "prior_experience_years": 8.5,
                "work_location": "Bengaluru",
                "pf_applicable": "Y",
                "esi_applicable": "N",
            },
        },
        "patch": {
            "summary": "Update Employee Demographics or Status",
            "request": {
                "work_mode": "Remote",
                "work_location": "Pune",
                "notice_period_days": 60,
            },
            "response": {
                "employee_id": "EMP-001",
                "work_mode": "Remote",
                "work_location": "Pune",
                "notice_period_days": 60,
                "updated_at": "2026-11-20T10:00:00Z",
            },
        },
        "delete": {
            "summary": "Soft Delete / Terminate Employee",
            "response": {
                "employee_id": "EMP-001",
                "status": "Terminated",
                "exit_date": "2026-11-20",
                "message": "Employee record successfully soft-deleted.",
            },
        },
    },
    "/api/v1/employees/{employee_id}/team": {
        "get": {
            "summary": "List Manager Direct Reports",
            "response": {
                "manager_id": "EMP-001",
                "team_count": 3,
                "direct_reports": [
                    {"employee_id": "EMP-012", "full_name": "Kavita Rao", "role_id": "R03"},
                    {"employee_id": "EMP-015", "full_name": "Rahul Verma", "role_id": "R04"},
                    {"employee_id": "EMP-021", "full_name": "Siddharth Sen", "role_id": "R04"},
                ],
            },
        }
    },
    "/api/v1/employees/{employee_id}/salary/current": {
        "get": {
            "summary": "Fetch Current Fixed CTC Salary Structure",
            "response": {
                "employee_id": "EMP-001",
                "effective_from": "2024-04-01",
                "monthly_fixed_gross": 125000.00,
                "basic": 62500.00,
                "hra": 31250.00,
                "conveyance": 1600.00,
                "medical": 1250.00,
                "special_allowance": 28400.00,
                "annual_ctc": 1500000.00,
            },
        }
    },
    "/api/v1/employees/{employee_id}/salary/history": {
        "get": {
            "summary": "Fetch Historical Compensation Revisions",
            "response": {
                "employee_id": "EMP-001",
                "revisions": [
                    {
                        "revision_id": "REV-2024-01",
                        "effective_date": "2024-04-01",
                        "previous_gross": 105000.00,
                        "revised_gross": 125000.00,
                        "percentage_hike": 19.05,
                        "revision_type": "ANNUAL_APPRAISAL",
                    }
                ],
            },
        }
    },
    "/api/v1/employees/{employee_id}/salary/revise": {
        "post": {
            "summary": "Submit Compensation Revision",
            "request": {
                "revised_monthly_gross": 140000.00,
                "effective_date": "2025-04-01",
                "revision_type": "MERIT_INCREASE",
                "reason": "Outstanding annual performance and team leadership",
            },
            "response": {
                "employee_id": "EMP-001",
                "status": "APPROVED",
                "new_monthly_gross": 140000.00,
                "effective_date": "2025-04-01",
            },
        }
    },
    "/api/v1/employees/{employee_id}/attendance/records": {
        "get": {
            "summary": "Fetch Daily Check-in Attendance Logs",
            "response": {
                "employee_id": "EMP-001",
                "month": "2025-04",
                "records": [
                    {"date": "2025-04-01", "check_in": "09:05:00", "check_out": "18:15:00", "status": "PRESENT", "hours_worked": 8.5},
                    {"date": "2025-04-02", "check_in": "09:00:00", "check_out": "18:00:00", "status": "PRESENT", "hours_worked": 8.0},
                ],
            },
        }
    },
    "/api/v1/employees/{employee_id}/attendance/summary": {
        "get": {
            "summary": "Monthly Attendance Aggregate Metrics",
            "response": {
                "employee_id": "EMP-001",
                "month": "2025-04",
                "calendar_days": 30,
                "payable_days": 30.0,
                "days_present": 22,
                "paid_leaves": 0,
                "lop_days": 0.0,
                "overtime_hours": 4.5,
            },
        }
    },
    "/api/v1/employees/{employee_id}/leave-balance": {
        "get": {
            "summary": "Leave Balances Ledger for Fiscal Year",
            "response": {
                "employee_id": "EMP-001",
                "financial_year": "2024-2025",
                "balances": [
                    {"leave_type": "CL", "allocated": 12, "consumed": 3, "remaining": 9},
                    {"leave_type": "SL", "allocated": 12, "consumed": 1, "remaining": 11},
                    {"leave_type": "PL", "allocated": 15, "consumed": 5, "remaining": 10},
                ],
            },
        }
    },
    "/api/v1/leaves/apply": {
        "post": {
            "summary": "Submit Paid Time Off Application",
            "request": {
                "employee_id": "EMP-001",
                "leave_type_code": "PL",
                "start_date": "2025-05-10",
                "end_date": "2025-05-12",
                "reason": "Family vacation",
            },
            "response": {
                "leave_request_id": "LR-2025-998",
                "status": "PENDING_APPROVAL",
                "days_requested": 3.0,
                "approver_id": "EMP-000",
            },
        }
    },
    "/api/v1/leaves/{leave_request_id}/approve": {
        "post": {
            "summary": "Manager Approval of Leave Request",
            "response": {
                "leave_request_id": "LR-2025-998",
                "status": "APPROVED",
                "approved_by": "EMP-000",
                "approved_at": "2025-05-02T11:20:00Z",
            },
        }
    },
    "/api/v1/leaves/{leave_request_id}/reject": {
        "post": {
            "summary": "Reject Leave Request",
            "response": {
                "leave_request_id": "LR-2025-998",
                "status": "REJECTED",
                "rejection_reason": "Sprint release blackout window",
            },
        }
    },
    "/api/v1/expenses": {
        "get": {
            "summary": "Query Vendor & Operational Expense Claims",
            "response": {
                "total": 450,
                "page": 1,
                "size": 10,
                "expenses": [
                    {
                        "expense_id": "EXP-2025-010",
                        "vendor_id": "VEND-AWS-01",
                        "category": "Cloud Infrastructure",
                        "amount": 245000.00,
                        "status": "APPROVED",
                        "bill_date": "2025-04-10",
                        "payment_status": "PAID",
                    }
                ],
            },
        }
    },
    "/api/v1/expenses/submit": {
        "post": {
            "summary": "Create Vendor Expense Voucher",
            "request": {
                "vendor_id": "VEND-AWS-01",
                "bill_number": "INV-AWS-88992",
                "bill_date": "2025-04-10",
                "amount": 245000.00,
                "category": "Cloud Infrastructure",
                "cost_center_department_id": "D01",
                "description": "Monthly AWS Production ECS & RDS Hosting",
            },
            "response": {
                "expense_id": "EXP-2025-010",
                "status": "SUBMITTED",
                "created_at": "2025-04-11T14:00:00Z",
            },
        }
    },
    "/api/v1/expenses/check-duplicate": {
        "post": {
            "summary": "Validate Vendor Bill for Duplicate Invoicing",
            "request": {
                "vendor_id": "VEND-AWS-01",
                "bill_number": "INV-AWS-88992",
                "amount": 245000.00,
            },
            "response": {
                "is_duplicate": False,
                "confidence_score": 0.0,
                "message": "Bill is clear for submission.",
            },
        }
    },
    "/api/v1/expenses/{expense_id}/approve": {
        "post": {
            "summary": "Approve Expense Voucher & Post Liability to Ledger",
            "response": {
                "expense_id": "EXP-2025-010",
                "status": "APPROVED",
                "ledger_entry_id": "JE-EXP-2025-010",
                "journal_lines_posted": 2,
            },
        }
    },
    "/api/v1/expenses/{expense_id}/pay": {
        "post": {
            "summary": "Disburse Expense Payment & Clear Accounts Payable",
            "response": {
                "expense_id": "EXP-2025-010",
                "payment_status": "PAID",
                "payment_ledger_entry_id": "JE-PAY-2025-010",
                "paid_amount": 245000.00,
            },
        }
    },
    "/api/v1/expenses/reconciliation": {
        "get": {
            "summary": "Monthly Spend Reconciliation Across Ledger & Vendor Bills",
            "response": {
                "month": "2025-04",
                "total_bills_booked": 3850000.00,
                "total_ledger_debits": 3850000.00,
                "variance": 0.00,
                "reconciliation_status": "BALANCED",
            },
        }
    },
    "/api/v1/payroll-runs/{payroll_month}": {
        "get": {
            "summary": "Inspect Monthly Payroll Run Status & Metrics",
            "response": {
                "run_id": "PR-2025-04",
                "period_start": "2025-04-01",
                "period_end": "2025-04-30",
                "employees_paid": 408,
                "total_gross": 46850000.00,
                "total_deductions": 6250000.00,
                "total_net": 40600000.00,
                "total_employer_cost": 50400000.00,
                "status": "POSTED",
                "journal_entry_id": "JE-PR-2025-04",
            },
        }
    },
    "/api/v1/payroll-runs/{payroll_month}/draft": {
        "post": {
            "summary": "Initiate Monthly Payroll Draft",
            "response": {
                "run_id": "PR-2025-05",
                "status": "DRAFT",
                "eligible_employees": 412,
                "created_at": "2025-05-31T08:00:00Z",
            },
        }
    },
    "/api/v1/payroll-runs/{payroll_month}/process": {
        "post": {
            "summary": "Execute Full Monthly Payroll Calculation Engine",
            "response": {
                "run_id": "PR-2025-05",
                "status": "CALCULATED",
                "employees_calculated": 412,
                "total_gross": 47250000.00,
                "total_net": 40950000.00,
                "duration_ms": 1420.5,
            },
        }
    },
    "/api/v1/payroll-runs/{payroll_month}/approve-and-post": {
        "post": {
            "summary": "Approve Run & Post Balanced Double-Entry Journal to Ledger",
            "response": {
                "run_id": "PR-2025-05",
                "status": "POSTED",
                "journal_entry_id": "JE-PR-2025-05",
                "total_debit": 50850000.00,
                "total_credit": 50850000.00,
                "lines_posted": 8,
            },
        }
    },
    "/api/v1/payroll-runs/{payroll_month}/reverse": {
        "post": {
            "summary": "Reverse Posted Payroll Run and Post Corrective Reversal Entry",
            "response": {
                "run_id": "PR-2025-05",
                "status": "REVERSED",
                "reversal_journal_entry_id": "JE-REV-PR-2025-05",
                "reversal_timestamp": "2025-06-01T10:00:00Z",
            },
        }
    },
    "/api/v1/payroll-runs/bulk-18-months/async": {
        "post": {
            "summary": "Trigger Asynchronous 18-Month Payroll Generation Job",
            "response": {
                "job_id": "JOB-BULK-20261120-001",
                "status": "QUEUED",
                "total_months": 18,
                "poll_url": "/api/v1/payroll-runs/jobs/JOB-BULK-20261120-001/progress",
            },
        }
    },
    "/api/v1/payroll-runs/jobs/{job_id}/progress": {
        "get": {
            "summary": "Poll Asynchronous Payroll Batch Job Progress",
            "response": {
                "job_id": "JOB-BULK-20261120-001",
                "status": "COMPLETED",
                "progress_percentage": 100.0,
                "completed_months": 18,
                "total_months": 18,
                "errors": [],
            },
        }
    },
    "/api/v1/payslips/{employee_id}/{run_id}": {
        "get": {
            "summary": "Download Employee Payslip (JSON or Cryptographic PDF)",
            "response": {
                "employee_id": "EMP-001",
                "run_id": "PR-2025-04",
                "period": "April 2025",
                "basic": 62500.00,
                "hra": 31250.00,
                "gross_pay": 125000.00,
                "pf_deduction": 1800.00,
                "tds_deduction": 14500.00,
                "net_pay": 108700.00,
            },
        }
    },
    "/api/v1/exports/employees": {
        "get": {
            "summary": "Export Employee Master Records (CSV / Excel Streaming)",
            "response": "employee_id,first_name,last_name,full_name,work_email...\nEMP-001,Aarav,Sharma,Aarav Sharma,aarav@ledgerforge.io...",
        }
    },
    "/api/v1/exports/payroll": {
        "get": {
            "summary": "Export Official Payroll Items (CSV / Excel Streaming)",
            "response": "payroll_item_id,run_id,period_start,period_end,employee_id,gross_pay,net_pay...\nPI-2025-04-001,PR-2025-04,2025-04-01,2025-04-30,EMP-001,125000.00,108700.00...",
        }
    },
    "/api/v1/exports/ledger": {
        "get": {
            "summary": "Export Double-Entry General Ledger (CSV / Excel Streaming)",
            "response": "entry_id,entry_date,account_code,account_name,debit,credit...\nJE-PR-2025-04,2025-04-30,5010,Salaries & Wages Expense,46850000.00,0.00...",
        }
    },
    "/api/v1/exports/incremental": {
        "get": {
            "summary": "Incremental Delta Export Across All Resources",
            "response": {
                "since": "2025-01-01T00:00:00Z",
                "exported_at": "2026-11-20T10:00:00Z",
                "counts": {
                    "employees": 42,
                    "payroll_items": 1250,
                    "ledger_lines": 3100,
                },
                "data": {
                    "employees": [],
                    "payroll_items": [],
                    "ledger_lines": [],
                },
            },
        }
    },
    "/api/v1/reports/trial-balance": {
        "get": {
            "summary": "Generate General Ledger Trial Balance Statement",
            "response": {
                "as_of_date": "2025-04-30",
                "total_debit": 185420000.00,
                "total_credit": 185420000.00,
                "is_balanced": True,
                "accounts": [
                    {"account_code": 1001, "account_name": "Operating Cash Account", "debit": 42000000.00, "credit": 0.00},
                    {"account_code": 2001, "account_name": "Accounts Payable", "debit": 0.00, "credit": 3850000.00},
                ],
            },
        }
    },
    "/api/v1/reports/profit-and-loss": {
        "get": {
            "summary": "Generate Income Statement (P&L)",
            "response": {
                "period_start": "2024-04-01",
                "period_end": "2025-03-31",
                "total_revenue": 950000000.00,
                "total_cogs": 420000000.00,
                "gross_profit": 530000000.00,
                "operating_expenses": 320000000.00,
                "net_profit": 210000000.00,
            },
        }
    },
    "/api/v1/reports/balance-sheet": {
        "get": {
            "summary": "Generate Statement of Financial Position (Balance Sheet)",
            "response": {
                "as_of_date": "2025-03-31",
                "total_assets": 680000000.00,
                "total_liabilities": 140000000.00,
                "total_equity": 540000000.00,
                "master_equation_balanced": True,
            },
        }
    },
    "/api/v1/reports/statutory/summary": {
        "get": {
            "summary": "Monthly Statutory Compliance Overview (PF, ESI, TDS)",
            "response": {
                "month": "2025-04",
                "pf_total": 1468800.00,
                "esi_total": 385420.00,
                "tds_total": 4250000.00,
                "total_statutory_liability": 6104220.00,
            },
        }
    },
    "/api/v1/reports/statutory/pf": {
        "get": {
            "summary": "Provident Fund (PF) ECR Compliance Schedule",
            "response": {
                "month": "2025-04",
                "member_count": 408,
                "employee_share_total": 734400.00,
                "employer_share_total": 734400.00,
                "remittance_total": 1468800.00,
            },
        }
    },
    "/api/v1/reports/statutory/esi": {
        "get": {
            "summary": "Employee State Insurance (ESI) Return Schedule",
            "response": {
                "month": "2025-04",
                "covered_employees": 112,
                "employee_contribution": 72400.00,
                "employer_contribution": 313020.00,
                "total_contribution": 385420.00,
            },
        }
    },
    "/api/v1/reports/statutory/tds": {
        "get": {
            "summary": "Tax Deducted at Source (TDS) Form 24Q Schedule",
            "response": {
                "month": "2025-04",
                "deductees_count": 395,
                "total_tax_deducted": 4250000.00,
                "challan_status": "PROVISIONED",
            },
        }
    },
    "/api/v1/tax/slabs": {
        "get": {
            "summary": "List Configurable Income Tax Slabs",
            "response": {
                "regime": "NEW",
                "financial_year": "2024-2025",
                "slabs": [
                    {"slab_id": "SLAB-01", "min_income": 0, "max_income": 300000, "rate_percent": 0.0},
                    {"slab_id": "SLAB-02", "min_income": 300001, "max_income": 700000, "rate_percent": 5.0},
                    {"slab_id": "SLAB-03", "min_income": 700001, "max_income": 1000000, "rate_percent": 10.0},
                    {"slab_id": "SLAB-04", "min_income": 1000001, "max_income": 1200000, "rate_percent": 15.0},
                    {"slab_id": "SLAB-05", "min_income": 1200001, "max_income": 1500000, "rate_percent": 20.0},
                    {"slab_id": "SLAB-06", "min_income": 1500001, "max_income": None, "rate_percent": 30.0},
                ],
            },
        },
        "post": {
            "summary": "Add New Income Tax Bracket",
            "request": {
                "regime": "NEW",
                "financial_year": "2025-2026",
                "min_income": 400000,
                "max_income": 800000,
                "rate_percent": 5.0,
            },
            "response": {
                "slab_id": "SLAB-2026-02",
                "status": "CREATED",
            },
        },
    },
    "/api/v1/tax/slabs/{slab_id}": {
        "get": {
            "summary": "Fetch Specific Tax Slab Details",
            "response": {
                "slab_id": "SLAB-01",
                "min_income": 0,
                "max_income": 300000,
                "rate_percent": 0.0,
            },
        },
        "put": {
            "summary": "Update Income Tax Bracket Boundaries",
            "request": {
                "min_income": 0,
                "max_income": 400000,
                "rate_percent": 0.0,
            },
            "response": {
                "slab_id": "SLAB-01",
                "status": "UPDATED",
            },
        },
    },
    "/api/v1/tax/parameters": {
        "get": {
            "summary": "List Global Tax Rule Parameters",
            "response": {
                "parameters": [
                    {"param_id": "PARAM-STD-DED", "name": "Standard Deduction", "value": 75000.00},
                    {"param_id": "PARAM-REBATE-87A", "name": "Section 87A Rebate Limit", "value": 25000.00},
                    {"param_id": "PARAM-CESS", "name": "Health and Education Cess", "value": 4.0},
                ],
            },
        }
    },
    "/api/v1/tax/parameters/{param_id}": {
        "put": {
            "summary": "Update Global Tax Parameter Value",
            "request": {"value": 75000.00, "notes": "Budget 2024 revision"},
            "response": {"param_id": "PARAM-STD-DED", "status": "UPDATED", "new_value": 75000.00},
        }
    },
    "/api/v1/tax/statutory-rates": {
        "get": {
            "summary": "List Employer & Employee Statutory Contribution Rates",
            "response": {
                "rates": [
                    {"rate_id": "RATE-PF-EMP", "name": "PF Employee", "rate_percent": 12.0, "wage_ceiling": 15000.00},
                    {"rate_id": "RATE-PF-EMPR", "name": "PF Employer", "rate_percent": 12.0, "wage_ceiling": 15000.00},
                    {"rate_id": "RATE-ESI-EMP", "name": "ESI Employee", "rate_percent": 0.75, "wage_ceiling": 21000.00},
                    {"rate_id": "RATE-ESI-EMPR", "name": "ESI Employer", "rate_percent": 3.25, "wage_ceiling": 21000.00},
                ],
            },
        }
    },
    "/api/v1/tax/statutory-rates/{rate_id}": {
        "put": {
            "summary": "Update Statutory Contribution Rate",
            "request": {"rate_percent": 12.0, "wage_ceiling": 15000.00},
            "response": {"rate_id": "RATE-PF-EMP", "status": "UPDATED"},
        }
    },
    "/api/v1/tax/recalculate-month/{payroll_month}": {
        "post": {
            "summary": "Recalculate Past Non-Finalized Payroll Month Under Updated Tax Rules",
            "response": {
                "month": "2025-05",
                "status": "RECALCULATED",
                "affected_employees": 412,
                "tax_delta": -125000.00,
            },
        }
    },
    "/api/v1/admin/seed-financials": {
        "post": {
            "summary": "Seed Financial & Accounting Demo Dataset",
            "response": {
                "status": "SUCCESS",
                "seeded": {
                    "clients": 25,
                    "invoices": 180,
                    "vendors": 30,
                    "expenses": 450,
                },
            },
        }
    },
    "/api/v1/admin/financial-counts": {
        "get": {
            "summary": "Quick Summary Counts for Financial Entities",
            "response": {
                "clients": 25,
                "invoices": 180,
                "invoice_items": 540,
                "invoice_payments": 172,
                "vendors": 30,
                "expenses": 450,
            },
        }
    },
    "/api/v1/admin/all-table-counts": {
        "get": {
            "summary": "Deep Row Counts Across All Database Tables",
            "response": {
                "departments": 6,
                "roles": 24,
                "employees": 745,
                "attendance": 125400,
                "payroll_runs": 18,
                "payroll_items": 7340,
                "users": 15,
            },
        }
    },
}


def setup_custom_openapi(app: FastAPI) -> Dict[str, Any]:
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title="LedgerForge Enterprise API",
        version="1.0.0-rc1",
        description="""
# LedgerForge Enterprise Architecture & Developer API

Welcome to the **LedgerForge Enterprise API documentation**.

LedgerForge is an enterprise workforce management, payroll automation, and double-entry accounting engine built for high-scale organizations.

### Key Capabilities:
- **Workforce Management**: Employee lifecycle, demographic profiling, department assignments, hierarchy traversal.
- **Automated Payroll Engine**: Idempotent monthly payroll calculation, loss-of-pay (LOP), overtime, statutory deductions (PF, ESI, Professional Tax, TDS).
- **Double-Entry General Ledger**: Real-time balancing equations ($Assets = Liabilities + Equity$), automated journal postings for invoicing, expenses, and payroll disbursement.
- **High-Performance Streaming Exports**: Stream mass employee rosters, payroll items, and ledger journals in chunked CSV or openpyxl-styled multi-sheet Excel workbooks.
- **Incremental Data Synchronization**: Retrieve delta changes since any ISO 8601 timestamp (`since=...`).

### Authentication:
All secured endpoints require an `Authorization: Bearer <JWT>` header obtained via `POST /api/v1/auth/login`.
        """,
        routes=app.routes,
    )

    openapi_schema["servers"] = [
        {"url": "/", "description": "Current Environment Host"},
        {"url": "http://localhost:8000", "description": "Local Development Server"},
        {"url": "https://ledgerforge.onrender.com", "description": "Render Cloud Production"},
    ]

    # Iterate over all registered paths and attach real examples to every operation
    for path, path_item in openapi_schema.get("paths", {}).items():
        for method, operation in path_item.items():
            if method.lower() not in ("get", "post", "put", "patch", "delete"):
                continue

            # Lookup specific example for this path and method
            match_entry = ENDPOINT_REAL_EXAMPLES.get(path, {}).get(method.lower())
            
            # If no direct exact match, look for pattern match
            if not match_entry:
                for rule_path, methods in ENDPOINT_REAL_EXAMPLES.items():
                    if rule_path.endswith("}") and path.startswith(rule_path.split("{")[0]):
                        if method.lower() in methods:
                            match_entry = methods[method.lower()]
                            break

            # Fallback realistic example if none matched
            if not match_entry:
                match_entry = {
                    "summary": f"{method.upper()} {path}",
                    "response": {"status": "success", "path": path, "method": method.upper(), "data": {}},
                }

            # 1. Update summary if generic
            if "summary" in match_entry and (not operation.get("summary") or " " not in operation.get("summary", "")):
                operation["summary"] = match_entry["summary"]

            # 2. Attach requestBody example if applicable
            if "request" in match_entry and "requestBody" in operation:
                rb_content = operation["requestBody"].setdefault("content", {})
                json_content = rb_content.setdefault("application/json", {})
                json_content["example"] = match_entry["request"]
                json_content["examples"] = {
                    "standard_request": {
                        "summary": "Production Sample Payload",
                        "value": match_entry["request"],
                    }
                }

            # 3. Attach response example to 200 or 201
            responses = operation.setdefault("responses", {})
            success_code = "201" if method.lower() == "post" and "201" in responses else "200"
            resp_entry = responses.setdefault(success_code, {"description": "Successful Response"})
            content = resp_entry.setdefault("content", {})

            # For export endpoints returning text/csv or openxml
            if "export" in path and "text/csv" in content:
                content["text/csv"]["example"] = match_entry.get("response", "id,name,value\n1,Sample,100.00")
            elif "export" in path and "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in content:
                content["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"]["example"] = "<Binary Excel .xlsx Workbook Stream>"
            else:
                json_resp = content.setdefault("application/json", {})
                resp_example = match_entry.get("response", {"status": "success"})
                json_resp["example"] = resp_example
                json_resp["examples"] = {
                    "production_example": {
                        "summary": "Real Production Example",
                        "value": resp_example,
                    }
                }

            # 4. Attach standard error responses with real examples (401, 403, 404, 422)
            if "/auth/login" not in path and "/health" not in path and path != "/ui" and path != "/":
                responses.setdefault("401", {
                    "description": "Unauthorized - Missing or Expired Bearer Token",
                    "content": {
                        "application/json": {
                            "example": {"detail": "Authentication token required"}
                        }
                    }
                })
                responses.setdefault("403", {
                    "description": "Forbidden - Insufficient Role Permissions",
                    "content": {
                        "application/json": {
                            "example": {"detail": "Access forbidden: role 'EMPLOYEE' is not authorized for this resource."}
                        }
                    }
                })

            # 5. Populate parameter examples (for path and query parameters)
            for param in operation.get("parameters", []):
                p_name = param.get("name")
                if p_name == "employee_id":
                    param["example"] = "EMP-001"
                elif p_name == "payroll_month":
                    param["example"] = "2025-04"
                elif p_name == "format":
                    param["example"] = "csv"
                elif p_name == "since":
                    param["example"] = "2025-01-01T00:00:00Z"
                elif p_name == "department_id":
                    param["example"] = "D01"
                elif p_name == "account_code":
                    param["example"] = 1100
                elif p_name == "month":
                    param["example"] = "2025-04"
                elif p_name == "run_id":
                    param["example"] = "PR-2025-04"
                elif p_name == "start_date":
                    param["example"] = "2025-04-01"
                elif p_name == "end_date":
                    param["example"] = "2025-04-30"

    app.openapi_schema = openapi_schema
    return app.openapi_schema
