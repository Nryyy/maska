import sys
from pathlib import Path

import pytest

from maska import Masker
from maska.recognizers import model_available

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eval"))


@pytest.fixture(scope="session")
def masker() -> Masker:
    """Regex + pymorphy3, no spaCy: fast and deterministic."""
    return Masker(ner=False)


@pytest.fixture(scope="session")
def ner_masker() -> Masker:
    if not model_available("uk_core_news_lg"):
        pytest.skip("uk_core_news_lg is not installed")
    return Masker(ner=True)
