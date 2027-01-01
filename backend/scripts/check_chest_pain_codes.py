"""Compare UCI's stored chest pain codes with the symptoms recorded beside them.

Usage, from backend/: python -m scripts.check_chest_pain_codes

Three of the four hospitals recorded whether the pain was in the chest, came with
effort, and went away with rest. Typical angina means all three, atypical angina
two, and non-anginal pain one. The Cleveland data doesn't include these columns.
See docs/adr/0003-chest-pain-codes.md.
"""

from collections import Counter

from app.utils.dataset_fetch import fetch_verified_csv_bytes

BASE_URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/heart-disease/"
RAW_FILES = {
    "hungarian.data": (
        "b8e4bbd06b9bf9ec831c992ba397639f22815e525c43b489e1a6e75b3be29a75"
    ),
    "switzerland.data": (
        "fe1618a50ec2fc99f57ec1ca3fa93bd1fcad93b9daf92d49704476e3a3e4d0b2"
    ),
    "long-beach-va.data": (
        "16d44b28ccb139d07509ee17f22c51fcd568caea8beb607d1503e4a679133353"
    ),
}
VALUES_PER_RECORD = 76
# Zero-based positions of painloc, painexer, relrest, and cp in heart-disease.names.
SYMPTOM_COLUMNS = (4, 5, 6)
CODE_COLUMN = 8


def count_symptoms(payload: bytes) -> Counter:
    """Count (code, number of symptoms) pairs, skipping records with missing values."""
    counts: Counter = Counter()
    record: list[str] = []
    for value in payload.decode("latin-1").split():
        record.append(value)
        if value != "name":
            continue
        if len(record) == VALUES_PER_RECORD:
            symptoms = [record[column] for column in SYMPTOM_COLUMNS]
            code = record[CODE_COLUMN]
            if code in {"1", "2", "3", "4"} and set(symptoms) <= {"0", "1"}:
                counts[int(code), symptoms.count("1")] += 1
        record = []
    return counts


def main() -> None:
    """Print one table for each hospital and one for all of them."""
    total: Counter = Counter()
    for name, sha256 in RAW_FILES.items():
        counts = count_symptoms(
            fetch_verified_csv_bytes(BASE_URL + name, expected_sha256=sha256)
        )
        total += counts
        print_table(name, counts)
    print_table("all three", total)


def print_table(title: str, counts: Counter) -> None:
    """Show how many patients with each code had 0, 1, 2, or 3 symptoms."""
    print(f"\n{title}\ncode  none  one   two   three")
    for code in range(1, 5):
        print(f"{code:<4}", *(f"{counts[code, n]:>5}" for n in range(4)))


if __name__ == "__main__":
    main()
