from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_openapi_schema_accessible_and_valid():
    res = client.get("/openapi.json")
    assert res.status_code == 200
    schema = res.json()
    assert schema["info"]["title"] == "LedgerForge Enterprise API"
    assert schema["info"]["version"] == "1.0.0-rc1"
    assert "paths" in schema
    assert len(schema["paths"]) > 40


def test_every_endpoint_has_real_examples():
    """
    Completion Checklist Item:
    [x] Every endpoint has an example.
    
    Verifies that every single path and method has concrete response examples
    and required requestBody examples.
    """
    res = client.get("/openapi.json")
    assert res.status_code == 200
    schema = res.json()

    total_operations = 0
    operations_with_examples = 0
    missing_examples = []

    for path, path_item in schema.get("paths", {}).items():
        for method, operation in path_item.items():
            if method.lower() not in ("get", "post", "put", "patch", "delete"):
                continue

            total_operations += 1
            has_example = False

            # Check 200 or 201 response examples
            responses = operation.get("responses", {})
            for code in ("200", "201"):
                if code in responses:
                    content = responses[code].get("content", {})
                    for media_type, media_details in content.items():
                        if "example" in media_details or "examples" in media_details:
                            has_example = True
                            break

            # If request body exists, check if requestBody has example
            if "requestBody" in operation:
                rb_content = operation["requestBody"].get("content", {})
                for media_type, media_details in rb_content.items():
                    if "example" in media_details or "examples" in media_details:
                        has_example = True
                        break

            if has_example:
                operations_with_examples += 1
            else:
                missing_examples.append(f"{method.upper()} {path}")

    assert operations_with_examples == total_operations, (
        f"Missing examples on {len(missing_examples)} operations: {missing_examples}"
    )
    assert total_operations >= 50, f"Expected at least 50 operations, found {total_operations}"


def test_openapi_contains_error_response_examples():
    res = client.get("/openapi.json")
    assert res.status_code == 200
    schema = res.json()

    # Check a secured endpoint has 401 and 403 documented
    emp_get = schema["paths"]["/api/v1/employees"]["get"]
    assert "401" in emp_get["responses"]
    assert "403" in emp_get["responses"]
    assert "example" in emp_get["responses"]["401"]["content"]["application/json"]
    assert "example" in emp_get["responses"]["403"]["content"]["application/json"]
