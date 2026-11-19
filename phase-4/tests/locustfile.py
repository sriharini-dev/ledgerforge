from locust import HttpUser, task, between

class LedgerForgeLoadTestUser(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(3)
    def test_health(self):
        self.client.get("/health")

    @task(2)
    def test_departments(self):
        self.client.get("/api/v1/departments")

    @task(1)
    def test_ui(self):
        self.client.get("/ui")

    @task(1)
    def test_employees_paginated(self):
        self.client.get("/api/v1/employees?page=1&page_size=20")
