"""Jelszó-tulajdonságok: számszerű jellemzők a gépi tanuláshoz és
emberi nyelvű gyengeség-leírások a tanácsadónak.
"""
import math
import re
from collections import Counter

# Gyakori karaktercserék (pl. P@ssw0rd -> password)
LEET_TABLA = str.maketrans({"@": "a", "4": "a", "3": "e", "1": "i",
                            "0": "o", "$": "s", "5": "s", "7": "t", "8": "b"})

# Billentyűzet-, ábécé- és számsorok, amelyekből a "kényelmes" jelszavak készülnek
BILLENTYU_SOROK = (
    "1234567890", "qwertyuiop", "qwertzuiop", "asdfghjkl", "yxcvbnm", "zxcvbnm",
    "abcdefghijklmnopqrstuvwxyz",
)

# Gyakori szavak (magyar és angol) – a lista bővíthető
GYAKORI_SZAVAK = (
    "password", "jelszo", "jelszavam", "titkos", "admin", "qwerty", "login",
    "welcome", "letmein", "iloveyou", "monkey", "dragon", "sunshine", "princess",
    "football", "master", "hello", "szia", "szeretlek", "szerelem", "alma",
    "barack", "macska", "kutya", "cica", "maci", "budapest", "magyar", "foci",
    "tavasz", "nyar", "osz", "tel",
)

EVSZAM = re.compile(r"(19|20)\d{2}")
ISMETLES = re.compile(r"(.)\1{2,}")


def leet_vissza(jelszo: str) -> str:
    """Kisbetűsít és visszafejti a gyakori karaktercseréket."""
    return jelszo.lower().translate(LEET_TABLA)


def entropia(jelszo: str) -> float:
    """Shannon-entrópia bitben (a karakterek eloszlása alapján)."""
    if not jelszo:
        return 0.0
    n = len(jelszo)
    h = -sum(db / n * math.log2(db / n) for db in Counter(jelszo).values())
    return abs(h)  # -0.0 helyett 0.0


def karakterkeszlet(jelszo: str) -> int:
    """A jelszóban előforduló karaktercsoportok összmérete."""
    meret = 0
    if re.search(r"[a-z]", jelszo):
        meret += 26
    if re.search(r"[A-Z]", jelszo):
        meret += 26
    if re.search(r"\d", jelszo):
        meret += 10
    if re.search(r"[^A-Za-z0-9]", jelszo):
        meret += 32
    return meret


def van_sorozat(jelszo: str, min_hossz: int = 4) -> bool:
    """Van-e benne legalább min_hossz hosszú billentyűzet-/ábécé-/számsorozat."""
    kis = jelszo.lower()
    for sor in BILLENTYU_SOROK:
        for irany in (sor, sor[::-1]):
            if any(irany[i:i + min_hossz] in kis for i in range(len(irany) - min_hossz + 1)):
                return True
    return False


def van_gyakori_szo(jelszo: str) -> bool:
    valtozat = leet_vissza(jelszo)
    return any(szo in valtozat for szo in GYAKORI_SZAVAK)


def jellemzok(jelszo: str) -> dict:
    """Számszerű jellemzők az osztályozónak."""
    n = len(jelszo)
    keszlet = karakterkeszlet(jelszo)
    return {
        "hossz": n,
        "kisbetu": sum(c.islower() for c in jelszo),
        "nagybetu": sum(c.isupper() for c in jelszo),
        "szamjegy": sum(c.isdigit() for c in jelszo),
        "kulonleges": sum(not c.isalnum() for c in jelszo),
        "egyedi_arany": len(set(jelszo)) / n if n else 0.0,
        "entropia": entropia(jelszo),
        "keresesi_ter": n * math.log2(keszlet) if keszlet else 0.0,
        "sorozat": int(van_sorozat(jelszo)),
        "ismetles": int(bool(ISMETLES.search(jelszo))),
        "evszam": int(bool(EVSZAM.search(jelszo))),
        "gyakori_szo": int(van_gyakori_szo(jelszo)),
    }


JELLEMZO_NEVEK = tuple(jellemzok("x"))


def jellemzo_vektor(jelszo: str) -> list:
    j = jellemzok(jelszo)
    return [j[nev] for nev in JELLEMZO_NEVEK]


def szemelyes_talalatok(jelszo: str, szemelyes: tuple = ()) -> list:
    """Melyik megadott személyes adat (név, évszám, kedvenc...) szerepel a jelszóban.

    A felhasználó által megadott adatokat csak itt, helyben használjuk.
    """
    kis, leet = jelszo.lower(), leet_vissza(jelszo)
    talalt = []
    for adat in szemelyes:
        a = adat.strip().lower()
        if len(a) >= 3 and (a in kis or a in leet):
            talalt.append(adat.strip())
    return talalt


def gyengesegek(jelszo: str, min_hossz: int = 8, szemelyes: tuple = ()) -> list:
    """Emberi nyelvű gyengeség-leírások. A tanácsadó ezeket kapja, a jelszót soha."""
    lista = []
    if len(jelszo) < min_hossz:
        lista.append(f"túl rövid ({min_hossz} karakternél kevesebb)")
    elif len(jelszo) < max(12, min_hossz + 4):
        lista.append("elfogadható hosszú, de hosszabb is lehetne")
    if jelszo.isalpha():
        lista.append("csak betűket tartalmaz")
    if jelszo.isdigit():
        lista.append("csak számjegyeket tartalmaz")
    if not re.search(r"[^A-Za-z0-9]", jelszo):
        lista.append("nincs benne speciális karakter")
    if re.search(r"[a-z]", jelszo) and not re.search(r"[A-Z]", jelszo):
        lista.append("nincs benne nagybetű")
    if EVSZAM.search(jelszo):
        lista.append("évszámnak tűnő számot tartalmaz")
    if van_sorozat(jelszo):
        lista.append("billentyűzet-, ábécé- vagy számsort tartalmaz")
    if ISMETLES.search(jelszo):
        lista.append("ugyanaz a karakter háromszor vagy többször egymás után")
    kis = jelszo.lower()
    if any(szo in kis for szo in GYAKORI_SZAVAK):
        lista.append("közismert szót tartalmaz")
    elif van_gyakori_szo(jelszo):
        lista.append("közismert szót tartalmaz, csak karaktercserével álcázva")
    if re.search(r"[A-Za-z]+[0-9!@#$%^&*.]{1,3}$", jelszo):
        lista.append("szó után néhány szám/jel a végén (kiszámítható minta)")
    if szemelyes_talalatok(jelszo, szemelyes):
        lista.append("a megadott személyes adataid közül tartalmaz valamit")
    return lista
