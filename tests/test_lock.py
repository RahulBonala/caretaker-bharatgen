import subprocess

import pytest

import lock


@pytest.mark.skipif(not (lock.ROOT / "LOCK.md").exists(), reason="LOCK.md is not written yet")
def test_nothing_changed_since_the_lock():
    _, _, locked = lock.parse((lock.ROOT / "LOCK.md").read_text())
    assert len(locked) == 43
    assert locked == lock.fingerprints()


@pytest.fixture
def repo(tmp_path):
    files = lock.FIXED + [f"packs/final/{k}{n}.pdf" for k, last in (("C", 15), ("P", 25)) for n in range(1, last + 1)]
    for f in files:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_text(f)
    git = ["git", "-C", tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "x"]):
        subprocess.run(git + args, check=True)
    return tmp_path


def test_lock_catches_a_change(repo):
    lock.main(repo)
    _, commit, locked = lock.parse((repo / "LOCK.md").read_text())
    assert len(commit) == 40 and len(locked) == 43
    assert locked == lock.fingerprints(repo)
    (repo / "packs/final/P7.pdf").write_text("changed")
    now = lock.fingerprints(repo)
    assert [f for f in locked if locked[f] != now[f]] == ["packs/final/P7.pdf"]


def test_lock_refuses_uncommitted_files_and_a_second_lock(repo):
    (repo / "cases/cases.json").write_text("edited")
    with pytest.raises(SystemExit, match="Commit these files first"):
        lock.main(repo)
    assert not (repo / "LOCK.md").exists()
    (repo / "cases/cases.json").write_text("cases/cases.json")
    lock.main(repo)
    with pytest.raises(SystemExit, match="already there"):
        lock.main(repo)
