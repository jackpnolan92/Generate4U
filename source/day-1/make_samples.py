#!/usr/bin/env python3
"""Make the made-up sample data for Day 1.   python3 source/day-1/make_samples.py

Every student in these files is invented. The attendance files are the same made-up Compass-style
exports used by the Attendance Tracker (IDs SAM1000 to SAM1255). This script adds, for the same
students, testing data (NAPLAN and PAT), support plans and adjustments, and 2027 class lists,
including 32 new Year 7 students for 2027 who have no attendance or testing history yet.
The output is the same every time it runs.
"""
import csv
import pathlib
import random

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE / "sample-data"
ATTENDANCE = DATA / "Attendance 2024-2026 (SAMPLE).csv"

rng = random.Random(2027)

FIRST = ["Ava", "Noah", "Mia", "Leo", "Isla", "Oliver", "Zara", "Jack", "Ruby", "Eli", "Chloe", "Max",
         "Aisha", "Lucas", "Hannah", "Mateo", "Grace", "Kai", "Lily", "Ethan", "Priya", "Sam", "Nina", "Tom",
         "Amelia", "Arjun", "Willow", "Harvey", "Layla", "Finn", "Maya", "Hugo", "Sienna", "Ned", "Lucy", "Jasper"]
LAST = ["Nguyen", "Smith", "Patel", "Kelly", "Rossi", "Chen", "Brown", "Singh", "Walsh", "Costa", "Murphy",
        "Ali", "Taylor", "Young", "Garcia", "Zhang", "Xu", "Ellis", "Wilson", "Papadopoulos", "Tran", "Khan"]

ADJUSTMENTS = {
    "Cognitive": ["Chunk tasks into short steps", "Pre-teach key vocabulary", "Instructions given verbally and in writing",
                  "Extra time for tasks and assessments", "Reduced number of questions, same skills",
                  "Worked examples to refer to", "Check for understanding before starting independent work",
                  "Reader for assessments", "Scaffolded note-taking templates"],
    "Social/Emotional": ["Access to a calm space with a time-out card", "Check-in with a trusted adult at the start of the day",
                         "Warning before transitions and changes to routine", "Seat away from high-traffic areas",
                         "Movement breaks", "Choice of working alone or with a chosen partner",
                         "Quiet, private redirection (avoid public correction)", "Visual timetable for the day"],
    "Sensory": ["Seat near the front, facing the teacher", "Teacher to face the class when speaking (lip reading)",
                "Enlarged print (A3) for handouts", "Noise-cancelling headphones for independent work",
                "Captions on all videos", "Use of FM system in class"],
    "Physical": ["Use of laptop for extended writing", "Rest breaks during practical lessons",
                 "Lift pass", "Modified PE activities as per physio advice", "Extra time to move between classes"],
}
NOTES = {
    "Cognitive": ["Diagnosed learning difficulty in reading (dyslexia). Responds well to audio texts.",
                  "Working memory difficulties. Give one instruction at a time.",
                  "Speech pathology report on file. Speaks well but written work lags behind."],
    "Social/Emotional": ["Autistic. Finds unstructured time hard; library at lunch is a safe space.",
                         "Anxiety: may refuse to present in front of the class. Offer to present to the teacher only.",
                         "ADHD. Medication taken at home. Fidget tool allowed.",
                         "Escalates when publicly corrected. Use the agreed time-out card."],
    "Sensory": ["Hearing aid in left ear. Sit to the student's left.", "Low vision: needs enlarged print and good lighting."],
    "Physical": ["Type 1 diabetes. May need to eat or test in class; action plan with first aid.",
                 "Cerebral palsy affecting fine motor skills. Typing preferred over handwriting."],
}
CONTACTS = ["Learning Support Leader", "Year Level Coordinator", "Wellbeing team", "Disability Inclusion lead",
            "Student Support Services"]


def read_attendance():
    rows = list(csv.DictReader(open(ATTENDANCE, newline="", encoding="utf-8")))
    students = {}
    for r in rows:
        s = students.setdefault(r["ID Code"], {"id": r["ID Code"], "name": r["Student"], "years": {}})
        s["years"][int(r["Year"])] = {"level": int(r["Year Level"]), "form": r["Form"], "pct": float(r["Class %"])}
    return students


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def main():
    students = read_attendance()
    # Each student gets a hidden "ability" so their NAPLAN and PAT results tell the same story.
    for s in students.values():
        s["z"] = rng.gauss(0, 1)
        latest = max(s["years"])
        s["latest"] = latest
        s["level26"] = s["years"][latest]["level"] + (2026 - latest)

    # New Year 7s for 2027: no history at this school yet.
    used = {s["name"] for s in students.values()}
    for i in range(32):
        while True:
            name = "%s, %s" % (rng.choice(LAST), rng.choice(FIRST))
            if name not in used:
                used.add(name)
                break
        sid = "SAM%d" % (1256 + i)
        students[sid] = {"id": sid, "name": name, "years": {}, "z": rng.gauss(0, 1), "latest": None, "level26": 6,
                         "new": True}

    # ---- Testing: NAPLAN (March, Years 7 and 9) and PAT (November) -------------------------------
    naplan = []
    domains = [("Reading", 0), ("Writing", -10), ("Spelling", 0), ("Grammar and Punctuation", -5), ("Numeracy", 5)]
    for year in (2025, 2026):
        for s in sorted(students.values(), key=lambda x: x["id"]):
            info = s["years"].get(year)
            if not info or info["level"] not in (7, 9):
                continue
            base = 540 if info["level"] == 7 else 580
            for domain, shift in domains:
                score = round(base + shift + 70 * (0.8 * s["z"] + 0.6 * rng.gauss(0, 1)))
                cut = {7: (450, 520, 610), 9: (490, 560, 650)}[info["level"]]
                level = ("Needs additional support" if score < cut[0] else "Developing" if score < cut[1]
                         else "Strong" if score < cut[2] else "Exceeding")
                naplan.append({"Student": s["name"], "ID Code": s["id"], "Year Level": "%02d" % info["level"],
                               "Test": "NAPLAN %d" % year, "Domain": domain, "Date": "%d-03-12" % year,
                               "Scale Score": score, "Proficiency Level": level})
    write("NAPLAN 2025-2026 (SAMPLE).csv", naplan)

    pat = []
    for s in sorted(students.values(), key=lambda x: x["id"]):
        info = s["years"].get(2026)
        if not info or info["level"] == 12:
            continue
        for test, base in (("PAT Reading", 128), ("PAT Maths", 125)):
            pct = clamp(round(100 * phi(0.85 * s["z"] + 0.5 * rng.gauss(0, 1))), 1, 99)
            stanine = 1 + sum(pct >= c for c in (4, 11, 23, 40, 60, 77, 89, 96))
            scale = round(base + (info["level"] - 7) * 3.5 + (pct - 50) * 0.28, 1)
            pat.append({"Student": s["name"], "ID Code": s["id"], "Year Level": "%02d" % info["level"],
                        "Test": test, "Test Date": "2026-11-%02d" % rng.choice((3, 4, 5, 10, 11)),
                        "Scale Score": scale, "Stanine": stanine, "Percentile": pct})
    write_pat_workbook("PAT 2026 (SAMPLE).xlsx", pat)

    # ---- Support plans and classroom adjustments (one row per student who has something) ----------
    plans = []
    for s in sorted(students.values(), key=lambda x: x["id"]):
        if s["level26"] >= 12:
            continue  # leaving at the end of 2026
        att = s["years"].get(2026, {}).get("pct", 92)
        risk = -s["z"] * 0.8 + (90 - att) / 10 + rng.gauss(0, 1)
        if risk < 1.0 and rng.random() > 0.06:
            continue
        category = rng.choices(list(ADJUSTMENTS), weights=(5, 4, 1, 1))[0]
        iep = risk > 1.6 or category in ("Sensory", "Physical")
        bsp = category == "Social/Emotional" and rng.random() < 0.55
        safety = bsp and rng.random() < 0.35
        level = rng.choices(["QDTP", "Supplementary", "Substantial", "Extensive"], weights=(3, 5, 3, 1))[0]
        if not iep and level in ("Substantial", "Extensive"):
            level = "Supplementary"
        adj = rng.sample(ADJUSTMENTS[category], k=rng.randint(2, 4))
        if rng.random() < 0.3:
            other = rng.choice([c for c in ADJUSTMENTS if c != category])
            adj.append(rng.choice(ADJUSTMENTS[other]))
        plans.append({"Student": s["name"], "ID Code": s["id"],
                      "Year Level": "%02d" % (s["level26"] if not s.get("new") else 6),
                      "IEP": "Yes" if iep else "No", "BSP": "Yes" if bsp else "No",
                      "Safety Plan": "Yes" if safety else "No",
                      "NCCD Level": level, "NCCD Category": category,
                      "Classroom Adjustments": "; ".join(adj),
                      "Key Contact": rng.choice(CONTACTS),
                      "Plan Review Date": "2027-%02d-%02d" % (rng.choice((2, 3)), rng.randint(1, 28)) if (iep or bsp) else "",
                      "Notes": (("Transition from primary school: " if s.get("new") else "") + rng.choice(NOTES[category]))
                      if rng.random() < 0.75 else ""})
    write("Support plans and adjustments (SAMPLE).csv", plans)

    # ---- Compass Chronicle entries export (same columns as Compass; names as "First Last") ----------
    chron, entry = [], 500000
    staff = ["Learning Support Leader", "Year Level Coordinator", "Wellbeing Officer", "Classroom Teacher"]
    def first_last(name):
        last, first = [x.strip() for x in name.split(",", 1)]
        return first + " " + last
    def add(s, category, when, overview, details, author):
        nonlocal_entry[0] += 1
        info = s["years"].get(2026, {})
        chron.append({"Form Group": info.get("form", ""), "Student Name": first_last(s["name"]), "Display Code": s["id"],
                      "Gender": "", "Year Level": "%02d" % info["level"] if info else "06", "House": "", "Campus": "Main",
                      "Category": category, "Recorded": when, "Occurred": when, "ParentId": "", "Overview": overview,
                      "Details": details, "Original Publisher": author, "Rating": "", "EntryId": nonlocal_entry[0],
                      "Group Activity": "", "Group Activity Id": "", "Comment Count": 0, "Comments": "",
                      "Attachments": "", "Acknowledgement Status": ""})
    nonlocal_entry = [entry]
    by_id = {r["ID Code"]: r for r in plans}
    for s in sorted(students.values(), key=lambda x: x["id"]):
        if s.get("new") or s["level26"] >= 12:
            continue
        r = by_id.get(s["id"])
        if r:
            if r["IEP"] == "Yes":
                add(s, "IEP", "%02d/02/2026 3:30 PM" % rng.randint(9, 27), "IEP Term 1 2026 written with family",
                    "Goals: " + "; ".join(rng.sample(["read and summarise a short text independently",
                                                     "use a planner to start tasks on time",
                                                     "ask for help using the agreed signal",
                                                     "complete numeracy tasks with fewer prompts"], 2)) + ".", rng.choice(staff[:2]))
                add(s, "IEP", "%02d/08/2026 3:30 PM" % rng.randint(3, 28), "IEP review Term 3 2026",
                    rng.choice(["Good progress on goals; continue.", "Partial progress; goals updated for Term 4."]), staff[0])
            if r["BSP"] == "Yes":
                add(s, "Behaviour Support Plan", "%02d/03/2026 1:10 PM" % rng.randint(2, 27), "BSP in place",
                    "Known triggers: " + rng.choice(["unstructured time", "loud spaces", "public correction"]) +
                    ". Use the agreed time-out card and calm space.", staff[2])
            if r["Safety Plan"] == "Yes":
                add(s, "Safety Plan", "%02d/03/2026 9:00 AM" % rng.randint(2, 27), "Safety Plan reviewed with family",
                    "Plan held by the wellbeing team. Read before the first lesson.", staff[2])
            add(s, "Classroom Adjustments", "%02d/02/2026 4:00 PM" % rng.randint(9, 27), "Adjustments shared with teachers",
                r["Classroom Adjustments"], staff[0])
            if rng.random() < 0.5:
                add(s, "Student Support Group", "%02d/%02d/2026 4:00 PM" % (rng.randint(1, 28), rng.choice((5, 9))),
                    "SSG meeting with family", "Plan reviewed. Next SSG next term.", staff[1])
        for _ in range(max(0, int(rng.gauss(1.2, 1.5)))):
            add(s, rng.choice(["Behaviour - Disruptive", "Behaviour - Positive Recognition", "Behaviour - Positive Recognition",
                               "Parent Communication", "Behaviour - Unsafe"]),
                "%02d/%02d/2026 11:%02d AM" % (rng.randint(1, 28), rng.randint(2, 11), rng.randint(0, 59)),
                "Entry recorded", "Made-up entry for testing.", staff[3])
    write("Chronicle entries 2026 (SAMPLE).csv", chron)

    # ---- 2027 class lists: home groups plus English and Maths classes for each year level --------
    classes = []
    for level in range(7, 13):
        cohort = sorted((s for s in students.values() if s["level26"] + 1 == level), key=lambda x: x["name"])
        for i, s in enumerate(cohort):
            classes.append({"Class": "%02d%s" % (level, "ABCD"[i % 4]), "Student": s["name"], "ID Code": s["id"],
                            "Year Level": "%02d" % level})
        shuffled = cohort[:]
        rng.shuffle(shuffled)
        for subject in ("English", "Maths"):
            rng.shuffle(shuffled)
            for i, s in enumerate(shuffled):
                classes.append({"Class": "%02d %s %d" % (level, subject, i % 4 + 1), "Student": s["name"],
                                "ID Code": s["id"], "Year Level": "%02d" % level})
    write("Class lists 2027 (SAMPLE).csv", classes)


def phi(x):
    import math
    return 0.5 * (1 + math.erf(x / 2 ** 0.5))


def write_pat_workbook(name, rows):
    """Like the ACER export schools use: one tab per subject and year level (tab names are not consistent),
    each with Family name, Given name, Percentile and Username."""
    import datetime
    import openpyxl
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    tab_names = {("PAT Maths", 7): "Maths - 7", ("PAT Maths", 8): "maths - year 8", ("PAT Maths", 9): "Maths - year 9",
                 ("PAT Maths", 10): "Maths - year 10", ("PAT Maths", 11): "Maths - Year 11",
                 ("PAT Reading", 7): "Reading - 7", ("PAT Reading", 8): "Reading - year 8", ("PAT Reading", 9): "reading - year 9",
                 ("PAT Reading", 10): "Reading - year 10", ("PAT Reading", 11): "Reading - Yr 11"}
    for (test, level), tab in tab_names.items():
        ws = wb.create_sheet(tab)
        ws.append(["Family name", "Given name", "Percentile", "Username"])
        for r in sorted((r for r in rows if r["Test"] == test and int(r["Year Level"]) == level), key=lambda r: r["Student"]):
            last, first = [x.strip() for x in r["Student"].split(",", 1)]
            ws.append([last, first, r["Percentile"], (last[:5] + first[0]).lower() + r["ID Code"][-3:]])
    fixed = datetime.datetime(2026, 12, 1)
    wb.properties.created = wb.properties.modified = fixed
    wb.save(DATA / name)
    print("%s: %d rows" % (name, len(rows)))


def write(name, rows):
    with open(DATA / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("%s: %d rows" % (name, len(rows)))


if __name__ == "__main__":
    main()
