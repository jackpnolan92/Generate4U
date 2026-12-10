# Generate4U

Free offline programs for Victorian schools, in one package.

| Program | Single file | Version |
|---|---|---|
| Classroom Starters | `builds/maths-starters/` | 2.0.0 |
| Student Profiles | `builds/student-profiles/` | 1.3.0 |
| Learning Walks | `builds/learning-walks/` | 1.0.0 |
| Generate4U IEP & BSP Planner | `builds/plan-generator/` (built from `source/plan-generator/`) | 1.3.1 |
| Adjust Me | `builds/adjust-me/` (built from `source/adjust-me/`) | 1.0.0 |
| Attendance Tracker | `builds/attendance-tracker/` | 1.0.0 |
| Day 1 | `builds/day-1/` (built from `source/day-1/`) | 1.0.0 |

People get everything in one of two ways:
- **Install Generate4U** from the website (Add to Home Screen on iPad, the install icon in Chrome or Edge).
  That saves every program on the device. After that, everything opens with **no internet**. When it's
  opened online, it picks up new versions and new programs, then offers to reload.
- **Download Generate4U**: one file, `Generate4U.html`, with every program and a menu. Double-click to open. Nothing to unzip or install.

**Privacy rule for every program:** nothing a person types or loads ever leaves their device. Each page has
a Content-Security-Policy that makes the browser block every request to another website. The only network
use is Generate4U fetching its own files from its own site. See `PRIVACY.md`.

## Where things are

```
apps.json               The list of programs: names, versions, descriptions, change notes
builds/<id>/            Each program as ONE self-contained HTML file (what the site serves and Generate4U.html contains)
source/<id>/            Optional developer source for a program; its own build writes builds/<id>/...
assets/icons/           Icons (made automatically for new programs; swap in your own PNGs any time)
tools/build.py          Builds the website into docs/ (GitHub runs it on every change)
tools/check_offline.py  Fails the build if any page could contact another website
.github/                Issue forms (problem report, idea) and the build-and-publish workflow
PUBLISHING.md           First-time setup on GitHub Pages
RELEASING.md            Releasing a new version, and adding a new program
```

## Try it on your own computer

```
pip install pillow        # only needed the first time a program has no icons
python3 tools/build.py
cd docs && python3 -m http.server 8000
```
Then open http://localhost:8000. Offline install works on `localhost` and on HTTPS sites.
