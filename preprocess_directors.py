
import csv
import os
import re
from urllib.parse import quote

INPUT_FILE = "data/KdramadatasetMDL_clean.csv"
DIRECTORS_FILE = "data/directors.csv"
RELATIONS_FILE = "data/drama_directors.csv"

directors = {}
relations = []

with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)

    for row in reader:
        drama_url = row["URL"]
        director_names = row["Directors"].strip()

        if not director_names:
            continue

        names = [
            name.strip()
            for name in director_names.split(",")
            if name.strip()
        ]

        for name in names:
            director_uri = (
                "https://example.org/kdrama/director/"
                + quote(name, safe="")
            )

            directors[director_uri] = name

            relations.append({
                "Drama_URL": drama_url,
                "Director_URI": director_uri
            })

os.makedirs("data", exist_ok=True)

with open(DIRECTORS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Director_URI", "Director_Name"]
    )
    writer.writeheader()

    for uri, name in sorted(directors.items()):
        writer.writerow({
            "Director_URI": uri,
            "Director_Name": name
        })

with open(RELATIONS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Drama_URL", "Director_URI"]
    )
    writer.writeheader()
    writer.writerows(relations)

print("Unique directors:", len(directors))
print("Drama-director relationships:", len(relations))
print("Unique relationships:", len(set(
    (r["Drama_URL"], r["Director_URI"])
    for r in relations
)))
