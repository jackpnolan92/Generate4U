# Generate4U privacy and offline design

Generate4U's programs are for Victorian schools and can handle student information. They are built so that
information never leaves the device.

**What runs where**
- The website only serves the programs' own files. It has no server code, database, accounts, cookies,
  analytics or tracking. GitHub Pages keeps standard web server logs of page visits (IP address and page
  requested), as any website does; it never sees anything typed or loaded into a program.
- Everything a person types or loads (Compass exports, timetables, plan details) is processed in their
  browser on their device and is never sent anywhere.

**How that is enforced**
- Each program page has a Content-Security-Policy with `default-src 'none'` and `connect-src 'none'`, so
  the browser blocks any request to another website, and any attempt by the page to send data, even if
  such code were added by mistake.
- The one Generate4U offline worker only stores and serves the program's own files, ignores all other requests,
  and never handles data a person enters.
- `tools/check_offline.py` runs on every build and fails it if any page could load from or connect to
  another site.

**What is stored on the device**
- The program files themselves (for offline use).
- Student Profiles: manual tracking counts, in that browser only. "Clear all saved data" removes them.
- Learning Walks: the timetable, only if the user ticks "Remember this timetable on this device".
  "Forget saved timetable" removes it.
- Classroom Starters stores nothing.
- Attendance Tracker stores nothing.
- Day 1: the data it has read from imported files, only if the user ticks "Remember the imported data on
  this device". "Clear everything" removes it, along with Day 1's flag settings.
- Every program keeps its saved data under its own names, so one program's "clear" button never touches another's.
- PDFs, images and spreadsheets people export go to their Downloads folder and should be handled as confidential records.

**Shared devices:** use the program's clear button before handing a device on. Uninstalling the app and
clearing the site's data in browser settings also removes everything it stored.
