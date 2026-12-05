import json
import uuid

from app.schemas.website import WebsiteSpecification
from app.services.website_generator import decide_project_type, generate
from app.services.workspace import WorkspaceManager


def spec(**over):
    return WebsiteSpecification(project_name="Zenkart", **over)


def ws(tmp_path):
    return WorkspaceManager(tmp_path, max_files=60, max_file_size=300_000).create(uuid.uuid4())


def test_explicit_request_always_wins():
    assert decide_project_type(spec(requested_project_type="nextjs", features=[])) == "nextjs"


def test_simple_site_defaults_to_static():
    assert decide_project_type(spec(pages=["Home", "About", "Contact"], features=["contact form"])) == "static"


def test_interactive_keywords_select_react():
    assert decide_project_type(spec(features=["interactive dashboard", "real-time updates"])) == "react"


def test_many_pages_or_features_select_react():
    assert decide_project_type(spec(pages=["Home", "About", "Skills", "Projects", "Contact"])) == "react"


def test_seo_ssr_keywords_select_nextjs():
    assert decide_project_type(spec(description="A blog that needs strong SEO and server-side rendering.")) == "nextjs"


def test_static_generation_creates_required_files(tmp_path):
    result = generate("static", spec(sections=["Home", "About"]), ws(tmp_path))
    assert result.success and set(result.files_created) == {"index.html", "styles.css", "script.js"}


def test_static_html_contains_project_name_and_sections(tmp_path):
    workspace = ws(tmp_path)
    result = generate("static", spec(sections=["Skills", "Projects"]), workspace)
    html = workspace.read_text("index.html")
    assert result.success and "Zenkart" in html and "Skills" in html and "Projects" in html


def test_react_generation_creates_valid_package_json(tmp_path):
    workspace = ws(tmp_path)
    result = generate("react", spec(pages=["Home", "About"]), workspace)
    assert result.success and "package.json" in result.files_created
    pkg = json.loads(workspace.read_text("package.json"))
    assert pkg["scripts"]["build"] == "vite build"
    assert "App.jsx" in workspace.read_text("src/main.jsx")


def test_nextjs_generation_creates_app_router_files(tmp_path):
    workspace = ws(tmp_path)
    result = generate("nextjs", spec(pages=["Home"]), workspace)
    assert result.success
    assert {"package.json", "app/layout.tsx", "app/page.tsx"} <= set(result.files_created)
    assert json.loads(workspace.read_text("package.json"))["dependencies"]["next"]
