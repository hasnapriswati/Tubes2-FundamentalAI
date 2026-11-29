
from pathlib import Path

files = [
    "ontology/kdrama.ttl",
    "output/drama.ttl",
    "output/actors.ttl",
    "output/directors.ttl",
    "output/screenwriters.ttl",
    "output/genres.ttl",
    "output/tags.ttl",
    "output/content_ratings.ttl",
    "output/networks.ttl",
    "output/platforms.ttl",
]

output_file = Path("output/kdrama_kg.ttl")

combined = []

for file in files:
    path = Path(file)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file}")

    content = path.read_text(encoding="utf-8-sig")
    combined.append(f"\n# Source: {file}\n")
    combined.append(content)

    print(f"Added: {file}")

output_file.write_text(
    "\n".join(combined),
    encoding="utf-8"
)

print("\nRDF merge completed!")
print("Output:", output_file)
print("File size:", output_file.stat().st_size, "bytes")
