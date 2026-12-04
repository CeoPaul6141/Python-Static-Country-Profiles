import json

import pytest

from pipeline import build


@pytest.fixture(scope="session")
def model():
    return build.build_model()


@pytest.fixture(scope="session")
def dist(model, tmp_path_factory):
    out = tmp_path_factory.mktemp("dist")
    build.write(*model, dist=out)
    return out


@pytest.fixture(scope="session")
def mar(dist):
    return json.loads((dist / "data" / "countries" / "MAR.json").read_text())
