
import gzip
import shutil
from pathlib import Path

# Location of our datasets
dataset_folder = Path("Datasets")

# Dataset filenames
files = [
    "com-dblp.ungraph.txt.gz",
    "com-amazon.ungraph.txt.gz"
]

# Extract each dataset
for filename in files:

    compressed_file = dataset_folder / filename

    extracted_file = dataset_folder / filename.removesuffix(".gz")

    print(f"Extracting {filename}...")

    with gzip.open(compressed_file, "rb") as source:
        with open(extracted_file, "wb") as destination:
            shutil.copyfileobj(source, destination)

    print(f"Successfully extracted: {extracted_file}")

print("\nAll datasets extracted successfully!")
