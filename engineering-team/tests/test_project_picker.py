def mkproject(root, name, readme=None):
    d = root / name
    d.mkdir()
    if readme is not None:
        (d / "README.md").write_text(readme)
    return d


def test_excludes_engineering_team_docs_and_hidden(projects_root, make_client):
    for n in ["docs", ".git", ".scratch", "alpha", "fume extractor"]:
        (projects_root / n).mkdir()
    (projects_root / "notes.txt").write_text("x")
    body = make_client().get("/api/projects").json()
    assert [p["id"] for p in body["projects"]] == ["alpha", "fume extractor"]


def test_folder_with_spaces_can_be_fetched(projects_root, make_client):
    mkproject(projects_root, "fume extractor")
    r = make_client().get("/api/projects/fume extractor")
    assert r.status_code == 200 and r.json()["id"] == "fume extractor"
    assert make_client().get("/api/projects/docs").status_code == 404


def test_description_from_root_index_then_project_readme(projects_root, make_client):
    (projects_root / "README.md").write_text(
        "# Electronics\n\n| Project | Description |\n| --- | --- |\n"
        "| [Fume Extractor](#fume-extractor) | Bench fan |\n"
        "| [Programmer](attiny/) | ISP tool |\n\n"
        "## [Fume Extractor](<fume extractor/Drift10/>)\n\nText.\n"
    )
    mkproject(projects_root, "fume extractor")
    mkproject(projects_root, "attiny")
    mkproject(projects_root, "zeta", "# Zeta\n\n![pic](a.png)\n\nA small\nclock.\n\nMore.\n")
    mkproject(projects_root, "bare")
    got = {p["id"]: (p["title"], p["description"]) for p in make_client().get("/api/projects").json()["projects"]}
    assert got["fume extractor"] == ("Fume Extractor", "Bench fan")
    assert got["attiny"] == ("Programmer", "ISP tool")
    assert got["zeta"] == ("zeta", "A small clock.")
    assert got["bare"] == ("bare", "")


def test_last_session_from_history(projects_root, make_client):
    h = mkproject(projects_root, "a") / ".crew" / "history"
    h.mkdir(parents=True)
    (h / "2026-01-02-first.md").write_text("x")
    (h / "2026-03-04-later.md").write_text("x")
    mkproject(projects_root, "b")
    got = {p["id"]: p["last_session"] for p in make_client().get("/api/projects").json()["projects"]}
    assert got == {"a": "2026-03-04", "b": None}


def test_pagination_twelve_cards_counting_new_project(projects_root, make_client):
    for i in range(25):
        mkproject(projects_root, f"p{i:02d}")
    c = make_client()
    p1 = c.get("/api/projects?page=1").json()
    assert p1["include_new_project_card"] and len(p1["projects"]) == 11
    assert not p1["has_previous"] and p1["has_next"] and p1["pages"] == 3
    p2 = c.get("/api/projects?page=2").json()
    assert not p2["include_new_project_card"] and len(p2["projects"]) == 12
    assert p2["projects"][0]["id"] == "p11"
    p3 = c.get("/api/projects?page=3").json()
    assert [p["id"] for p in p3["projects"]] == ["p23", "p24"] and not p3["has_next"]


def test_single_page_has_no_navigation(projects_root, make_client):
    for i in range(11):
        mkproject(projects_root, f"p{i}")
    p = make_client().get("/api/projects").json()
    assert p["pages"] == 1 and not p["has_next"] and not p["has_previous"]


def test_page_reports_total_projects(projects_root, make_client):
    for i in range(14):
        mkproject(projects_root, f"p{i:02d}")
    c = make_client()
    assert c.get("/api/projects?page=1").json()["total"] == 14
    assert c.get("/api/projects?page=2").json()["total"] == 14
