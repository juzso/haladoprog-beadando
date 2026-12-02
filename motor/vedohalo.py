"""Szabályalapú védőháló.

Az osztályozó csak abból tanul, amit a tanítóadatban látott, ezért ritka, de
nyilvánvalóan rossz jelszavakon (pl. "aaaaaaaaaaaa") tévedhet. Ilyenkor a
szabály felülírja a modell döntését.
"""
import re

from .tulajdonsagok import BILLENTYU_SOROK, GYAKORI_SZAVAK, leet_vissza, szemelyes_talalatok


def kritikus_hiba(jelszo: str, szemelyes: tuple = ()) -> str | None:
    """A kritikus hiba rövid leírása, vagy None, ha nincs ilyen."""
    if not jelszo:
        return None
    if len(jelszo) < 4:
        return "rendkívül rövid"

    if len(set(jelszo)) / len(jelszo) <= 0.3:
        return "szinte végig ugyanazokat a karaktereket ismétli"

    kis = jelszo.lower()
    if any(kis in sor or kis in sor[::-1] for sor in BILLENTYU_SOROK):
        return "egyetlen billentyűzet-, ábécé- vagy számsor"

    for valtozat in (kis, leet_vissza(jelszo)):
        betuk = re.sub(r"[^a-z]", "", valtozat)
        if betuk in GYAKORI_SZAVAK and len(jelszo) <= len(betuk) + 5:
            return "egy közismert szó, legfeljebb pár számmal vagy jellel kiegészítve"

    # személyes adat + legfeljebb 4 egyéb karakter (pl. Bence1998!)
    talalt = szemelyes_talalatok(jelszo, szemelyes)
    if talalt:
        maradek = []
        for valtozat in (kis, leet_vissza(jelszo)):
            for t in talalt:
                valtozat = valtozat.replace(t.lower(), "")
            maradek.append(len(valtozat))
        if min(maradek) <= 4:
            return "szinte csak a megadott személyes adataidból áll"
    return None
