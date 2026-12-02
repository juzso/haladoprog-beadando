import argparse
from pathlib import Path

import pandas as pd
from catboost import CatBoostClassifier
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

from motor.ngram import KarakterNgram
from motor.tulajdonsagok import jellemzo_vektor

GYOKER = Path(__file__).resolve().parent
NYERS = GYOKER / "adat" / "jelszavak.csv"
CIMKEK = GYOKER / "adat" / "zxcvbn_cimkek.csv"
MODELLEK = GYOKER / "modellek"

MINTASZAM = 100_000
PONT_OSZTALY = {0: 0, 1: 0, 2: 1, 3: 2, 4: 2}


def cimkezes(kiir=print) -> pd.DataFrame:
    from zxcvbn import zxcvbn  # csak itt kell

    df = pd.read_csv(NYERS, dtype=str, keep_default_na=False, on_bad_lines="skip")
    jelszavak = df["jelszo"][df["jelszo"].str.len() > 0].drop_duplicates()
    if len(jelszavak) > MINTASZAM:
        jelszavak = jelszavak.sample(MINTASZAM, random_state=7)
    kiir(f"zxcvbn-címkézés: {len(jelszavak)} jelszó, ez eltarthat pár percig...")
    cimke = []
    for i, j in enumerate(jelszavak, 1):
        cimke.append(PONT_OSZTALY[zxcvbn(j[:72])["score"]])
        if i % 10_000 == 0:
            kiir(f"  {i}/{len(jelszavak)}")
    ki = pd.DataFrame({"jelszo": jelszavak.values, "cimke": cimke})
    ki.to_csv(CIMKEK, index=False)
    return ki


def adatok(ujracimkez: bool = False, kiir=print) -> pd.DataFrame:
    if CIMKEK.exists() and not ujracimkez:
        kiir(f"Címkék betöltése: {CIMKEK.name}")
        df = pd.read_csv(CIMKEK, dtype={"jelszo": str}, keep_default_na=False)
    else:
        df = cimkezes(kiir)
    df = df[df["jelszo"].str.len() > 0].reset_index(drop=True)
    df["cimke"] = df["cimke"].astype(int)
    return df


def tanit(ujracimkez: bool = False, kiir=print) -> dict:
    df = adatok(ujracimkez, kiir)
    kiir(f"Minták száma: {len(df)}  |  eloszlás (0/1/2): "
         f"{df['cimke'].value_counts().sort_index().tolist()}")

    tanito, teszt = train_test_split(df, test_size=0.2, stratify=df["cimke"], random_state=7)

    # 1. modell – csak a tanítórészen, hogy ne szivárogjon adat a tesztbe
    ngram = KarakterNgram(rend=3).tanit(tanito["jelszo"])

    def matrix(resz):
        return [jellemzo_vektor(j) + [ngram.meglepetes(j)] for j in resz["jelszo"]]

    X_tanito, X_teszt = matrix(tanito), matrix(teszt)

    # 2. modell – CatBoost gradient boosting, az n-gram kimenete is bemenete.
    kiir("CatBoost tanítása (kb. 20-30 másodperc)...")
    osztalyozo = CatBoostClassifier(
        iterations=800, learning_rate=0.08, depth=8,
        loss_function="MultiClass", random_seed=7, verbose=0, allow_writing_files=False,
    ).fit(X_tanito, tanito["cimke"])

    josolt = osztalyozo.predict(X_teszt).ravel().astype(int)
    bizt = osztalyozo.predict_proba(X_teszt).max(axis=1)
    kiir(classification_report(teszt["cimke"], josolt, digits=3,
                               target_names=["gyenge", "közepes", "erős"]))
    kiir(f"Tévesztési mátrix:\n{confusion_matrix(teszt['cimke'], josolt)}")
    kiir(f"Átlagos bizonyosság: {bizt.mean():.1%}")

    MODELLEK.mkdir(exist_ok=True)
    ngram.ment(MODELLEK / "ngram.json.gz")
    osztalyozo.save_model(str(MODELLEK / "osztalyozo.cbm"))
    kiir(f"Modellek elmentve: {MODELLEK}")
    return {"pontossag": float((josolt == teszt["cimke"].values).mean()),
            "atlagos_bizonyossag": float(bizt.mean())}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Jelszópajzs – modellek tanítása")
    p.add_argument("--ujracimkez", action="store_true", help="zxcvbn-címkék újragenerálása")
    tanit(p.parse_args().ujracimkez)
