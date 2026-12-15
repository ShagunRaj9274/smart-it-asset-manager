def test_create_and_get_employee(client, make_employee):
    emp = make_employee(employee_id="emp-9001", email="Riya.Kapoor@Example.com", employee_name="Riya Kapoor")
    assert emp["employee_id"] == "EMP-9001"           # normalised to upper case
    assert emp["email"] == "riya.kapoor@example.com"  # normalised to lower case
    res = client.get(f"/employees/{emp['id']}")
    assert res.status_code == 200
    assert res.json()["data"]["employee_name"] == "Riya Kapoor"


def test_employee_id_and_email_must_be_unique(client, make_employee):
    make_employee(employee_id="EMP-1", email="a@example.com")
    dup_id = client.post(
        "/employees",
        json={"employee_id": "emp-1", "employee_name": "X", "email": "b@example.com", "department": "HR"},
    )
    assert dup_id.status_code == 409
    assert dup_id.json()["error"]["details"][0]["field"] == "employee_id"

    dup_email = client.post(
        "/employees",
        json={"employee_id": "EMP-2", "employee_name": "X", "email": "A@EXAMPLE.COM", "department": "HR"},
    )
    assert dup_email.status_code == 409
    assert dup_email.json()["error"]["details"][0]["field"] == "email"


def test_invalid_email_rejected(client):
    res = client.post(
        "/employees", json={"employee_id": "EMP-3", "employee_name": "X", "email": "not-an-email", "department": "HR"}
    )
    assert res.status_code == 422
    body = res.json()
    assert body["success"] is False and body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"][0]["field"] == "email"


def test_filter_by_department_and_status(client, make_employee):
    make_employee(department="Finance")
    make_employee(department="Finance", employment_status="Inactive")
    make_employee(department="Engineering")
    res = client.get("/employees", params={"department": "finance"})
    assert res.json()["meta"]["total"] == 2
    res = client.get("/employees", params={"department": "Finance", "status": "Active"})
    assert res.json()["meta"]["total"] == 1
    assert client.get("/employees/departments").json()["data"] == ["Engineering", "Finance"]


def test_update_employee(client, make_employee):
    emp = make_employee()
    res = client.patch(f"/employees/{emp['id']}", json={"department": "Product", "employment_status": "Inactive"})
    assert res.status_code == 200
    assert res.json()["data"]["department"] == "Product"
    assert res.json()["data"]["employment_status"] == "Inactive"


def test_update_rejects_duplicate_email_and_nulls(client, make_employee):
    a = make_employee(email="one@example.com")
    b = make_employee(email="two@example.com")
    assert client.patch(f"/employees/{b['id']}", json={"email": "one@example.com"}).status_code == 409
    assert client.patch(f"/employees/{a['id']}", json={"employee_name": None}).status_code == 422
    assert client.patch(f"/employees/{a['id']}", json={}).status_code == 422


def test_unknown_employee_returns_404(client):
    res = client.get("/employees/99999")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "NOT_FOUND"
    assert client.patch("/employees/99999", json={"department": "HR"}).status_code == 404
