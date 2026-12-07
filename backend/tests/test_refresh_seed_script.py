import sys
from pathlib import Path

import pytest

from app.ors import LatLon, OrsError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import refresh_seed_commutes as script  # noqa: E402

SAMPLE = '''from app.models import Distances, Property

prop_results= [
    Property(
        neighborhood= "Alhambra",
        address= "88 S Garfield Ave",
        latitude= 1.5,
        longitude= -2.5,
        distances= Distances(
            stefan_work_minutes= 45,
            kim_work_minutes= 45,  # TODO: real minutes
            grocery_miles= 3,
        )
     ),
    Property(
        neighborhood= "Pasadena",
        address= "650 E Green St",
        latitude= 1.5,
        longitude= -2.5,
        distances= Distances(
            stefan_work_minutes= 5,
            kim_work_minutes= 5,  # TODO: real minutes
            grocery_miles= 3,
        )
    ),
]
'''


def test_rewrites_minutes_and_coords(fake_ors):
    fake_ors.geocode_results["88 S Garfield Ave, Alhambra, CA"] = LatLon(34.1, -118.1)
    fake_ors.geocode_results["650 E Green St, Pasadena, CA"] = LatLon(34.2, -118.2)
    fake_ors.matrix_result = [20, 33]

    text, summary = script.refresh_seed_text(SAMPLE, fake_ors)

    assert "stefan_work_minutes= 20," in text
    assert "kim_work_minutes= 33," in text
    assert "latitude= 34.1" in text and "longitude= -118.2" in text
    assert "TODO" not in text
    assert "grocery_miles= 3," in text
    assert len(summary) == 2


def test_no_route_raises(fake_ors):
    fake_ors.matrix_result = [20, None]

    with pytest.raises(script.RefreshError):
        script.refresh_seed_text(SAMPLE, fake_ors)


def test_geocode_failure_raises(fake_ors):
    fake_ors.geocode_results["88 S Garfield Ave, Alhambra, CA"] = OrsError("x")

    with pytest.raises(script.RefreshError):
        script.refresh_seed_text(SAMPLE, fake_ors)


def test_main_without_key_exits_nonzero_and_leaves_file(tmp_path, monkeypatch):
    data_copy = tmp_path / "data.py"
    data_copy.write_text(SAMPLE)
    monkeypatch.setattr(script, "DATA_PATH", data_copy)
    monkeypatch.setenv("RENTAL_SECRETS_FILE", str(tmp_path / "none.env"))
    monkeypatch.delenv("ORS_API_KEY", raising=False)

    assert script.main() == 1
    assert data_copy.read_text() == SAMPLE


def test_main_failure_leaves_file(tmp_path, monkeypatch, fake_ors):
    data_copy = tmp_path / "data.py"
    data_copy.write_text(SAMPLE)
    fake_ors.matrix_result = [20, None]
    monkeypatch.setattr(script, "DATA_PATH", data_copy)
    monkeypatch.setattr(script, "load_ors_api_key", lambda: "test-key")
    monkeypatch.setattr(script, "OrsClient", lambda key: fake_ors)

    assert script.main() == 1
    assert data_copy.read_text() == SAMPLE


def test_main_writes_temp_copy(tmp_path, monkeypatch, fake_ors):
    data_copy = tmp_path / "data.py"
    data_copy.write_text(SAMPLE)
    monkeypatch.setattr(script, "DATA_PATH", data_copy)
    monkeypatch.setattr(script, "load_ors_api_key", lambda: "test-key")
    monkeypatch.setattr(script, "OrsClient", lambda key: fake_ors)

    assert script.main() == 0
    assert "stefan_work_minutes= 25," in data_copy.read_text()
