
import csv
import re

input_file = "data/KdramadatasetMDL_clean.csv"
output_file = "data/KdramadatasetMDL_clean.csv"

with open(input_file, "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fieldnames = list(reader.fieldnames)

if "ReleaseYear_clean" not in fieldnames:
    fieldnames.append("ReleaseYear_clean")

for row in rows:
    match = re.search(r"\b(19|20)\d{2}\b", row["Aired"])
    row["ReleaseYear_clean"] = match.group(0) if match else ""

with open(output_file, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print("Release year preprocessing completed!")
print("Total rows:", len(rows))
print("Missing years:", sum(not r["ReleaseYear_clean"] for r in rows))
print("2021 dramas:", sum(r["ReleaseYear_clean"] == "2021" for r in rows))
