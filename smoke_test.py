import sys
import os
import time
import json
import urllib.request
import urllib.error

def make_http_request(url: str, method: str = "GET", payload: dict = None, headers: dict = None):
    request_headers = {"Accept": "application/json, text/html, */*"}
    if payload is not None:
        request_headers["Content-Type"] = "application/json"
    if headers:
        request_headers.update(headers)
    encoded_body = None
    if payload is not None:
        encoded_body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url=url, data=encoded_body, headers=request_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            status_code = resp.getcode()
            response_text = resp.read().decode("utf-8")
            try:
                parsed_json = json.loads(response_text)
            except Exception:
                parsed_json = {}
            return status_code, parsed_json, response_text
    except urllib.error.HTTPError as err:
        status_code = err.code
        response_text = err.read().decode("utf-8")
        try:
            parsed_json = json.loads(response_text)
        except Exception:
            parsed_json = {}
        return status_code, parsed_json, response_text
    except Exception as general_err:
        raise general_err

def execute_smoke_tests(base_url: str):
    print("==================================================")
    print(f"Starting LedgerForge Smoke Test Suite against: {base_url}")
    print("==================================================")

    total_checks = 0
    passed_checks = 0

    total_checks += 1
    health_url = f"{base_url.rstrip('/')}/health"
    try:
        t0 = time.time()
        status_code, json_data, text = make_http_request(health_url, method="GET")
        elapsed = round((time.time() - t0) * 1000, 2)
        if status_code == 200 and json_data.get("status") in ("ok", "healthy"):
            print(f"[PASS] Health Check Endpoint ({health_url}) - HTTP {status_code} in {elapsed}ms")
            passed_checks += 1
        else:
            print(f"[FAIL] Health Check Endpoint ({health_url}) - HTTP {status_code}: {text}")
    except Exception as exc:
        print(f"[FAIL] Health Check Endpoint ({health_url}) - Connection error: {str(exc)}")

    total_checks += 1
    docs_url = f"{base_url.rstrip('/')}/docs"
    try:
        t0 = time.time()
        status_code, _, _ = make_http_request(docs_url, method="GET")
        elapsed = round((time.time() - t0) * 1000, 2)
        if status_code == 200:
            print(f"[PASS] Interactive Docs Endpoint ({docs_url}) - HTTP {status_code} in {elapsed}ms")
            passed_checks += 1
        else:
            print(f"[FAIL] Interactive Docs Endpoint ({docs_url}) - HTTP {status_code}")
    except Exception as exc:
        print(f"[FAIL] Interactive Docs Endpoint ({docs_url}) - Connection error: {str(exc)}")

    total_checks += 1
    portal_url = f"{base_url.rstrip('/')}/ui"
    try:
        t0 = time.time()
        status_code, _, text = make_http_request(portal_url, method="GET")
        elapsed = round((time.time() - t0) * 1000, 2)
        if status_code == 200 and "LedgerForge Cloud Portal" in text:
            print(f"[PASS] Web UI Portal Endpoint ({portal_url}) - HTTP {status_code} in {elapsed}ms")
            passed_checks += 1
        else:
            print(f"[FAIL] Web UI Portal Endpoint ({portal_url}) - HTTP {status_code}")
    except Exception as exc:
        print(f"[FAIL] Web UI Portal Endpoint ({portal_url}) - Connection error: {str(exc)}")

    total_checks += 1
    login_url = f"{base_url.rstrip('/')}/api/v1/auth/login"
    auth_token = None
    login_payload = {
        "email": os.environ.get("SMOKE_TEST_EMAIL", "admin@ledgerforge.io"),
        "password": os.environ.get("SMOKE_TEST_PASSWORD", "AdminPassword@123")
    }
    try:
        t0 = time.time()
        status_code, json_data, text = make_http_request(login_url, method="POST", payload=login_payload)
        elapsed = round((time.time() - t0) * 1000, 2)
        if status_code == 200:
            auth_token = json_data.get("access_token")
            if auth_token:
                print(f"[PASS] Authentication Login ({login_url}) - Token obtained in {elapsed}ms")
                passed_checks += 1
            else:
                print(f"[FAIL] Authentication Login ({login_url}) - Token missing in response")
        else:
            print(f"[FAIL] Authentication Login ({login_url}) - HTTP {status_code}: {text}")
    except Exception as exc:
        print(f"[FAIL] Authentication Login ({login_url}) - Connection error: {str(exc)}")

    auth_headers = {}
    if auth_token:
        auth_headers["Authorization"] = f"Bearer {auth_token}"

    total_checks += 1
    dept_url = f"{base_url.rstrip('/')}/api/v1/departments"
    try:
        t0 = time.time()
        status_code, json_data, text = make_http_request(dept_url, method="GET", headers=auth_headers)
        elapsed = round((time.time() - t0) * 1000, 2)
        if status_code == 200 and "departments" in json_data:
            dept_count = json_data.get("count", 0)
            print(f"[PASS] Departments Catalog ({dept_url}) - {dept_count} departments verified in {elapsed}ms")
            passed_checks += 1
        else:
            print(f"[FAIL] Departments Catalog ({dept_url}) - HTTP {status_code}: {text}")
    except Exception as exc:
        print(f"[FAIL] Departments Catalog ({dept_url}) - Connection error: {str(exc)}")

    total_checks += 1
    payroll_url = f"{base_url.rstrip('/')}/api/v1/employees/EMP-0001/salary/current"
    try:
        t0 = time.time()
        status_code, json_data, text = make_http_request(payroll_url, method="GET", headers=auth_headers)
        elapsed = round((time.time() - t0) * 1000, 2)
        if status_code == 200:
            net_pay = json_data.get("net_pay")
            earnings = json_data.get("earnings", {})
            deductions = json_data.get("deductions", {})
            print(f"[PASS] Single Payroll Calculation ({payroll_url}) - EMP-0001 Verified (Earnings: {len(earnings)}, Deductions: {len(deductions)}) in {elapsed}ms")
            passed_checks += 1
        else:
            print(f"[FAIL] Single Payroll Calculation ({payroll_url}) - HTTP {status_code}: {text}")
    except Exception as exc:
        print(f"[FAIL] Single Payroll Calculation ({payroll_url}) - Connection error: {str(exc)}")

    print("==================================================")
    print(f"Smoke Test Results: {passed_checks}/{total_checks} checks passed")
    print("==================================================")
    return passed_checks == total_checks

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("TARGET_URL", "http://127.0.0.1:8000")
    success = execute_smoke_tests(target)
    sys.exit(0 if success else 1)
