
import csv
import os
from urllib.parse import quote

INPUT_FILE = "data/KdramadatasetMDL_clean.csv"
PLATFORMS_FILE = "data/streaming_platforms.csv"
RELATIONS_FILE = "data/drama_platforms.csv"

platforms = {}
relations = []

with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)

    for row in reader:
        drama_url = row["URL"]
        raw_value = row["Watch Platforms"].strip()

        if not raw_value:
            continue

        names = [
            name.strip()
            for name in raw_value.split(",")
            if name.strip()
        ]

        for name in names:
            platform_uri = (
                "https://example.org/kdrama/platform/"
                + quote(name, safe="")
            )

            platforms[platform_uri] = name

            relations.append({
                "Platform_URI": platform_uri,
                "Drama_URL": drama_url
            })

with open(PLATFORMS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Platform_URI", "Platform_Name"]
    )
    writer.writeheader()

    for uri, name in sorted(platforms.items()):
        writer.writerow({
            "Platform_URI": uri,
            "Platform_Name": name
        })

with open(RELATIONS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Platform_URI", "Drama_URL"]
    )
    writer.writeheader()
    writer.writerows(relations)

unique_relations = set(
    (r["Platform_URI"], r["Drama_URL"])
    for r in relations
)

print("Unique streaming platforms:", len(platforms))
print("Platform-drama relationships:", len(relations))
print("Unique relationships:", len(unique_relations))
print("Duplicate relationships:", len(relations) - len(unique_relations))
