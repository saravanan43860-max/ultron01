"""Turns a WebsiteSpecification into real files inside a Workspace. No network access, no npm install here:
React/Next.js output is a complete, valid source scaffold; installing dependencies is the executor's job (Phase 10 sandbox).
"""
from __future__ import annotations

import json
import re

from app.schemas.website import GenerationResult, WebsiteProjectType, WebsiteSpecification
from app.services.workspace import Workspace, WorkspaceLimitError, WorkspaceSecurityError

_REACT_HINTS = ("dashboard", "interactive", "component", "real-time", "authentication", "login", "cart", "state management")
_NEXTJS_HINTS = ("seo", "server-side", "ssr", "full web application", "saas", "blog with cms", "api route")


def decide_project_type(spec: WebsiteSpecification) -> WebsiteProjectType:
    """Deterministic project-type decision. The user's explicit choice always wins."""
    if spec.requested_project_type:
        return spec.requested_project_type
    haystack = " ".join([spec.description, *spec.features, *spec.functionality, *spec.styling_requirements]).lower()
    if any(h in haystack for h in _NEXTJS_HINTS):
        return "nextjs"
    if any(h in haystack for h in _REACT_HINTS) or len(spec.pages) > 4 or len(spec.features) >= 4:
        return "react"
    return "static"


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "website"


def _nav_html(spec: WebsiteSpecification) -> str:
    items = spec.navigation or spec.sections or spec.pages
    return "\n      ".join(f'<a href="#{_slug(i)}">{i}</a>' for i in items)


def _sections_html(spec: WebsiteSpecification) -> str:
    sections = spec.sections or spec.pages
    blocks = []
    for s in sections:
        blocks.append(f'    <section id="{_slug(s)}" class="section">\n      <h2>{s}</h2>\n      <p>Content for {s}.</p>\n    </section>')
    return "\n\n".join(blocks)


def _palette(spec: WebsiteSpecification) -> tuple[str, str]:
    primary = spec.color_preferences[0] if spec.color_preferences else "#2563eb"
    accent = spec.color_preferences[1] if len(spec.color_preferences) > 1 else "#0f172a"
    return primary, accent


def generate_static(spec: WebsiteSpecification, ws: Workspace) -> GenerationResult:
    try:
        primary, accent = _palette(spec)
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{spec.project_name}</title>
  <link rel="stylesheet" href="styles.css" />
</head>
<body>
  <header class="site-header">
    <div class="brand">{spec.project_name}</div>
    <nav>
      {_nav_html(spec)}
    </nav>
  </header>
  <main>
{_sections_html(spec)}
  </main>
  <footer class="site-footer">
    <p>&copy; <span id="year"></span> {spec.project_name}</p>
  </footer>
  <script src="script.js"></script>
</body>
</html>
"""
        css = f""":root {{
  --primary: {primary};
  --accent: {accent};
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: system-ui, sans-serif; color: var(--accent); }}
.site-header {{ display: flex; justify-content: space-between; align-items: center; padding: 1rem 2rem; background: var(--primary); color: #fff; }}
.site-header nav a {{ color: #fff; text-decoration: none; margin-left: 1rem; }}
.section {{ padding: 3rem 2rem; max-width: 960px; margin: 0 auto; }}
.site-footer {{ text-align: center; padding: 1.5rem; color: #64748b; }}
{"@media (max-width: 640px) { .site-header { flex-direction: column; gap: .5rem; } }" if spec.responsive else ""}
"""
        js = 'document.getElementById("year").textContent = new Date().getFullYear();\n'
        files = {"index.html": html, "styles.css": css, "script.js": js}
        for path, content in files.items():
            ws.write_text(path, content)
        return GenerationResult(success=True, project_type="static", workspace_id=ws.workspace_id, files_created=list(files))
    except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
        return GenerationResult(success=False, project_type="static", workspace_id=ws.workspace_id, message=str(exc))


def _component_name(page: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", page.title()) or "Page"


def generate_react(spec: WebsiteSpecification, ws: Workspace) -> GenerationResult:
    try:
        pkg = {
            "name": _slug(spec.project_name), "private": True, "version": "0.1.0", "type": "module",
            "scripts": {"dev": "vite", "build": "vite build", "preview": "vite preview"},
            "dependencies": {"react": "^18.3.1", "react-dom": "^18.3.1"},
            "devDependencies": {"vite": "^5.4.0", "@vitejs/plugin-react": "^4.3.0"},
        }
        pages = spec.pages or ["Home"]
        nav_links = "\n        ".join(f'<a href="#{_slug(p)}">{p}</a>' for p in pages)
        sections_jsx = "\n".join(
            f'      <section id="{_slug(p)}">\n        <h2>{p}</h2>\n      </section>' for p in pages
        )
        app_jsx = f"""import "./App.css";

export default function App() {{
  return (
    <div className="app">
      <header>
        <div className="brand">{spec.project_name}</div>
        <nav>
        {nav_links}
        </nav>
      </header>
      <main>
{sections_jsx}
      </main>
    </div>
  );
}}
"""
        files = {
            "package.json": json.dumps(pkg, indent=2) + "\n",
            "index.html": (
                '<!DOCTYPE html>\n<html lang="en">\n<head><meta charset="UTF-8" />'
                f'<title>{spec.project_name}</title></head>\n'
                '<body><div id="root"></div><script type="module" src="/src/main.jsx"></script></body>\n</html>\n'
            ),
            "src/main.jsx": (
                'import React from "react";\nimport ReactDOM from "react-dom/client";\n'
                'import App from "./App.jsx";\n\nReactDOM.createRoot(document.getElementById("root"))'
                '.render(<React.StrictMode><App /></React.StrictMode>);\n'
            ),
            "src/App.jsx": app_jsx,
            "src/App.css": ":root { font-family: system-ui, sans-serif; }\nheader { display: flex; justify-content: space-between; padding: 1rem 2rem; }\n",
        }
        for path, content in files.items():
            ws.write_text(path, content)
        return GenerationResult(success=True, project_type="react", workspace_id=ws.workspace_id, files_created=list(files))
    except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
        return GenerationResult(success=False, project_type="react", workspace_id=ws.workspace_id, message=str(exc))


def generate_nextjs(spec: WebsiteSpecification, ws: Workspace) -> GenerationResult:
    try:
        pkg = {
            "name": _slug(spec.project_name), "private": True, "version": "0.1.0",
            "scripts": {"dev": "next dev", "build": "next build", "start": "next start"},
            "dependencies": {"next": "^15.0.0", "react": "^18.3.1", "react-dom": "^18.3.1"},
        }
        sections = "\n".join(f"      <section id=\"{_slug(p)}\"><h2>{p}</h2></section>" for p in (spec.pages or ["Home"]))
        page_tsx = f"""export default function Home() {{
  return (
    <main>
      <h1>{spec.project_name}</h1>
{sections}
    </main>
  );
}}
"""
        files = {
            "package.json": json.dumps(pkg, indent=2) + "\n",
            "next.config.mjs": "/** @type {import('next').NextConfig} */\nexport default {};\n",
            "app/layout.tsx": (
                'export default function RootLayout({ children }: { children: React.ReactNode }) {\n'
                '  return (\n    <html lang="en">\n      <body>{children}</body>\n    </html>\n  );\n}\n'
            ),
            "app/page.tsx": page_tsx,
        }
        for path, content in files.items():
            ws.write_text(path, content)
        return GenerationResult(success=True, project_type="nextjs", workspace_id=ws.workspace_id, files_created=list(files))
    except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
        return GenerationResult(success=False, project_type="nextjs", workspace_id=ws.workspace_id, message=str(exc))


_GENERATORS = {"static": generate_static, "react": generate_react, "nextjs": generate_nextjs}


def generate(project_type: WebsiteProjectType, spec: WebsiteSpecification, ws: Workspace) -> GenerationResult:
    return _GENERATORS[project_type](spec, ws)
