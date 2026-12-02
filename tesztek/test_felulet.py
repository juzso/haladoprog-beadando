"""A Gradio-felület eseménykezelőinek tesztjei (böngésző és Ollama nélkül)."""
import pytest

import start
from asszisztens import tanacsado as tan


@pytest.fixture(autouse=True)
def nincs_ollama(monkeypatch):
    def hiba(*a, **k):
        raise ConnectionError
    monkeypatch.setattr(tan.requests, "post", hiba)
    monkeypatch.setattr(tan.requests, "get", hiba)


def test_felulet_felepul():
    assert start.felulet() is not None


def test_ures_jelszo():
    ki = start.elemzes("", 8, False, "")
    assert ki[0] is None and "Írj be" in ki[1]


def test_elemzes_es_ai():
    e, html, _, doboz = start.elemzes("Bence1998!", 8, False, "Bence, 1998")
    assert doboz["visible"] is True
    assert e.szint == 0 and "Gyenge" in html and "Bence1998!" not in html
    assert "not available" in start.ai_ertekeles(e)


def test_javaslat():
    j, info = start.uj_javaslat(4, "-", 8, False, "")
    assert j.count("-") == 3 and "erős" in info