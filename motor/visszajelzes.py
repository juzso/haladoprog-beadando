"""A felhasználói visszajelzések mentése és összesítése.

A jelszót NEM mentjük: csak a modell és a felhasználó szerinti szintet,
a hosszt és az időpontot.
"""
import csv
from datetime import datetime
from pathlib import Path

ALAP_FAJL = Path(__file__).resolve().parent.parent / "adat" / "visszajelzesek.csv"
OSZLOPOK = ["idopont", "hossz", "modell_szint", "vegso_szint", "felhasznalo_szint", "megjegyzes"]


def ment(hossz: int, modell_szint: int, vegso_szint: int, felhasznalo_szint: int,
         megjegyzes: str = "", fajl: Path | None = None) -> None:
    fajl = Path(fajl or ALAP_FAJL)
    fajl.parent.mkdir(parents=True, exist_ok=True)
    uj = not fajl.exists()
    with fajl.open("a", newline="", encoding="utf-8") as f:
        iro = csv.DictWriter(f, fieldnames=OSZLOPOK)
        if uj:
            iro.writeheader()
        iro.writerow({
            "idopont": datetime.now().isoformat(timespec="seconds"),
            "hossz": hossz,
            "modell_szint": modell_szint,
            "vegso_szint": vegso_szint,
            "felhasznalo_szint": felhasznalo_szint,
            "megjegyzes": megjegyzes.strip()[:300],
        })


def osszesites(fajl: Path | None = None) -> dict:
    fajl = Path(fajl or ALAP_FAJL)
    if not fajl.exists():
        return {"db": 0, "egyetertes": None}
    with fajl.open(encoding="utf-8") as f:
        sorok = list(csv.DictReader(f))
    if not sorok:
        return {"db": 0, "egyetertes": None}
    egyezik = sum(s["vegso_szint"] == s["felhasznalo_szint"] for s in sorok)
    return {"db": len(sorok), "egyetertes": egyezik / len(sorok)}
