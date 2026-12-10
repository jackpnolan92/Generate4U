"""Make Generate4U.html: ONE file holding every program, with a menu. Double-click to open; no internet.

Each program is stored inside the file as text and shown in a full-window frame when chosen. Programs stay
open in the background while you switch, so work isn't lost by going back to the menu.
"""
import base64
import html
import json

# The menu page's own policy. Programs open inside it and also keep their own stricter policies.
# 'unsafe-eval' is needed by Classroom Starters (Alpine.js). connect-src 'none' still blocks all network use.
BUNDLE_CSP = ("default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval'; style-src 'unsafe-inline'; "
              "img-src data: blob:; font-src data:; media-src data: blob:; connect-src 'none'; "
              "form-action 'none'; base-uri 'none'; object-src 'none'")

STYLE = """
:root { --ink:#1f2937; --muted:#4b5563; --line:#e5e7eb; --bg:#f8fafc; --accent:#312e81; }
* { box-sizing: border-box; }
html, body { height: 100%; margin: 0; }
body { font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; color:var(--ink); background:var(--bg); }
#menu { max-width: 1080px; margin: 0 auto; padding: 32px 20px 40px; }
.brand { display:flex; align-items:center; gap:16px; margin-bottom: 12px; }
.brand img { width:64px; height:64px; border-radius:14px; }
h1 { font-size: 2.1rem; line-height:1.1; margin: 0; }
.tagline { margin:4px 0 0; color: var(--muted); }
.lead { color: var(--muted); max-width: 48rem; }
.grid { display:grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 18px; margin-top: 22px; }
.card { background:#fff; border:1px solid var(--line); border-radius:14px; padding:20px; display:flex; flex-direction:column; gap:10px; text-align:left; font:inherit; color:inherit; cursor:pointer; }
.card:hover { border-color: var(--accent); box-shadow: 0 4px 16px rgba(49,46,129,.12); }
.card:focus-visible { outline: 3px solid #f59e0b; outline-offset: 2px; }
.head { display:flex; gap:14px; align-items:center; }
.head img { width:56px; height:56px; border-radius:12px; }
.head strong { font-size:1.12rem; display:block; }
.version { color: var(--muted); font-size: .9rem; }
.open { margin-top:auto; align-self:flex-start; background:var(--accent); color:#fff; border-radius:8px; padding:8px 16px; font-weight:600; }
.note { margin-top: 28px; font-size:.93rem; color: var(--muted); }
.privacy { background:#ecfdf5; border:1px solid #a7f3d0; border-radius:12px; padding:12px 18px; margin-top: 24px; font-size:.95rem; }
#bar { display:none; position:fixed; top:0; left:0; right:0; height:44px; background:var(--accent); color:#fff; align-items:center; gap:12px; padding:0 12px; z-index:2; }
#bar button { background:#fff; color:var(--accent); border:0; border-radius:6px; padding:6px 12px; font:inherit; font-weight:600; cursor:pointer; }
#bar span { font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
iframe { position:fixed; top:44px; left:0; width:100%; height:calc(100% - 44px); border:0; background:#fff; display:none; }
body.in-app #menu { display:none; }
body.in-app #bar { display:flex; }
"""

SCRIPT = """
(function () {
  "use strict";
  var frames = {};
  var names = {};
  var bar = document.getElementById("bar");
  var title = document.getElementById("bar-title");
  function show(id) {
    Object.keys(frames).forEach(function (k) { frames[k].style.display = k === id ? "block" : "none"; });
    document.body.classList.toggle("in-app", !!id);
    if (id) { title.textContent = names[id]; document.title = names[id] + " \\u2013 Generate4U"; frames[id].focus(); }
    else { document.title = "Generate4U"; }
  }
  function open(id, name) {
    names[id] = name;
    if (!frames[id]) {
      var f = document.createElement("iframe");
      f.title = name;
      f.setAttribute("allow", "fullscreen; clipboard-write");
      f.srcdoc = JSON.parse(document.getElementById("program-" + id).textContent);
      document.body.appendChild(f);
      frames[id] = f;
    }
    show(id);
  }
  Array.prototype.forEach.call(document.querySelectorAll("[data-program]"), function (b) {
    b.addEventListener("click", function () { open(b.getAttribute("data-program"), b.getAttribute("data-name")); });
  });
  document.getElementById("back").addEventListener("click", function () { show(null); });
  window.addEventListener("beforeunload", function (e) {
    if (Object.keys(frames).length) { e.preventDefault(); e.returnValue = ""; }
  });
})();
"""


def esc(t):
    return html.escape(str(t), quote=True)


def data_png(path):
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def embed(text):
    """Program HTML as a JSON string that can sit safely inside a <script type="application/json"> block."""
    return json.dumps(text, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")


def build(config, program_html, icon_path):
    """program_html: {id: html}. icon_path(id or '_site') -> path to a 192px PNG."""
    site = config["site"]
    cards, blobs = [], []
    for app in config["apps"]:
        cards.append("""
    <button type="button" class="card" data-program="%s" data-name="%s">
      <span class="head"><img src="%s" alt=""><span><strong>%s</strong><span class="version">Version %s</span></span></span>
      <span>%s</span>
      <span class="open">Open</span>
    </button>""" % (esc(app["id"]), esc(app["name"]), data_png(icon_path(app["id"])), esc(app["name"]),
                    esc(app["version"]), esc(app["description"])))
        blobs.append('<script type="application/json" id="program-%s">%s</script>' % (
            esc(app["id"]), embed(program_html[app["id"]])))
    return """<!DOCTYPE html>
<html lang="en-AU">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="%(csp)s">
<meta name="referrer" content="no-referrer">
<title>Generate4U</title>
<link rel="icon" href="%(icon)s">
<style>%(style)s</style>
</head>
<body>
<div id="menu">
  <div class="brand"><img src="%(icon)s" alt=""><div><h1>%(name)s</h1><p class="tagline">%(tagline)s</p></div></div>
  <p class="lead">Choose a program. Everything works with no internet, and nothing you type or load leaves this computer.</p>
  <div class="grid">%(cards)s
  </div>
  <div class="privacy">Privacy: student and staff information stays on this device. These programs never connect to
  the internet. Exported PDFs and documents go to your Downloads folder: treat them as confidential records.</div>
  <p class="note">For new versions, download Generate4U again from the website you got it from. On an iPad, install
  Generate4U from the website instead (Safari, Share, Add to Home Screen).</p>
</div>
<div id="bar"><button type="button" id="back">&larr; All programs</button><span id="bar-title"></span></div>
%(blobs)s
<script>%(script)s</script>
</body>
</html>
""" % {"csp": BUNDLE_CSP, "icon": data_png(icon_path("_site")), "style": STYLE, "name": esc(site["name"]),
       "tagline": esc(site["tagline"]), "cards": "".join(cards), "blobs": "\n".join(blobs), "script": SCRIPT}
