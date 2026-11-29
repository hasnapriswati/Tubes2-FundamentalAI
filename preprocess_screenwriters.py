
import csv
import os
from urllib.parse import quote

INPUT_FILE = "data/KdramadatasetMDL_clean.csv"
SCREENWRITERS_FILE = "data/screenwriters.csv"
RELATIONS_FILE = "data/drama_screenwriters.csv"

screenwriters = {}
relations = []

with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)

    for row in reader:
        drama_url = row["URL"]
        names_raw = row["Screenwriters"].strip()

        if not names_raw:
            continue

        names = [
            name.strip()
            for name in names_raw.split(",")
            if name.strip()
        ]

        for name in names:
            screenwriter_uri = (
                "https://example.org/kdrama/screenwriter/"
                + quote(name, safe="")
            )

            screenwriters[screenwriter_uri] = name

            relations.append({
                "Drama_URL": drama_url,
                "Screenwriter_URI": screenwriter_uri
            })

os.makedirs("data", exist_ok=True)

with open(SCREENWRITERS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Screenwriter_URI", "Screenwriter_Name"]
    )
    writer.writeheader()

    for uri, name in sorted(screenwriters.items()):
        writer.writerow({
            "Screenwriter_URI": uri,
            "Screenwriter_Name": name
        })

with open(RELATIONS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Drama_URL", "Screenwriter_URI"]
    )
    writer.writeheader()
    writer.writerows(relations)

unique_relations = set(
    (r["Drama_URL"], r["Screenwriter_URI"])
    for r in relations
)

print("Unique screenwriters:", len(screenwriters))
print("Drama-screenwriter relationships:", len(relations))
print("Unique relationships:", len(unique_relations))
print("Duplicate relationships:", len(relations) - len(unique_relations))
