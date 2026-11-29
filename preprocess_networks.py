
import csv
import os
from urllib.parse import quote

INPUT_FILE = "data/KdramadatasetMDL_clean.csv"
NETWORKS_FILE = "data/original_networks.csv"
RELATIONS_FILE = "data/drama_networks.csv"

networks = {}
relations = []

with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)

    for row in reader:
        drama_url = row["URL"]
        raw_value = row["Original Network"].strip()

        if not raw_value:
            continue

        names = [
            name.strip()
            for name in raw_value.split(",")
            if name.strip()
        ]

        for name in names:
            network_uri = (
                "https://example.org/kdrama/network/"
                + quote(name, safe="")
            )

            networks[network_uri] = name

            relations.append({
                "Network_URI": network_uri,
                "Drama_URL": drama_url
            })

os.makedirs("data", exist_ok=True)

with open(NETWORKS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Network_URI", "Network_Name"]
    )
    writer.writeheader()

    for uri, name in sorted(networks.items()):
        writer.writerow({
            "Network_URI": uri,
            "Network_Name": name
        })

with open(RELATIONS_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Network_URI", "Drama_URL"]
    )
    writer.writeheader()
    writer.writerows(relations)

unique_relations = set(
    (r["Network_URI"], r["Drama_URL"])
    for r in relations
)

print("Unique original networks:", len(networks))
print("Network-drama relationships:", len(relations))
print("Unique relationships:", len(unique_relations))
print("Duplicate relationships:", len(relations) - len(unique_relations))
