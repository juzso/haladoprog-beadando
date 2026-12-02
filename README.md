# 🛡️ Jelszópajzs

Jelszóerősség-vizsgáló, amelyben három AI-modell épül egymásra:

1. **Karakter n-gram modell**: valódi jelszavakon tanulva megbecsüli, mennyire kiszámítható a karaktersor.
2. **CatBoost osztályozó**: a jelszó tulajdonságaiból és az 1. modell kimenetéből gyenge, közepes vagy erős szintet állapít meg.
3. **Helyi nyelvi modell (Ollama)**: az első kettő eredményéből magyar értékelést ír, és válaszol a kérdésekre.

A modell döntését egy szabályalapú védőháló és a felhasználó beállításai is felülbírálhatják.

## Mappaszerkezet

```
Jelszopajzs/
├── start.py              # Gradio-felület (belépési pont)
├── tanitas.py            # a modellek tanítása
├── motor/                # tulajdonságok, n-gram, védőháló, elemzés, generátor, visszajelzés
├── asszisztens/          # Ollama-kliens (3. modell)
├── felulet/              # stílus (CSS) és HTML-elemek
├── adat/                 # jelszólista, zxcvbn-címkék, visszajelzések
├── modellek/             # betanított modellek (CatBoost .cbm + n-gram .json.gz)
└── tesztek/              # pytest-tesztek
```

## Felhasznált csomagok

| Feladat | Csomag |
|---|---|
| Felület | **Gradio** |
| Osztályozó | **CatBoost** |
| Nyelvi modell | **Ollama** (helyben, `qwen2.5:3b`) |
| Címkézés | zxcvbn |
| Adatkezelés, kiértékelés | pandas, scikit-learn (csak felosztás és mérőszámok) |

## Futtatás (Windows, PowerShell)

```powershell
cd Jelszopajzs
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python start.py
```

### Egyéb parancsok

```
python tanitas.py                # modellek újratanítása (kb. 30 mp)
python tanitas.py --ujracimkez   # zxcvbn-címkék újragenerálása is (több perc)
python -m pytest                 # tesztek
```

Ha a modellek nem tölthetők be (például más scikit-learn verzió miatt), az app indításkor magától újratanítja őket.

## Adatvédelem

- A jelszót semmi nem menti el, és a nyelvi modell sem kapja meg. A kérdésekből is kicseréljük `[jelszó]`-ra, ha valaki beleírná.
- A személyes adatokat csak a helyi ellenőrzéshez használjuk.
- A visszajelzéseknél csak a hossz, a szintek, az időpont és a megjegyzés kerül mentésre.
