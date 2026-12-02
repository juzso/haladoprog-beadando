"""A védőháló, az elemző lánc, a tanácsadó és a generátor tesztjei.

A nyelvi modellt (Ollama) nem hívjuk meg, így a tesztek bárhol lefutnak.
"""
import random
import string

import numpy as np
import pytest
from catboost import CatBoostClassifier

from asszisztens import tanacsado as tan
from motor.elemzes import Beallitasok, Elemzo, teljes_lanc
from motor.generator import jelmondat
from motor.ngram import KarakterNgram
from motor.tulajdonsagok import jellemzo_vektor
from motor.vedohalo import kritikus_hiba


# ---------------------------------------------------------------- segédek
class MindigEros:
    """Szándékosan rossz osztályozó: mindenre 'erős'-t mond."""
    classes_ = np.array([0, 1, 2])

    def predict_proba(self, X):
        return np.array([[0.04, 0.16, 0.80]] * len(X))


class FixNgram:
    def meglepetes(self, jelszo):
        return 3.0


class HamisTanacsado:
    def __init__(self):
        self.promptok = []

    def ertekel(self, e):
        self.promptok.append(tan.osszefoglalo(e))
        return "OK"


@pytest.fixture
def rossz_elemzo():
    return Elemzo(FixNgram(), MindigEros())


@pytest.fixture(scope="module")
def kis_elemzo():
    rnd = random.Random(1)
    gyenge = ["123456", "password", "qwerty", "111111", "letmein", "alma", "szia123", "admin1"] * 6
    kozepes = [f"{rnd.choice(['Nyari', 'Kutya', 'Szeged', 'Summer'])}{rnd.randint(10, 99)}" for _ in range(45)]
    eros = ["".join(rnd.choice(string.ascii_letters + string.digits + "!#%&*")
                    for _ in range(rnd.randint(12, 16))) for _ in range(45)]
    jelszavak = gyenge + kozepes + eros
    y = [0] * len(gyenge) + [1] * len(kozepes) + [2] * len(eros)
    ngram = KarakterNgram().tanit(jelszavak)
    X = [jellemzo_vektor(j) + [ngram.meglepetes(j)] for j in jelszavak]
    osztalyozo = CatBoostClassifier(iterations=150, depth=4, random_seed=1, verbose=0,
                                    allow_writing_files=False).fit(X, y)
    return Elemzo(ngram, osztalyozo)


# ---------------------------------------------------------------- védőháló
@pytest.mark.parametrize("j", [
    "aaaaaaaaaaaa", "0000000000", "xyxyxyxyxy",
    "asdfghjkl", "abcdefg", "123456789", "987654",
    "password", "Jelszo2024", "P@ssw0rd!", "macska12", "admin123",
    "abc",
])
def test_kritikus(j):
    assert kritikus_hiba(j) is not None


@pytest.mark.parametrize("j", ["r8#Kw2!pQz7M", "Fecske-Malom42-Pipacs!", "tel58301947265",
                               "lovasvasutallomas", ""])
def test_nem_kritikus(j):
    assert kritikus_hiba(j) is None


def test_kritikus_szemelyes_adat():
    assert kritikus_hiba("Bence1998!", ("Bence", "1998")) is not None
    assert kritikus_hiba("Bence1998!") is None
    assert kritikus_hiba("Bence-Hajnal-Orgona-77", ("Bence",)) is None


# ---------------------------------------------------------------- lánc
def test_vedohalo_felulirja_a_modellt(rossz_elemzo):
    e = rossz_elemzo.elemez("aaaaaaaaaaaa")
    assert e.modell_szint == 2 and e.szint == 0 and e.felulbiralva
    assert e.gyengesegek[0].startswith("KRITIKUS")


def test_eros_marad_eros(rossz_elemzo):
    e = rossz_elemzo.elemez("r8#Kw2!pQz7M")
    assert e.szint == 2 and not e.szabalyok


def test_min_hossz_beallitas(rossz_elemzo):
    assert rossz_elemzo.elemez("r8#Kw2!pQz", Beallitasok(min_hossz=14)).szint == 1
    assert rossz_elemzo.elemez("r8#Kw2!pQz", Beallitasok(min_hossz=14, szigoru=True)).szint == 0


def test_szigoru_mod(rossz_elemzo):
    assert rossz_elemzo.elemez("r8#Kw2!pQz").szint == 2
    assert rossz_elemzo.elemez("r8#Kw2!pQz", Beallitasok(szigoru=True)).szint == 1
    szemelyes = Beallitasok(szigoru=True, szemelyes=("Bodri",))
    e = rossz_elemzo.elemez("xBodri#91LqWz7", szemelyes)
    assert e.szint == 0 and e.szemelyes_egyezes


def test_valodi_modell_kulonbseget_tesz(kis_elemzo):
    assert kis_elemzo.elemez("123456").szint < kis_elemzo.elemez("k7#Pq9!zLm2@Xv").szint


def test_eredmeny_mezok(kis_elemzo):
    e = kis_elemzo.elemez("Nyari2024!")
    assert e.hossz == 10 and e.szint in (0, 1, 2)
    assert 0 <= e.biztonsag <= 1
    assert abs(sum(e.valoszinusegek.values()) - 1) < 1e-6


@pytest.mark.parametrize("j", ["a", " ", "ő" * 30, "🔥🔥🔥🔥", "z" * 300])
def test_furcsa_bemenet(kis_elemzo, j):
    assert kis_elemzo.elemez(j).szint in (0, 1, 2)


def test_ngram_mentes_es_betoltes(tmp_path):
    m = KarakterNgram().tanit(["alma", "korte", "szilva2024"])
    m.ment(tmp_path / "n.json.gz")
    m2 = KarakterNgram.betolt(tmp_path / "n.json.gz")
    for j in ["alma", "xyz!", ""]:
        assert m2.meglepetes(j) == pytest.approx(m.meglepetes(j))


def test_mentett_modellek_betoltheto():
    e = Elemzo.betolt().elemez("Fecske-Malom42-Pipacs!")
    assert e.szint == 2


def test_ngram_gyakori_jelszo_kiszamithatobb():
    m = KarakterNgram().tanit(["password", "password1", "passw0rd", "pass123"] * 20)
    assert m.meglepetes("password") < m.meglepetes("x7#Qv!9Lz")
    for j in ["", "ismeretlen", "ö"]:
        assert 0 < m.meglepetes(j) < 50


# ---------------------------------------------------------------- tanácsadó
def test_a_jelszo_nem_jut_el_a_nyelvi_modellhez(rossz_elemzo):
    hamis = HamisTanacsado()
    jelszo = "TitkosZold2024!"
    _, szoveg = teljes_lanc(jelszo, rossz_elemzo, hamis, Beallitasok(szemelyes=("Zold",)))
    assert szoveg == "OK"
    assert jelszo not in hamis.promptok[0]
    assert "Zold" not in hamis.promptok[0]   # a személyes adat sem


def test_osszefoglalo_jelzi_a_felulbiralast(rossz_elemzo):
    s = tan.osszefoglalo(rossz_elemzo.elemez("qwertzuiop"))
    assert "decided by the safety rules" in s and "weak" in s and "CRITICAL" in s


@pytest.mark.parametrize("jelszo, beall", [
    ("abc", Beallitasok()), ("aaaaaaaaaaaa", Beallitasok()), ("qwertzuiop", Beallitasok()),
    ("P@ssw0rd!", Beallitasok()), ("Sz1@!Xq9vB", Beallitasok()), ("Kedvenc7", Beallitasok()),
    ("hegyivandor", Beallitasok()), ("38472915", Beallitasok()), ("Wooow7!x2019", Beallitasok()),
    ("Bence1998!", Beallitasok(szemelyes=("Bence", "1998"))),
    ("xBodri#91LqWz7", Beallitasok(szigoru=True, szemelyes=("Bodri",))),
    ("r8#Kw2!pQz", Beallitasok(min_hossz=14, szigoru=True)),
])
def test_minden_leiras_angolul_jut_a_modellhez(rossz_elemzo, jelszo, beall):
    s = tan.osszefoglalo(rossz_elemzo.elemez(jelszo, beall))
    assert not set(s) & set("áéíóöőúüűÁÉÍÓÖŐÚÜŰ"), s   # nem maradt magyar szöveg


def test_tartalek_szoveg_ha_nincs_ollama(rossz_elemzo, monkeypatch):
    def hiba(*a, **k):
        raise ConnectionError
    monkeypatch.setattr(tan.requests, "post", hiba)
    monkeypatch.setattr(tan.requests, "get", hiba)
    t = tan.Tanacsado()
    e = rossz_elemzo.elemez("123456")
    assert not t.elerheto()
    assert "not available" in t.ertekel(e)


def test_ertekeles_kontextus(rossz_elemzo, monkeypatch):
    kuldott = {}

    class Valasz:
        def raise_for_status(self):
            pass

        def json(self):
            return {"message": {"content": " Mert rövid. "}}

    def post(url, json, timeout):
        kuldott.update(url=url, json=json)
        return Valasz()

    monkeypatch.setattr(tan.requests, "post", post)
    e = rossz_elemzo.elemez("123456")
    assert tan.Tanacsado().ertekel(e) == "Mert rövid."
    uzenetek = kuldott["json"]["messages"]
    assert kuldott["url"].endswith("/api/chat")
    assert uzenetek[0]["role"] == "system" and "Length: 6" in uzenetek[0]["content"]
    assert uzenetek[-1]["role"] == "user" and "tips" in uzenetek[-1]["content"]
    assert all("123456" not in u["content"] for u in uzenetek)


# ---------------------------------------------------------------- generátor
def test_jelmondat():
    j = jelmondat(4, "-")
    assert j.count("-") == 3 and any(c.isdigit() for c in j) and not j[-1].isalnum()
    assert len({jelmondat() for _ in range(20)}) > 15