
import csv
import re

input_file = "data/KdramadatasetMDL.csv"
output_file = "data/KdramadatasetMDL_clean.csv"

def extract_number(value):
    if not value or not value.strip():
        return ""

    match = re.search(r"\d+(?:\.\d+)?", value.replace(",", ""))
    return match.group(0) if match else ""

with open(input_file, "r", encoding="utf-8-sig", newline="") as infile:
    reader = csv.DictReader(infile)
    rows = list(reader)
    fieldnames = reader.fieldnames

for row in rows:
    row["Episodes_clean"] = (
    str(int(float(row["Episodes"])))
    if row["Episodes"].strip()
    else "")
    row["Score_clean"] = extract_number(row["Score"])
    row["Ranked_clean"] = extract_number(row["Ranked"])
    row["Popularity_clean"] = extract_number(row["Popularity"])
    row["Watchers_clean"] = extract_number(row["Watchers"])

new_fields = fieldnames + [
    "Episodes_clean",
    "Score_clean",
    "Ranked_clean",
    "Popularity_clean",
    "Watchers_clean"
]

with open(output_file, "w", encoding="utf-8-sig", newline="") as outfile:
    writer = csv.DictWriter(outfile, fieldnames=new_fields)
    writer.writeheader()
    writer.writerows(rows)

print("Preprocessing completed!")
print("Total records:", len(rows))
print("Output:", output_file)

for column in [
    "Episodes_clean",
    "Score_clean",
    "Ranked_clean",
    "Popularity_clean",
    "Watchers_clean"
]:
    missing = sum(not row[column] for row in rows)
    print(f"{column}: {missing} missing values")
