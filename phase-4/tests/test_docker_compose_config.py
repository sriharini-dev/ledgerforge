from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_docker_compose_file_exists():
    compose_path = PROJECT_ROOT / "docker-compose.yml"
    assert compose_path.exists()


def test_docker_compose_defines_required_services():
    compose_path = PROJECT_ROOT / "docker-compose.yml"
    content = compose_path.read_text(encoding="utf-8")
    assert "api:" in content
    assert "queue:" in content
    assert "redis:7-alpine" in content
    assert "8000:8000" in content
    assert "6379:6379" in content


def test_docker_compose_has_healthchecks_and_volumes():
    compose_path = PROJECT_ROOT / "docker-compose.yml"
    content = compose_path.read_text(encoding="utf-8")
    assert "healthcheck:" in content
    assert "http://localhost:8000/health" in content
    assert "volumes:" in content
    assert "ledgerforge-data:" in content