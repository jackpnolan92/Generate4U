# Releasing updates and adding programs

Every change saved to `main` rebuilds and republishes the site (watch it in the **Actions** tab). Installed
copies of Generate4U pick up the change next time they're opened online and show a "new version is ready" bar.
The one-file download, `Generate4U.html`, is rebuilt at the same time.

## Add a new program (about 5 minutes, all on github.com)

1. **Upload the program.** It must be one self-contained `.html` file (see the rules below).
   On github.com: **Add file → Upload files**. Drag the file in, then edit the path box at the top so it
   reads `builds/<short-id>/`, for example `builds/reading-groups/Reading Groups.html`. Commit.
2. **Add it to `apps.json`.** Open `apps.json` → pencil icon. Copy this block into the `"apps"` list (after
   the last `}` of the previous program, with a comma between them) and fill it in:

   ```json
   {
     "id": "reading-groups",
     "name": "Reading Groups",
     "version": "1.0.0",
     "description": "One or two sentences on what it does.",
     "source": "builds/reading-groups/Reading Groups.html",
     "audience": "Primary teachers",
     "devices": "Windows, Mac, Chromebook, iPad",
     "data_note": "Nothing is saved.",
     "theme_color": "#9333ea",
     "changelog": [
       {"version": "1.0.0", "date": "2026-12", "notes": ["First release."]}
     ]
   }
   ```
   Only `id`, `name`, `version`, `description`, `source` and `changelog` are required. The `id` uses lower-case
   letters, numbers and dashes, and becomes the web address (`.../apps/reading-groups/`). Leave out
   `theme_color` and the icon gets a default colour. The icon shows the program's initials (set
   `"icon_text": "RG"` to choose them).
3. **Commit.** The site, the one-file download, the changelog and the program's icon are all made for you. If the Actions run
   turns red, open it: the last lines say exactly what to fix.

## Release a new version of a program

1. Upload the new file over the old one in `builds/<id>/` (same file name).
2. In `apps.json`, change that program's `"version"` and add a new entry at the **top** of its `"changelog"` with
   the same version. The build refuses to run if these don't match. Use 1.3.0 → 1.3.1 for fixes, 1.4.0 for new
   features, 2.0.0 for big changes.
3. Commit.

## Rules every program must follow

- **One self-contained HTML file.** All scripts, styles, fonts and images are inside it. A program with developer
  source in several files keeps that in `source/<id>/`, and its own build script writes the single file into
  `builds/<id>/`.
- **A Content-Security-Policy `<meta>` tag** with `default-src 'none'` and `connect-src 'none'`. The build adds only
  what the website needs (`'self'` for icons, manifest and the offline worker) and updates script hashes itself.
- **Saved data uses its own names.** Every program is served from the same website, so anything kept in browser
  storage must use keys that start with the program's id (for example `reading-groups-settings`), and its
  "clear data" button must only remove its own keys. Reserved: `generate4u.draft.v1` and `generate4u.branding.v1`
  belong to the IEP & BSP Planner; `learningWalks.*` to Learning Walks; `student-profiles*` to Student Profiles.
- **No real student or staff data, school names or timetables** in the file or the repository. Test with made-up
  data. `.gitignore` blocks `.csv`, `.xlsx` and `.pdf` files as a safety net (except the made-up sample timetable).

## Undo a bad release
Revert the last commit (on github.com: open the commit → "..." → **Revert**; in GitHub Desktop: History →
right-click → **Revert changes in commit**). The site republishes the previous version and devices update back to it.
