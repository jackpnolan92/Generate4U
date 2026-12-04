#!/usr/bin/env python3
"""Build the Generate4U website into docs/ from the programs in builds/ and the details in apps.json.

    python3 tools/build.py

GitHub runs this automatically on every change (see .github/workflows/publish.yml).
Needs Python 3.8+. Pillow is only needed if a program has no icons yet (they are made automatically).

It makes:
  docs/index.html                 the Generate4U home page (installable; opens every program offline)
  docs/apps/<id>/                 each program as a web page (each can also be installed on its own)
  docs/sw.js                      one offline worker that saves the whole of Generate4U on the device
  docs/downloads/                 Generate4U.html (every program in one file) plus each program on its own
  docs/changelog.html, CHANGELOG.md
and then runs the offline check (tools/check_offline.py) over everything.
"""
import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import htmltools  # noqa: E402
import check_offline  # noqa: E402
import bundle  # noqa: E402

DOCS = ROOT / "docs"
ICONS = ROOT / "assets" / "icons"
ICON_FILES = ["icon-192.png", "icon-512.png", "icon-maskable-512.png", "apple-touch-icon.png"]
BUNDLE_NAME = "Generate4U.html"

# Registers the one Generate4U offline worker and offers a reload when an update has been saved.
REGISTER_SCRIPT = """
(function () {
  "use strict";
  // Saves Generate4U on this device so it opens with no internet. Web version only.
  if (!("serviceWorker" in navigator)) return;
  var local = location.hostname === "localhost" || location.hostname === "127.0.0.1";
  if (location.protocol !== "https:" && !local) return;
  var hadController = !!navigator.serviceWorker.controller;
  navigator.serviceWorker.addEventListener("controllerchange", function () {
    if (!hadController) { hadController = true; return; }
    showUpdateBanner();
  });
  window.addEventListener("load", function () {
    navigator.serviceWorker.register("__ROOT__sw.js", { scope: "__ROOT__" }).catch(function () {});
  });
  function showUpdateBanner() {
    if (document.getElementById("g4u-update-banner")) return;
    var bar = document.createElement("div");
    bar.id = "g4u-update-banner";
    bar.setAttribute("role", "status");
    bar.style.cssText = "position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:2147483647;" +
      "background:#1f2937;color:#fff;font:15px/1.4 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;" +
      "padding:12px 16px;border-radius:10px;box-shadow:0 6px 24px rgba(0,0,0,.3);display:flex;gap:12px;" +
      "align-items:center;flex-wrap:wrap;max-width:calc(100% - 32px)";
    var text = document.createElement("span");
    text.textContent = "A new version of Generate4U is ready. Finish or save your work, then reload.";
    var reload = document.createElement("button");
    reload.type = "button";
    reload.textContent = "Reload now";
    reload.style.cssText = "background:#fff;color:#1f2937;border:0;border-radius:6px;padding:6px 12px;font:inherit;cursor:pointer";
    reload.addEventListener("click", function () { location.reload(); });
    var later = document.createElement("button");
    later.type = "button";
    later.textContent = "Later";
    later.style.cssText = "background:transparent;color:#fff;border:1px solid #9ca3af;border-radius:6px;padding:6px 12px;font:inherit;cursor:pointer";
    later.addEventListener("click", function () { bar.remove(); });
    bar.appendChild(text); bar.appendChild(reload); bar.appendChild(later);
    document.body.appendChild(bar);
  }
})();
"""

SW_TEMPLATE = """/*
 * Generate4U offline worker (web version only). Build __FINGERPRINT__
 *
 * Its only job is to keep a copy of Generate4U's own files on the device so every program
 * opens with no internet. It never sends data anywhere, never sees anything typed or loaded
 * into a program, and ignores every request that isn't for one of Generate4U's own files.
 * The cache name changes with every build, so devices pick up a new version when online.
 */
"use strict";

const CACHE_PREFIX = "generate4u-";
const CACHE_NAME = CACHE_PREFIX + "__FINGERPRINT__";
const APP_FILES = __APP_FILES__;

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      // cache: "reload" skips the browser's normal web cache, so the new files are saved, not old ones.
      .then((cache) => cache.addAll(APP_FILES.map((url) => new Request(url, { cache: "reload" }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys
          .filter((key) => key.startsWith(CACHE_PREFIX) && key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return; // never handle anything off-site
  const scope = new URL(self.registration.scope);
  if (!url.pathname.startsWith(scope.pathname)) return;

  // ".../apps/learning-walks/" and ".../apps/learning-walks/index.html" are the same saved page.
  const path = url.origin + url.pathname;
  const other = path.endsWith("/") ? path + "index.html"
    : path.endsWith("/index.html") ? path.slice(0, -"index.html".length) : null;
  event.respondWith(
    caches.open(CACHE_NAME).then((cache) =>
      cache.match(path)
        .then((hit) => hit || (other ? cache.match(other) : undefined))
        .then((hit) => hit || fetch(request)))
  );
});
"""


def esc(text):
    return html.escape(str(text), quote=True)


# ---------------------------------------------------------------- config

def initials(name):
    words = [w for w in re.split(r"[^A-Za-z0-9]+", name) if w]
    return "".join(w[0] for w in words[:3]).upper() or "?"


def load_config():
    config = json.loads((ROOT / "apps.json").read_text(encoding="utf-8"))
    ids = set()
    for app in config["apps"]:
        for key in ["id", "name", "version", "description", "source", "changelog"]:
            if not app.get(key):
                raise SystemExit("apps.json: a program is missing \"%s\" (%s)" % (key, app.get("id", "?")))
        if not re.fullmatch(r"[a-z0-9-]+", app["id"]):
            raise SystemExit("apps.json: id \"%s\" must be lower-case letters, numbers and dashes" % app["id"])
        if app["id"] in ids:
            raise SystemExit("apps.json: id \"%s\" is used twice" % app["id"])
        ids.add(app["id"])
        if not (ROOT / app["source"]).exists():
            raise SystemExit("apps.json: %s: file not found: %s" % (app["id"], app["source"]))
        if app["changelog"][0]["version"] != app["version"]:
            raise SystemExit("apps.json: %s: version is %s but the newest changelog entry is %s. "
                             "Add a changelog entry at the top." % (app["id"], app["version"], app["changelog"][0]["version"]))
        app.setdefault("short_name", app["name"])
        app.setdefault("audience", "")
        app.setdefault("devices", "")
        app.setdefault("data_note", "")
        app.setdefault("download_name", pathlib.Path(app["source"]).name)
        app.setdefault("extra_downloads", [])
        app.setdefault("theme_color", "#334155")
        app.setdefault("background_color", "#ffffff")
        app.setdefault("icon_text", initials(app["name"]))
    return config


def ensure_icons(config):
    """Make any missing icons (needs Pillow). Existing icons are left alone, so custom artwork is kept."""
    targets = [("_site", config["site"])] + [(a["id"], a) for a in config["apps"]]
    missing = [t for t in targets if not all((ICONS / t[0] / f).exists() for f in ICON_FILES)]
    if not missing:
        return
    try:
        import make_icons
    except ImportError:
        raise SystemExit("Icons are missing for %s and Pillow isn't installed. Run: pip install pillow"
                         % ", ".join(m[0] for m in missing))
    for folder, item in missing:
        make_icons.make_set(ICONS / folder, item.get("theme_color", "#334155"), item["icon_text"])
        print("made icons for", folder)


# ---------------------------------------------------------------- page helpers

def loosen_csp_for_web(s, what):
    """Allow exactly what the web version needs from its own site: icons, manifest, offline worker."""
    csp = htmltools.get_csp(s)

    def add(name, value):
        values = htmltools.get_directive(csp, name)
        if values is None:
            htmltools.set_directive(csp, name, [value])
        else:
            values = [v for v in values if v != "'none'"]
            if value not in values:
                values.append(value)
            htmltools.set_directive(csp, name, values)
    add("img-src", "'self'")
    add("manifest-src", "'self'")
    add("worker-src", "'self'")
    if htmltools.get_directive(csp, "script-src") is None:
        # Page had no scripts: allow only its inline scripts, by hash (filled in by refresh_script_hashes).
        htmltools.set_directive(csp, "script-src", ["'sha256-placeholder'"])
    if htmltools.get_directive(csp, "connect-src") != ["'none'"]:
        raise SystemExit(what + ": its Content-Security-Policy must have connect-src 'none'")
    return htmltools.set_csp(s, csp)


def inject_head(s, head_bits, root, what):
    idx = s.lower().find("</head>")
    if idx < 0:
        raise SystemExit(what + ": no </head> tag")
    script = REGISTER_SCRIPT.replace("__ROOT__", root)
    s = s[:idx] + head_bits + "\n  <script>" + script + "</script>\n" + s[idx:]
    return htmltools.refresh_script_hashes(loosen_csp_for_web(s, what))


def head_links(theme, title, icon_dir):
    return "\n".join([
        '  <link rel="manifest" href="manifest.webmanifest">',
        '  <meta name="theme-color" content="%s">' % esc(theme),
        '  <meta name="mobile-web-app-capable" content="yes">',
        '  <meta name="apple-mobile-web-app-capable" content="yes">',
        '  <meta name="apple-mobile-web-app-title" content="%s">' % esc(title),
        '  <link rel="icon" type="image/png" href="%sicon-192.png">' % icon_dir,
        '  <link rel="apple-touch-icon" href="%sapple-touch-icon.png">' % icon_dir,
    ])


def manifest(name, short_name, description, theme, background):
    return json.dumps({
        "id": "./", "name": name, "short_name": short_name, "description": description,
        "start_url": "./", "scope": "./", "display": "standalone", "orientation": "any",
        "background_color": background, "theme_color": theme,
        "icons": [
            {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }, indent=2, ensure_ascii=False) + "\n"


PAGE_STYLE = """
:root { --ink:#1f2937; --muted:#4b5563; --line:#e5e7eb; --bg:#f8fafc; --card:#fff; --accent:#312e81; }
* { box-sizing: border-box; }
body { margin:0; font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; color:var(--ink); background:var(--bg); }
header, main, footer { max-width: 1080px; margin: 0 auto; padding: 0 20px; }
header { padding-top: 36px; padding-bottom: 8px; }
.brand { display:flex; align-items:center; gap:16px; margin-bottom: 14px; }
.brand img { width:64px; height:64px; border-radius:14px; }
h1 { font-size: 2.1rem; line-height:1.1; margin: 0; }
.tagline { margin:4px 0 0; color: var(--muted); font-size:1.05rem; }
h2 { font-size: 1.3rem; margin: 40px 0 12px; }
h3 { margin: 0; font-size: 1.12rem; }
p { margin: 0 0 12px; }
.lead { color: var(--muted); font-size: 1.05rem; max-width: 50rem; }
.get { display:flex; flex-wrap:wrap; gap:12px; margin: 18px 0 6px; }
.grid { display:grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 18px; margin-top: 26px; }
.card { background:var(--card); border:1px solid var(--line); border-radius:14px; padding:20px; display:flex; flex-direction:column; gap:10px; }
.card-head { display:flex; gap:14px; align-items:center; }
.card-head img { width:56px; height:56px; border-radius:12px; flex:none; }
.version { color: var(--muted); font-size: .9rem; }
.meta { font-size:.93rem; color:var(--muted); margin:0; }
.meta strong { color: var(--ink); font-weight:600; }
.actions { display:flex; flex-wrap:wrap; gap:10px; margin-top:auto; padding-top:6px; }
.btn { display:inline-block; padding:9px 16px; border-radius:8px; text-decoration:none; font-weight:600; border:1px solid var(--accent); }
.btn.primary { background: var(--accent); color:#fff; }
.btn.secondary { color: var(--accent); background:#fff; }
.btn.big { padding: 12px 20px; font-size: 1.02rem; }
.btn:focus-visible, a:focus-visible, summary:focus-visible { outline: 3px solid #f59e0b; outline-offset: 2px; }
details { font-size:.93rem; }
details ul { margin: 6px 0 0; padding-left: 20px; }
.steps { display:grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 14px; }
.step { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px; }
.step h3 { font-size:1rem; margin-bottom:6px; }
.step ol { margin:0; padding-left: 20px; }
.privacy { background:#ecfdf5; border:1px solid #a7f3d0; border-radius:12px; padding:16px 20px; }
.privacy ul { margin: 0; padding-left: 20px; }
footer { color: var(--muted); font-size:.9rem; padding-top:30px; padding-bottom:40px; }
a { color: var(--accent); }
.log h2 { margin-top: 32px; }
.log h3 { margin: 16px 0 4px; font-size: 1rem; }
"""

PAGE_CSP = ("default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; "
            "connect-src 'none'; form-action 'none'; base-uri 'none'")


def page(title, body, extra_head=""):
    return """<!DOCTYPE html>
<html lang="en-AU">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="%s">
  <meta name="referrer" content="no-referrer">
  <title>%s</title>
%s
  <style>%s</style>
</head>
<body>
%s
</body>
</html>
""" % (PAGE_CSP, esc(title), extra_head, PAGE_STYLE, body)


def feedback_html(site):
    url = site.get("feedback_url")
    if not url and os.environ.get("GITHUB_REPOSITORY"):
        # Built on GitHub: point at this repository's Issues page automatically.
        url = "https://github.com/%s/issues/new/choose" % os.environ["GITHUB_REPOSITORY"]
    links = []
    if url:
        links.append('<a href="%s" rel="noopener">report it on the feedback page</a>' % esc(url))
    if site.get("feedback_email"):
        links.append('email <a href="mailto:%s">%s</a>' % (esc(site["feedback_email"]), esc(site["feedback_email"])))
    if not links:
        return ""
    return ("<h2 id=\"feedback\">Found a problem or have an idea?</h2>\n<p>Please %s. "
            "Say which program, which device and browser, and what happened. "
            "<strong>Never include student or staff names, or attach real school files.</strong></p>"
            % " or ".join(links))


def app_card(app):
    latest = app["changelog"][0]
    notes = "".join("<li>%s</li>" % esc(n) for n in latest["notes"])
    meta = "".join('<p class="meta"><strong>%s:</strong> %s</p>' % (label, esc(app[key]))
                   for label, key in [("For", "audience"), ("Devices", "devices"), ("Your data", "data_note")] if app[key])
    extras = [(pathlib.Path(e["file"]).name, e["label"]) for e in app["extra_downloads"]]
    if True:  # card on the website home page
        icon = "apps/%s/icons/icon-192.png" % esc(app["id"])
        actions = ('<a class="btn primary" href="apps/%s/">Open</a>'
                   '<a class="btn secondary" href="downloads/%s" download>Download file</a>'
                   % (esc(app["id"]), esc(app["download_name"])))
        actions += "".join('<a class="btn secondary" href="downloads/%s" download>%s</a>' % (esc(f), esc(l)) for f, l in extras)
    return """
  <article class="card" id="%s">
    <div class="card-head"><img src="%s" alt="">
      <div><h3>%s</h3><div class="version">Version %s</div></div></div>
    <p>%s</p>
    %s
    <details><summary>What's new in %s</summary><ul>%s</ul></details>
    <div class="actions">%s</div>
  </article>""" % (esc(app["id"]), icon, esc(app["name"]), esc(app["version"]), esc(app["description"]),
                   meta, esc(app["version"]), notes, actions)


PRIVACY_HTML = """
  <h2>Privacy</h2>
  <div class="privacy"><ul>
    <li>Everything you type or load (Compass exports, timetables, plans) stays on your device. Nothing is uploaded.</li>
    <li>The programs make no internet connections of their own: no analytics, tracking, cloud services, fonts or
      outside scripts. Each one has a security policy that tells the browser to block every outside request.</li>
    <li>Saved information (for example a remembered timetable) stays in that browser on that device. Each program
      that saves anything has a button to clear it. On shared devices, clear it before handing the device on.</li>
    <li>Treat any PDFs, documents or images you export like other confidential student records.</li>
  </ul></div>
"""


def home_page(config):
    site = config["site"]
    cards = "".join(app_card(a) for a in config["apps"])
    body = """<header>
  <div class="brand"><img src="icons/icon-192.png" alt=""><div><h1>%(name)s</h1>
    <p class="tagline">%(tagline)s</p></div></div>
  <p class="lead">%(intro)s</p>
  <div class="get">
    <a class="btn primary big" href="downloads/%(bundle)s" download>Download %(name)s</a>
    <a class="btn secondary big" href="#install">Install it as an app instead</a>
  </div>
  <p class="meta">One file with every program. Double-click it to open: nothing to unzip or install, and no internet needed.</p>
</header>
<main>
  <section class="grid" aria-label="Programs">%(cards)s
  </section>

  <h2 id="install">Or install it as an app (updates itself, works on iPad)</h2>
  <p>While you are online, install %(name)s from this page. It saves every program on your device. After that, open
  %(name)s from your Home Screen, Dock, Start menu or shelf with no internet and pick a program. Whenever you open it
  online, it quietly saves new versions and new programs, then offers to reload.</p>
  <div class="steps">
    <div class="step"><h3>iPad or iPhone (Safari)</h3><ol>
      <li>Tap <strong>Share</strong> (square with an arrow).</li>
      <li>Tap <strong>Add to Home Screen</strong>, then <strong>Add</strong>.</li></ol></div>
    <div class="step"><h3>Windows, Mac or Chromebook (Chrome or Edge)</h3><ol>
      <li>Click the <strong>install</strong> icon at the right of the address bar, or open the browser menu and choose
      <strong>Install %(name)s</strong> (Chrome: <strong>Cast, save and share &rarr; Install page as app</strong>).</li></ol></div>
    <div class="step"><h3>Mac (Safari)</h3><ol>
      <li>Choose <strong>File &rarr; Add to Dock</strong>.</li></ol></div>
    <div class="step"><h3>Or just download it</h3><p><strong>Download %(name)s</strong> gives you one file with every
      program. Double-click it to open. Works on Windows, Mac and Chromebook with nothing to install. Download it again
      to update. (iPads can't run downloaded files: use the Home Screen steps.)</p></div>
  </div>
  <p class="meta">Only need one program? Open it, then install it the same way to get it on its own.</p>
%(privacy)s
  %(feedback)s
</main>
<footer>
  <p><a href="changelog.html">Full change history</a></p>
  <p>%(name)s is free to use and provided as is. Always check generated plans and reports before relying on them.</p>
</footer>""" % {"name": esc(site["name"]), "tagline": esc(site["tagline"]), "intro": esc(site["intro"]),
                "bundle": BUNDLE_NAME, "cards": cards, "privacy": PRIVACY_HTML, "feedback": feedback_html(site)}
    head = head_links(site["theme_color"], site["short_name"], "icons/")
    return inject_head(page(site["name"] + ": " + site["tagline"], body), head, "./", "home page")


def changelog_page(config):
    site = config["site"]
    parts = ['<header><h1>%s change history</h1><p><a href="./">&larr; Back to all programs</a></p></header><main class="log">'
             % esc(site["name"])]
    for app in config["apps"]:
        parts.append("<h2>%s</h2>" % esc(app["name"]))
        for entry in app["changelog"]:
            parts.append("<h3>%s (%s)</h3><ul>%s</ul>" % (
                esc(entry["version"]), esc(entry.get("date", "")),
                "".join("<li>%s</li>" % esc(n) for n in entry["notes"])))
    parts.append("</main>")
    head = head_links(site["theme_color"], site["short_name"], "icons/")
    return inject_head(page(site["name"] + " change history", "\n".join(parts)), head, "./", "changelog")


def changelog_md(config):
    lines = ["# %s changelog" % config["site"]["name"], "",
             "Generated from `apps.json` by `tools/build.py`. Edit `apps.json`, not this file.", ""]
    for app in config["apps"]:
        lines += ["## %s" % app["name"], ""]
        for entry in app["changelog"]:
            lines += ["### %s (%s)" % (entry["version"], entry.get("date", ""))]
            lines += ["- " + n for n in entry["notes"]] + [""]
    return "\n".join(lines)


# ---------------------------------------------------------------- build

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))


def build_app(app, cached):
    out = DOCS / "apps" / app["id"]
    source = (ROOT / app["source"]).read_text(encoding="utf-8")
    write(out / "index.html", inject_head(source, head_links(app["theme_color"], app["short_name"], "icons/"),
                                          "../../", app["id"]))
    write(out / "manifest.webmanifest", manifest(
        app["name"], app["short_name"], (app["description"] + " " + app["data_note"]).strip(),
        app["theme_color"], app["background_color"]))
    for name in ICON_FILES:
        write(out / "icons" / name, (ICONS / app["id"] / name).read_bytes())
    cached += ["apps/%s/" % app["id"], "apps/%s/manifest.webmanifest" % app["id"]]
    cached += ["apps/%s/icons/%s" % (app["id"], n) for n in ICON_FILES]
    # Single-file download (no offline worker): the program file as it is.
    write(DOCS / "downloads" / app["download_name"], htmltools.refresh_script_hashes(source))
    for extra in app["extra_downloads"]:
        write(DOCS / "downloads" / pathlib.Path(extra["file"]).name, (ROOT / extra["file"]).read_bytes())


def build_bundle(config):
    programs = {a["id"]: (DOCS / "downloads" / a["download_name"]).read_text(encoding="utf-8") for a in config["apps"]}
    page_html = bundle.build(config, programs, lambda i: ICONS / i / "icon-192.png")
    problems = check_offline.check_html(BUNDLE_NAME, page_html)
    if problems:
        raise SystemExit("\n".join(problems))
    write(DOCS / "downloads" / BUNDLE_NAME, page_html)


def main():
    config = load_config()
    site = config["site"]
    ensure_icons(config)
    if DOCS.exists():
        shutil.rmtree(DOCS)
    DOCS.mkdir()
    write(DOCS / ".nojekyll", "")

    cached = ["./", "changelog.html", "manifest.webmanifest"] + ["icons/" + n for n in ICON_FILES]
    for app in config["apps"]:
        build_app(app, cached)
        print("built  %-20s v%s" % (app["id"], app["version"]))

    write(DOCS / "index.html", home_page(config))
    write(DOCS / "changelog.html", changelog_page(config))
    write(DOCS / "manifest.webmanifest", manifest(site["name"], site["short_name"], site["tagline"],
                                                  site["theme_color"], site["background_color"]))
    for name in ICON_FILES:
        write(DOCS / "icons" / name, (ICONS / "_site" / name).read_bytes())
    build_bundle(config)
    write(ROOT / "CHANGELOG.md", changelog_md(config))

    # One offline worker for everything; its name changes whenever any saved file changes.
    fingerprint = hashlib.sha256()
    for rel in sorted(cached):
        target = DOCS / rel / "index.html" if rel.endswith("/") else DOCS / rel
        fingerprint.update(rel.encode() + b"\0" + target.read_bytes())
    write(DOCS / "sw.js", SW_TEMPLATE
          .replace("__FINGERPRINT__", fingerprint.hexdigest()[:16])
          .replace("__APP_FILES__", json.dumps(cached, indent=2)))

    problems = check_offline.check(DOCS)
    if problems:
        print("\nOFFLINE CHECK FAILED:")
        for p in problems:
            print("  - " + p)
        sys.exit(1)
    print("offline check passed. Site is ready in docs/ (%d programs)" % len(config["apps"]))


if __name__ == "__main__":
    main()
