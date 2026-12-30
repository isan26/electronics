"""The console entry point rebuilds the frontend on startup; a missing npm or a failed build is
reported and the previous build keeps being served."""
import os
import stat

from engineering_team.frontend_build import build_frontend


def fake_npm(bin_dir, log, fail_build=False):
    bin_dir.mkdir(exist_ok=True)
    script = bin_dir / "npm"
    script.write_text(
        "#!/bin/sh\n"
        f'echo "$@" >> "{log}"\n'
        'if [ "$1" = install ]; then mkdir -p node_modules; fi\n'
        + ('if [ "$1" = run ]; then echo "TS2304: Cannot find name" >&2; exit 2; fi\n' if fail_build else
           'if [ "$1" = run ]; then mkdir -p dist && echo new > dist/index.html; fi\n'))
    script.chmod(script.stat().st_mode | stat.S_IEXEC)


def frontend(tmp_path, node_modules=True):
    f = tmp_path / "app" / "frontend"
    f.mkdir(parents=True)
    (f / "package.json").write_text("{}")
    if node_modules:
        (f / "node_modules").mkdir()
    return f


def test_builds_on_startup(tmp_path, monkeypatch):
    f = frontend(tmp_path)
    log = tmp_path / "npm.log"
    fake_npm(tmp_path / "bin", log)
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}")
    msg = build_frontend(tmp_path / "app")
    assert log.read_text().splitlines() == ["run build"]
    assert (f / "dist" / "index.html").read_text() == "new\n"
    assert "built" in msg.lower()


def test_installs_dependencies_first_when_missing(tmp_path, monkeypatch):
    f = frontend(tmp_path, node_modules=False)
    log = tmp_path / "npm.log"
    fake_npm(tmp_path / "bin", log)
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}")
    build_frontend(tmp_path / "app")
    assert log.read_text().splitlines() == ["install", "run build"]
    assert (f / "dist" / "index.html").is_file()


def test_failed_build_is_reported_and_old_build_kept(tmp_path, monkeypatch):
    f = frontend(tmp_path)
    (f / "dist").mkdir()
    (f / "dist" / "index.html").write_text("old\n")
    fake_npm(tmp_path / "bin", tmp_path / "npm.log", fail_build=True)
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}")
    msg = build_frontend(tmp_path / "app")
    assert "failed" in msg.lower() and "TS2304" in msg and "previous build" in msg
    assert (f / "dist" / "index.html").read_text() == "old\n"


def test_missing_npm_is_reported(tmp_path, monkeypatch):
    frontend(tmp_path)
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    msg = build_frontend(tmp_path / "app")
    assert "npm" in msg and "not found" in msg.lower()


def test_can_be_skipped(tmp_path, monkeypatch):
    frontend(tmp_path)
    log = tmp_path / "npm.log"
    fake_npm(tmp_path / "bin", log)
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("ENGINEERING_TEAM_SKIP_FRONTEND_BUILD", "1")
    msg = build_frontend(tmp_path / "app")
    assert not log.exists() and "skipped" in msg.lower()


def test_page_is_never_served_stale_from_the_browser_cache(projects_root, make_client):
    """index.html names the hashed bundle, so the browser must revalidate it on every load;
    otherwise a rebuilt frontend stays invisible behind a cached page."""
    dist = projects_root / "engineering-team" / "frontend" / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<script src='/assets/index-new.js'></script>")
    (dist / "assets" / "index-new.js").write_text("// bundle")
    c = make_client()
    for path in ("/", "/sessions/abc"):
        r = c.get(path)
        assert r.status_code == 200 and "index-new.js" in r.text
        assert r.headers["cache-control"] == "no-cache"
