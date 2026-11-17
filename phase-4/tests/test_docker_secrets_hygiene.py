from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_dockerfile_does_not_copy_env_file():
    dockerfile_path = PROJECT_ROOT / "Dockerfile"
    assert dockerfile_path.exists()
    content = dockerfile_path.read_text(encoding="utf-8")
    assert "COPY .env" not in content
    assert "ADD .env" not in content


def test_dockerignore_blocks_sensitive_files():
    dockerignore_path = PROJECT_ROOT / ".dockerignore"
    assert dockerignore_path.exists()
    content = dockerignore_path.read_text(encoding="utf-8")
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    assert ".env" in lines
    assert "*.db" in lines or "*.sqlite" in lines


def test_no_live_env_file_committed_in_phase4():
    live_env_path = PROJECT_ROOT / ".env"
    assert not live_env_path.exists()