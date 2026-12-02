"""1. modell – karakter-szintű n-gram nyelvi modell."""
import gzip
import json
import math
from collections import Counter, defaultdict

KEZDO = "\x02"
ZARO = "\x03"


class KarakterNgram:
    def __init__(self, rend: int = 3, simitas: float = 0.1):
        self.rend = rend          # hány karakteres egységekben számolunk
        self.simitas = simitas    # additív (Lidstone) simítás
        self.gyakorisag = defaultdict(Counter)
        self.osszeg = Counter()
        self.abc = set()

    def _sorozat(self, jelszo: str) -> str:
        return KEZDO * (self.rend - 1) + jelszo + ZARO

    def tanit(self, jelszavak):
        for jelszo in jelszavak:
            s = self._sorozat(jelszo)
            for i in range(self.rend - 1, len(s)):
                elozmeny = s[i - self.rend + 1:i]
                self.gyakorisag[elozmeny][s[i]] += 1
                self.osszeg[elozmeny] += 1
                self.abc.add(s[i])
        # a defaultdict helyett sima dict kerül mentésre
        self.gyakorisag = dict(self.gyakorisag)
        return self

    def ment(self, fajl) -> None:
        adat = {"rend": self.rend, "simitas": self.simitas,
                "gyakorisag": {k: dict(v) for k, v in self.gyakorisag.items()},
                "abc": sorted(self.abc)}
        with gzip.open(fajl, "wt", encoding="utf-8") as f:
            json.dump(adat, f, ensure_ascii=False)

    @classmethod
    def betolt(cls, fajl) -> "KarakterNgram":
        with gzip.open(fajl, "rt", encoding="utf-8") as f:
            adat = json.load(f)
        m = cls(adat["rend"], adat["simitas"])
        m.gyakorisag = adat["gyakorisag"]
        m.osszeg = Counter({k: sum(v.values()) for k, v in m.gyakorisag.items()})
        m.abc = set(adat["abc"])
        return m

    def meglepetes(self, jelszo: str) -> float:
        """Átlagos meglepetés (bit/karakter)."""
        v = len(self.abc) + 1
        s = self._sorozat(jelszo)
        bitek = 0.0
        for i in range(self.rend - 1, len(s)):
            elozmeny = s[i - self.rend + 1:i]
            szamlalo = self.gyakorisag.get(elozmeny, {}).get(s[i], 0) + self.simitas
            nevezo = self.osszeg.get(elozmeny, 0) + self.simitas * v
            bitek -= math.log2(szamlalo / nevezo)
        return bitek / (len(jelszo) + 1)
