"""Tests for the chest pain code count, on made-up records."""

from scripts import check_chest_pain_codes as check


def _record(painloc, painexer, relrest, cp, length=check.VALUES_PER_RECORD):
    values = ["0"] * (length - 1) + ["name"]
    values[4:7] = [painloc, painexer, relrest]
    values[8] = cp
    return " ".join(values)


def test_counts_symptoms_for_each_code_and_skips_unusable_records():
    payload = "\n".join(
        [
            _record("1", "1", "1", "4"),
            _record("1", "1", "1", "4"),
            _record("0", "1", "1", "3"),
            _record("0", "0", "0", "1"),
            _record("1", "-9", "1", "2"),
            _record("1", "1", "1", "-9"),
            _record("1", "1", "1", "2", length=75),
        ]
    ).encode()

    assert check.count_symptoms(payload) == {(4, 3): 2, (3, 2): 1, (1, 0): 1}
