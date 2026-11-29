
import csv
import os
from urllib.parse import quote

INPUT_FILE = "data/KdramadatasetMDL_clean.csv"
GENRES_FILE = "data/genres.csv"
RELATIONS_FILE = "data/drama_genres.csv"

genres = {}
relations = []

with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)

    for row in reader:
        drama_url = row["URL"]
        genres_raw = row["Genres"].strip()

        if not genres_raw:
            continue

        names = [
            name.strip()
            for name in genres_raw.split(",")
            if name.strip()
        ]

        for name in names:
            genre_uri = (
                "https://example.org/kdrama/genre/"
                + quote(name, safe="")
            )

            genres[genre_uri] = name

            relations.append({
                "Drama_URL": drama_url,
                "Genre_URI": genre_uri
            })

os.makedirs("data", exist_ok=True)

with open(GENRES_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Genre_URI", "Genre_Name"]
    )
    writer.writeheader()

    for uri, name in sorted(genres.items()):
        writer.writerow({
            "Genre_URI": uri,
            "Genre_Name": name
        })

with open(RELATIONS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Drama_URL", "Genre_URI"]
    )
    writer.writeheader()
    writer.writerows(relations)

unique_relations = set(
    (r["Drama_URL"], r["Genre_URI"])
    for r in relations
)

print("Unique genres:", len(genres))
print("Drama-genre relationships:", len(relations))
print("Unique relationships:", len(unique_relations))
print("Duplicate relationships:", len(relations) - len(unique_relations))
