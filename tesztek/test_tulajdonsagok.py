import math

import pytest

from motor.tulajdonsagok import (
    JELLEMZO_NEVEK, entropia, gyengesegek, jellemzo_vektor, jellemzok,
    karakterkeszlet, leet_vissza, szemelyes_talalatok, van_sorozat,
)


def tartalmaz(jelszo, resz, **kw):
    return any(resz in g for g in gyengesegek(jelszo, **kw))


class TestAlapok:
    def test_entropia(self):
        assert entropia("") == 0.0
        assert entropia("zzzz") == 0.0
        assert str(entropia("zzzz")) == "0.0"  # nem -0.0
        assert math.isclose(entropia("xyxy"), 1.0)

    def test_karakterkeszlet(self):
        assert karakterkeszlet("") == 0
        assert karakterkeszlet("abc") == 26
        assert karakterkeszlet("aB") == 52
        assert karakterkeszlet("a1") == 36
        assert karakterkeszlet("aB1#") == 94

    @pytest.mark.parametrize("j", ["xx1234yy", "QWERTZ", "9876", "hgfedcb"])
    def test_sorozat_van(self, j):
        assert van_sorozat(j)

    def test_sorozat_nincs(self):
        assert not van_sorozat("r8#Kw")

    def test_leet(self):
        assert leet_vissza("P@$$w0rd") == "password"
        assert leet_vissza("4DM1N") == "admin"


class TestJellemzok:
    def test_vektor_hossza(self):
        assert len(jellemzo_vektor("Proba12!")) == len(JELLEMZO_NEVEK) == 12

    def test_szamlalok(self):
        j = jellemzok("Xy7?")
        assert (j["hossz"], j["kisbetu"], j["nagybetu"], j["szamjegy"], j["kulonleges"]) == (4, 1, 1, 1, 1)
        assert j["egyedi_arany"] == 1.0

    def test_ures(self):
        j = jellemzok("")
        assert j["hossz"] == 0 and j["egyedi_arany"] == 0.0 and j["keresesi_ter"] == 0.0

    def test_jelzok(self):
        assert jellemzok("M4cska!")["gyakori_szo"] == 1
        assert jellemzok("r8#Kw2!pQz")["gyakori_szo"] == 0
        assert jellemzok("vmi1987")["evszam"] == 1
        assert jellemzok("okkk")["ismetles"] == 1


class TestGyengesegek:
    def test_rovid_a_beallitas_szerint(self):
        assert tartalmaz("Ab1!xyz", "túl rövid")
        assert not tartalmaz("Ab1!xyzQ", "túl rövid")
        assert tartalmaz("Ab1!xyzQ", "túl rövid", min_hossz=10)

    def test_tipusok(self):
        assert tartalmaz("38472915", "csak számjegy")
        assert tartalmaz("hegyivandor", "csak betű")
        assert tartalmaz("Tavaszi2019!", "évszám")
        assert tartalmaz("ab4567cd", "sort")
        assert tartalmaz("Wooow7!x", "háromszor")

    def test_alcazott_szo(self):
        assert tartalmaz("Sz1@!Xq9vB", "karaktercserével")

    def test_vegere_illesztett(self):
        assert tartalmaz("Kedvenc7", "végén")

    def test_szemelyes(self):
        assert szemelyes_talalatok("Bodri2015!", ("bodri", "Szeged")) == ["bodri"]
        assert szemelyes_talalatok("B0dri!", ("bodri",)) == ["bodri"]
        assert szemelyes_talalatok("valami", ("ab",)) == []   # túl rövid adatot nem nézünk
        assert tartalmaz("xBodri#91Lq", "személyes", szemelyes=("Bodri",))

    def test_eros_jelszo(self):
        assert gyengesegek("r8#Kw2!pQz7M") == []
