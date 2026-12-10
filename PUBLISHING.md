# Publishing Generate4U on GitHub Pages (first time)

About 20 minutes. Free. You don't need to install Python or use a command line: GitHub builds the site
for you every time you save a change.

## 1–2. Account and repository
You've already made these. The website address will be `https://<account>.github.io/<repository>/`, using
your GitHub account name and the repository name. The repository must be **Public** for free GitHub Pages.
It holds only the programs, never student data.

## 3. Upload the files
**Easiest reliable way: GitHub Desktop** (desktop.github.com).
1. In GitHub Desktop: **File → Clone repository**, pick the new repository, choose a folder.
2. Copy **everything** from the `Generate4U` folder in this zip into that folder, *including* the hidden
   `.github` folder and `.gitignore` (on Mac press Cmd+Shift+. in Finder to see hidden files; on Windows
   tick View → Hidden items).
3. Back in GitHub Desktop, type a summary such as "First release", click **Commit to main**, then
   **Push origin**.

*Alternative (browser only):* on the repository page click **uploading an existing file** and drag the
files in. Check afterwards that `.github/workflows/publish.yml` is there; some browsers skip hidden
folders. If it's missing, create it with **Add file → Create new file**, type the name
`.github/workflows/publish.yml`, and paste the contents in.

## 4. Turn on GitHub Pages
1. In the repository: **Settings → Pages**.
2. Under **Build and deployment → Source**, choose **GitHub Actions**.
3. Go to the **Actions** tab. If the "Build and publish" run hasn't started, click it, then
   **Run workflow**. Wait for the green tick (about a minute).
4. Your site is at `https://<account>.github.io/<repository>/` (also shown in Settings → Pages).
   Share that one link: people install Generate4U from it, or download Generate4U.html and double-click it.

## 5. Turn on bug reports
**Settings → General → Features**: make sure **Issues** is ticked. The site's "Found a problem?" link
points at the repository's Issues page automatically, with forms that remind people never to include
student or staff details.

Prefer email as well (or instead)? Edit `apps.json` on github.com (pencil icon), set
`"feedback_email": "your.address@example.com"`, and commit. Use a shared or project address rather than a
personal one, because it will be public.

## 6. Check it
1. Open the site and install Generate4U (see the steps on the site).
2. Turn off Wi-Fi, open the installed Generate4U and open each program: they should all work.
3. Click **Download Generate4U**, double-click the file, and open each program from its menu.
4. Optional: in Chrome, press F12 → **Network** while using a program. Every request is to your own
   `github.io` address; there are none to anywhere else.

## Before you share it widely
- Ask your school or the Department whether there's a policy on staff publishing tools, and whether
  any of the programs should carry a disclaimer (the site already says to check generated plans).
- Choose a licence if you want others to reuse the code (Settings → add a `LICENSE` file; for example MIT).
  The bundled libraries keep their own licences (listed in each program).
- Learning Walks is listed as version 1.0.0 because it had no version number before. Change it in
  `apps.json` if you'd prefer another.
- The IEP & BSP Planner is built from its own source folder (`source/plan-generator/`). Its build writes
  `builds/plan-generator/iep-generator.html`, which the site uses like any other program.
