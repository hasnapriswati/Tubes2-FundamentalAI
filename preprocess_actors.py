
import csv
from urllib.parse import quote

input_file = "data/KdramadatasetMDL_clean.csv"
actors_file = "data/actors.csv"
relations_file = "data/drama_actors.csv"

actor_base = "https://example.org/kdrama/actor/"

unique_actors = {}
drama_actor_relations = []

with open(input_file, "r", encoding="utf-8-sig", newline="") as infile:
    reader = csv.DictReader(infile)

    for row in reader:
        drama_url = row["URL"].strip()
        cast = row["Cast"].strip()

        if not cast:
            continue

        actor_names = cast.split(",")

        for name in actor_names:
            actor_name = name.strip()

            if not actor_name:
                continue

            actor_uri = actor_base + quote(actor_name, safe="")

            unique_actors[actor_uri] = actor_name

            drama_actor_relations.append({
                "Drama_URL": drama_url,
                "Actor_URI": actor_uri
            })

with open(actors_file, "w", encoding="utf-8-sig", newline="") as outfile:
    writer = csv.DictWriter(
        outfile,
        fieldnames=["Actor_URI", "Actor_Name"]
    )
    writer.writeheader()

    for uri, name in sorted(unique_actors.items()):
        writer.writerow({
            "Actor_URI": uri,
            "Actor_Name": name
        })

with open(relations_file, "w", encoding="utf-8-sig", newline="") as outfile:
    writer = csv.DictWriter(
        outfile,
        fieldnames=["Drama_URL", "Actor_URI"]
    )
    writer.writeheader()
    writer.writerows(drama_actor_relations)

print("Actor preprocessing completed!")
print("Unique actors:", len(unique_actors))
print("Drama-actor relationships:", len(drama_actor_relations))
print("Output:", actors_file, "and", relations_file)
