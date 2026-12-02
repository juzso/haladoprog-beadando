from dataclasses import dataclass, field
from pathlib import Path

from .ngram import KarakterNgram
from .tulajdonsagok import entropia, gyengesegek, jellemzo_vektor, szemelyes_talalatok
from .vedohalo import kritikus_hiba

SZINTEK = {0: "gyenge", 1: "közepes", 2: "erős"}
MODELL_MAPPA = Path(__file__).resolve().parent.parent / "modellek"


@dataclass(frozen=True)
class Beallitasok:
    """A felhasználó által a felületen megadott beállítások."""
    min_hossz: int = 8
    szigoru: bool = False
    szemelyes: tuple = ()


@dataclass
class Eredmeny:
    hossz: int
    entropia: float
    meglepetes: float
    modell_szint: int
    szint: int
    biztonsag: float
    valoszinusegek: dict
    gyengesegek: list
    szabalyok: list = field(default_factory=list)   # milyen szabály módosította a szintet
    szemelyes_egyezes: bool = False

    @property
    def szint_nev(self) -> str:
        return SZINTEK[self.szint]

    @property
    def felulbiralva(self) -> bool:
        return self.szint != self.modell_szint


class Elemzo:
    def __init__(self, ngram, osztalyozo):
        self.ngram = ngram
        self.osztalyozo = osztalyozo

    @classmethod
    def betolt(cls, mappa: Path = MODELL_MAPPA) -> "Elemzo":
        from catboost import CatBoostClassifier

        osztalyozo = CatBoostClassifier()
        osztalyozo.load_model(str(mappa / "osztalyozo.cbm"))
        return cls(KarakterNgram.betolt(mappa / "ngram.json.gz"), osztalyozo)

    def elemez(self, jelszo: str, beall: Beallitasok = Beallitasok()) -> Eredmeny:
        meglepetes = self.ngram.meglepetes(jelszo)                        # 1. modell
        proba = self.osztalyozo.predict_proba([jellemzo_vektor(jelszo) + [meglepetes]])[0]
        osztalyok = [int(o) for o in self.osztalyozo.classes_]
        modell_szint = osztalyok[int(proba.argmax())]                     # 2. modell

        szint = modell_szint
        szabalyok = []
        gyenge = gyengesegek(jelszo, beall.min_hossz, beall.szemelyes)
        szemelyes = bool(szemelyes_talalatok(jelszo, beall.szemelyes))

        def korlatoz(max_szint: int, ok: str):
            nonlocal szint
            if szint > max_szint:
                szint = max_szint
                szabalyok.append(ok)

        hiba = kritikus_hiba(jelszo, beall.szemelyes)
        if hiba:
            korlatoz(0, hiba)
            gyenge.insert(0, f"KRITIKUS: {hiba}")
        if len(jelszo) < beall.min_hossz:
            korlatoz(0 if beall.szigoru else 1,
                     f"rövidebb a beállított {beall.min_hossz} karakteres minimumnál")
        if beall.szigoru:
            if szemelyes:
                korlatoz(0, "szigorú mód: személyes adatot tartalmaz")
            if len(jelszo) < 12:
                korlatoz(1, "szigorú mód: erősnek legalább 12 karakter kell")

        return Eredmeny(
            hossz=len(jelszo),
            entropia=entropia(jelszo),
            meglepetes=meglepetes,
            modell_szint=modell_szint,
            szint=szint,
            biztonsag=float(proba.max()),
            valoszinusegek={o: float(p) for o, p in zip(osztalyok, proba)},
            gyengesegek=gyenge,
            szabalyok=szabalyok,
            szemelyes_egyezes=szemelyes,
        )


def teljes_lanc(jelszo: str, elemzo: Elemzo, tanacsado, beall: Beallitasok = Beallitasok()):
    """Mindhárom modell egymás után: (Eredmeny, szöveges értékelés)."""
    eredmeny = elemzo.elemez(jelszo, beall)
    return eredmeny, tanacsado.ertekel(eredmeny)                         # 3. modell
