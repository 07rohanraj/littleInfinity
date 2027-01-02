"""Exercise the task publisher against a synthetic offline remote."""

from pathlib import Path

import pytest

from scripts import push_task


def test_feature_timeline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    git = push_task.git
    remote = str(tmp_path / "remote.git")
    git("init", "--bare", remote)
    git("init", "-b", "opencode/development", "work")
    monkeypatch.chdir(tmp_path / "work")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.invalid")
    git("config", "commit.gpgsign", "false")
    git("remote", "add", "origin", remote)
    git("commit", "--allow-empty", "-m", "base")
    git("push", "origin", "HEAD")
    with pytest.raises(SystemExit, match="feature"):
        push_task.main()
    git("switch", "-c", "feature/example")
    git("commit", "--allow-empty", "-m", "first")
    with pytest.raises(SystemExit, match="destination"):
        push_task.main()
    monkeypatch.setattr(
        push_task, "ORIGIN", git("remote", "get-url", "--push", "origin")
    )
    push_task.main()
    push_task.main()
    git("commit", "--allow-empty", "-m", "second")
    push_task.main()
    published = git("rev-parse", "HEAD")
    git("commit", "--allow-empty", "-m", "unreviewed")
    git("commit", "--allow-empty", "-m", "third")
    with pytest.raises(SystemExit, match="one task"):
        push_task.main()
    assert (
        git("ls-remote", remote, "refs/heads/feature/example").split()[0] == published
    )
