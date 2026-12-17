import csv
from copy import deepcopy
from shutil import copyfile

import pytest

from tools.qr_eval import dataset as ds


@pytest.fixture(scope="module")
def scanned():
    return ds.scan()


def copy_dataset(folder, rows):
    for row in rows:
        image = folder / row["image_path"]
        image.parent.mkdir(exist_ok=True, parents=True)
        copyfile(ds.ROOT / row["image_path"], image)
    with (folder / ds.CSV).open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=ds.COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def test_frozen_snapshot_matches_current_bytes(scanned):
    _, snapshot = scanned
    ds.verify(ds.load(ds.VERSIONS), snapshot)
    assert set(snapshot["splits"]) == set(ds.SPLITS)


def test_version_is_append_only(tmp_path, scanned):
    _, snapshot = scanned
    ds.freeze(tmp_path, snapshot, "test-1", "pin fixture")
    with pytest.raises(FileExistsError):
        ds.freeze(tmp_path, snapshot, "test-1", "accidental overwrite")
    with pytest.raises(ValueError):
        ds.freeze(tmp_path, snapshot, "../unsafe", "bad path")
    pinned = ds.load(tmp_path, "test-1")
    assert pinned["reason"] == "pin fixture"
    ds.verify(pinned, snapshot)


def test_image_only_change_is_detected_even_with_unchanged_csv(tmp_path, scanned):
    rows, _ = scanned
    copy_dataset(tmp_path, rows)
    _, before = ds.scan(tmp_path)
    image = tmp_path / rows[0]["image_path"]
    image.write_bytes(image.read_bytes() + b"changed")
    _, after = ds.scan(tmp_path)
    assert before["csv_sha256"] == after["csv_sha256"]
    assert ds.changes(before, after)["images"] == [rows[0]["case_id"]]
    assert not ds.changes(before, after)["labels"]
    with pytest.raises(ValueError, match="drift"):
        ds.verify(before, after)


def test_label_change_does_not_count_as_an_image_change(tmp_path, scanned):
    rows, before = deepcopy(scanned)
    sample = next(r for r in rows if r["expected_risk_level"] == "high")
    sample["expected_risk_level"] = "medium"
    copy_dataset(tmp_path, rows)
    _, after = ds.scan(tmp_path)
    assert ds.changes(before, after)["labels"] == [sample["case_id"]]
    assert not ds.changes(before, after)["images"]


@pytest.mark.parametrize("field", ["base_case_id", "image_path", "expected_raw_payload"])
def test_rejects_split_leakage(tmp_path, scanned, field):
    rows = deepcopy(scanned[0])
    dev, holdout = [next(r for r in rows if r["split"] == part and r["decode_expected"] == "success")
                    for part in ("development", "evaluation")]
    holdout[field] = dev[field]
    copy_dataset(tmp_path, rows)
    with pytest.raises(ValueError, match="split leakage"):
        ds.scan(tmp_path)


@pytest.mark.parametrize("key,value", [
    ("expected_context_match", "match"), ("expected_risk_level", "safe"),
    ("expected_payload_type", "new_type"), ("binary_label", "1"),
    ("split", "training"), ("expected_action", "execute"),
])
def test_rejects_contradictory_annotation(scanned, key, value):
    row = next(r for r in scanned[0] if r["expected_payload_type"] == "payment"
               and r["image_condition"] == "clean")
    with pytest.raises(ValueError):
        ds.validate_row({**row, key: value})


def test_bad_header_and_outside_paths_fail_safely(tmp_path, scanned):
    malformed = tmp_path / "malformed.csv"
    malformed.write_text("case_id,case_id\nbad,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="columns"):
        ds.scan(tmp_path, malformed)
    with pytest.raises(ValueError, match="outside"):
        ds.image_path(tmp_path, {**scanned[0][0], "image_path": "../elsewhere.png"})


def test_recorded_label_revision_is_distinct_from_later_demo_replacement():
    prior = ds.load(ds.VERSIONS, "i2-prior")
    qa = ds.load(ds.VERSIONS, "i2-qa")
    public = ds.load(ds.VERSIONS, "i2-public-1")
    revision = ds.changes(prior, qa)
    assert revision["labels"] == ["WEB-M02", "WEB-M02-LOWRES", "WEB-M02-PERSP"]
    assert revision["images"] == []
    correction = ds.changes(qa, public)
    assert correction["images"] == correction["labels"] == ["DEMO-01-EMBED"]
