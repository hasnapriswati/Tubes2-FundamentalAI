
import csv
import os
from urllib.parse import quote

INPUT_FILE = "data/KdramadatasetMDL_clean.csv"
RATINGS_FILE = "data/content_ratings.csv"
RELATIONS_FILE = "data/drama_content_ratings.csv"

ratings = {}
relations = []

with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)

    for row in reader:
        drama_url = row["URL"]
        rating_name = row["Content Rating"].strip()

        if not rating_name:
            continue

        rating_uri = (
            "https://example.org/kdrama/content-rating/"
            + quote(rating_name, safe="")
        )

        ratings[rating_uri] = rating_name

        relations.append({
            "Drama_URL": drama_url,
            "ContentRating_URI": rating_uri
        })

os.makedirs("data", exist_ok=True)

with open(RATINGS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["ContentRating_URI", "ContentRating_Name"]
    )
    writer.writeheader()

    for uri, name in sorted(ratings.items()):
        writer.writerow({
            "ContentRating_URI": uri,
            "ContentRating_Name": name
        })

with open(RELATIONS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Drama_URL", "ContentRating_URI"]
    )
    writer.writeheader()
    writer.writerows(relations)

print("Unique content ratings:", len(ratings))
print("Drama-rating relationships:", len(relations))
print("Unique relationships:", len(set(
    (r["Drama_URL"], r["ContentRating_URI"])
    for r in relations
)))
