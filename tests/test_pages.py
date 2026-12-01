"""Tests verifying all HTML pages render 200 OK with expected curriculum content."""


def test_all_primary_pages_render_ok(client):
    routes = [
        "/",
        "/tracks",
        "/tracks/data-engineering",
        "/tracks/artificial-intelligence",
        "/tracks/forward-deployed-engineering",
        "/modules/de-fundamentals",
        "/modules/microsoft-foundry-azure-ai",
        "/modules/fde-fundamentals",
        "/academy",
        "/certifications",
        "/roadmap",
        "/resources",
        "/architecture-lab",
        "/settings",
    ]
    for path in routes:
        resp = client.get(path)
        assert resp.status_code == 200, f"Route {path} returned {resp.status_code}"


def test_academy_filters_and_pagination(client):
    home = client.get("/")
    assert home.status_code == 200
    assert 'data-bs-theme="light"' in home.text
    assert "top-vertical-menu" in home.text
    assert "mlStudioBotRoot" in home.text
    assert "https://www.youtube.com/embed/" in home.text
    assert 'referrerpolicy="strict-origin-when-cross-origin"' in home.text

    resp = client.get("/academy?track=data-engineering&classification=official&page=1")
    assert resp.status_code == 200
    assert "Official Channel" in resp.text
    assert "https://www.youtube.com/embed/" in resp.text

    mod_resp = client.get("/modules/de-fundamentals")
    assert mod_resp.status_code == 200
    assert mod_resp.text.count("https://www.youtube.com/embed/") >= 3


def test_static_js_files_have_valid_js_comments(client):
    for js_path in ("/static/js/app.js", "/static/js/youtube_player.js", "/static/js/ml_studio_bot.js"):
        resp = client.get(js_path)
        assert resp.status_code == 200
        assert not resp.text.lstrip().startswith('"""'), f"{js_path} must not start with Python docstring"


def test_foundry_terminology_and_retired_cert_labels(client):
    mod_resp = client.get("/modules/microsoft-foundry-azure-ai")
    assert mod_resp.status_code == 200
    assert "Microsoft Foundry" in mod_resp.text
    assert "Azure AI Studio" in mod_resp.text

    cert_resp = client.get("/certifications")
    assert cert_resp.status_code == 200
    assert "DP-203" in cert_resp.text
    assert "RETIRED" in cert_resp.text
    assert "DP-700" in cert_resp.text
