"""Erős, de megjegyezhető jelmondat-javaslatok (helyben, a secrets modullal)."""
import secrets

SZAVAK = (
    "ablak", "bagoly", "csiga", "dinnye", "erdo", "fecske", "gomba", "hajnal",
    "iranytu", "jegesmedve", "kakukk", "lampas", "malom", "napraforgo", "orgona",
    "paprika", "rozmaring", "sarkany", "tulipan", "ugorka", "vitorla", "zongora",
    "borostyan", "cseresznye", "delibab", "felho", "galamb", "hegyorom", "kalapacs",
    "levendula", "mokus", "patak", "rakpart", "szelmalom", "teknos", "villamos",
    "zuzmara", "harang", "kemence", "lepke", "mezei", "nadas", "osveny", "pipacs",
)
JELEK = "!#%&*+-=?@"


def jelmondat(szoszam: int = 4, elvalaszto: str = "-") -> str:
    """Pl. 'Fecske-Malom7-Pipacs-Zongora!'.

    44 szó, 4 szó esetén kb. 22 bit csak a szóválasztásból, plusz a szám, a jel
    és a helyük – a hossz miatt az osztályozó is erősnek látja.
    """
    szavak = [secrets.choice(SZAVAK).capitalize() for _ in range(szoszam)]
    hova = secrets.randbelow(szoszam)
    szavak[hova] += str(secrets.randbelow(90) + 10)
    jelek = JELEK.replace(elvalaszto, "")  # a záró jel ne legyen azonos az elválasztóval
    return elvalaszto.join(szavak) + secrets.choice(jelek)