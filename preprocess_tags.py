
import csv
import os
from urllib.parse import quote

INPUT_FILE = "data/KdramadatasetMDL_clean.csv"
TAGS_FILE = "data/tags.csv"
RELATIONS_FILE = "data/drama_tags.csv"

tags = {}
relations = []

with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)

    for row in reader:
        drama_url = row["URL"]
        tags_raw = row["Tags"].strip()

        if not tags_raw:
            continue

        # Remove the trailing Vote tags marker
        tags_raw = tags_raw.replace("(Vote tags)", "").strip()

        names = [
            name.strip()
            for name in tags_raw.split(",")
            if name.strip()
        ]

        for name in names:
            tag_uri = (
                "https://example.org/kdrama/tag/"
                + quote(name, safe="")
            )

            tags[tag_uri] = name

            relations.append({
                "Drama_URL": drama_url,
                "Tag_URI": tag_uri
            })

os.makedirs("data", exist_ok=True)

with open(TAGS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Tag_URI", "Tag_Name"]
    )
    writer.writeheader()

    for uri, name in sorted(tags.items()):
        writer.writerow({
            "Tag_URI": uri,
            "Tag_Name": name
        })

with open(RELATIONS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Drama_URL", "Tag_URI"]
    )
    writer.writeheader()
    writer.writerows(relations)

unique_relations = set(
    (r["Drama_URL"], r["Tag_URI"])
    for r in relations
)

print("Unique tags:", len(tags))
print("Drama-tag relationships:", len(relations))
print("Unique relationships:", len(unique_relations))
print("Duplicate relationships:", len(relations) - len(unique_relations))
