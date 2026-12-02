"""3. modell – helyben futó nyelvi modell (Ollama), angol nyelvű értékelés."""
import re

import requests

from motor.elemzes import Eredmeny

ALAP_CIM = "http://localhost:11434"
ALAP_MODELL = "qwen2.5:3b"

SZINT_ANGOL = {0: "weak", 1: "medium", 2: "strong"}

SZEREP = (
    "You are a password security advisor inside a password strength checker app. "
    "Base your answer ONLY on the analysis data you are given: do not invent new problems "
    "and never ask for the user's password. Write clear, simple English."
)

FELADAT = (
    "Write a 1-2 sentence summary of how strong this password is and why. "
    "Then give at most 3 short, concrete improvement tips as a bulleted list. "
    "If the password is strong, say so and keep the tips brief."
)

# A motor magyar gyengeség-leírásainak angol megfelelői
FORDITAS = {
    # gyengeségek
    "elfogadható hosszú, de hosszabb is lehetne": "acceptable length, but it could be longer",
    "csak betűket tartalmaz": "contains only letters",
    "csak számjegyeket tartalmaz": "contains only digits",
    "nincs benne speciális karakter": "has no special characters",
    "nincs benne nagybetű": "has no uppercase letters",
    "évszámnak tűnő számot tartalmaz": "contains a number that looks like a year",
    "billentyűzet-, ábécé- vagy számsort tartalmaz": "contains a keyboard, alphabet or number sequence",
    "ugyanaz a karakter háromszor vagy többször egymás után": "repeats the same character 3 or more times in a row",
    "közismert szót tartalmaz": "contains a common word",
    "közismert szót tartalmaz, csak karaktercserével álcázva":
        "contains a common word disguised with character substitutions (leetspeak)",
    "szó után néhány szám/jel a végén (kiszámítható minta)":
        "a word followed by a few digits/symbols at the end (predictable pattern)",
    "a megadott személyes adataid közül tartalmaz valamit": "contains some of the user's personal information",
    # kritikus hibák
    "rendkívül rövid": "extremely short",
    "szinte végig ugyanazokat a karaktereket ismétli": "repeats the same few characters almost all the way through",
    "egyetlen billentyűzet-, ábécé- vagy számsor": "is just a single keyboard, alphabet or number sequence",
    "egy közismert szó, legfeljebb pár számmal vagy jellel kiegészítve":
        "is a common word with at most a few digits or symbols added",
    "szinte csak a megadott személyes adataidból áll": "consists almost entirely of the user's personal information",
    # szabályok
    "szigorú mód: személyes adatot tartalmaz": "strict mode: contains personal information",
    "szigorú mód: erősnek legalább 12 karakter kell": "strict mode: 'strong' requires at least 12 characters",
}
MINTAK = [
    (re.compile(r"túl rövid \((\d+) karakternél kevesebb\)"), "too short (fewer than {} characters)"),
    (re.compile(r"rövidebb a beállított (\d+) karakteres minimumnál"),
     "shorter than the configured minimum of {} characters"),
]


def angolra(szoveg: str) -> str:
    """Egy gyengeség/szabály leírásának angol változata."""
    elotag = ""
    if szoveg.startswith("KRITIKUS: "):
        elotag, szoveg = "CRITICAL: ", szoveg[len("KRITIKUS: "):]
    if szoveg in FORDITAS:
        return elotag + FORDITAS[szoveg]
    for minta, angol in MINTAK:
        talalat = minta.fullmatch(szoveg)
        if talalat:
            return elotag + angol.format(*talalat.groups())
    return elotag + szoveg


def osszefoglalo(e: Eredmeny) -> str:
    """Az elemzés angol összefoglalója a nyelvi modellnek (jelszó nélkül)."""
    if e.felulbiralva:
        szint = (f"{SZINT_ANGOL[e.szint]} – decided by the safety rules "
                 f"(the ML model alone said {SZINT_ANGOL[e.modell_szint]}; "
                 f"reason: {'; '.join(angolra(s) for s in e.szabalyok)})")
    else:
        szint = f"{SZINT_ANGOL[e.szint]} (ML model confidence: {e.biztonsag:.0%})"
    hibak = "\n".join(f"  - {angolra(g)}" for g in e.gyengesegek) or "  - no notable weaknesses"
    return (
        f"Length: {e.hossz} characters\n"
        f"Strength: {szint}\n"
        f"Predictability: {e.meglepetes:.2f} bits per character (lower = easier to guess)\n"
        f"Contains personal information: {'yes' if e.szemelyes_egyezes else 'no'}\n"
        f"Detected weaknesses:\n{hibak}"
    )


def tartalek_szoveg(e: Eredmeny, ok: str = "") -> str:
    hibak = ", ".join(angolra(g) for g in e.gyengesegek) or "no notable weaknesses"
    elotag = f"⚠️ The language model is not available right now ({ok}). " if ok else ""
    return f"{elotag}Summary: {SZINT_ANGOL[e.szint]} password. Detected issues: {hibak}."


class Tanacsado:
    def __init__(self, cim: str = ALAP_CIM, modell: str = ALAP_MODELL, idokorlat: int = 120):
        self.cim = cim.rstrip("/")
        self.modell = modell
        self.idokorlat = idokorlat

    def elerheto(self) -> bool:
        """Fut-e az Ollama, és le van-e töltve a választott modell."""
        try:
            r = requests.get(f"{self.cim}/api/tags", timeout=2)
            r.raise_for_status()
            nevek = {m.get("name", "") for m in r.json().get("models", [])}
            return any(n == self.modell or n.split(":")[0] == self.modell for n in nevek)
        except Exception:
            return False

    def _chat(self, uzenetek: list) -> str:
        r = requests.post(
            f"{self.cim}/api/chat",
            json={"model": self.modell, "messages": uzenetek, "stream": False,
                  "options": {"temperature": 0.3}},  # kevesebb "kitalálás"
            timeout=self.idokorlat,
        )
        r.raise_for_status()
        return r.json()["message"]["content"].strip()

    def ertekel(self, e: Eredmeny) -> str:
        uzenetek = [
            {"role": "system", "content": f"{SZEREP}\n\nPassword analysis:\n{osszefoglalo(e)}"},
            {"role": "user", "content": FELADAT},
        ]
        try:
            return self._chat(uzenetek)
        except Exception as hiba:
            return tartalek_szoveg(e, type(hiba).__name__)