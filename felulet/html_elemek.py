"""A felület HTML-darabjai. Tiszta függvények: Eredmeny -> HTML szöveg."""
from html import escape

from motor.elemzes import SZINTEK, Eredmeny

SZINT_LEIRAS = {
    0: "Könnyen feltörhető – érdemes most lecserélni.",
    1: "Nem rossz, de egy célzott támadásnak nem állna sokáig ellen.",
    2: "Jól ellenáll a szokásos kitalálási módszereknek.",
}

FEJLEC = """
<div class="jp-fejlec">
  <div>
    <h1>Jelszópajzs</h1>
    <p>Három egymásra épülő AI-modell vizsgálja meg, mennyire bírja a jelszavad.</p>
  </div>
  <div class="jp-pajzs">🛡️</div>
</div>"""

URES = """
<div class="jp-kartya jp-ures">
  <div class="jp-ures-ikon">🔑</div>
  <div>Írj be egy jelszót, és nyomj Entert vagy az <b>Elemzés</b> gombot.</div>
</div>"""

def erosseg(e: Eredmeny) -> str:
    szegmensek = "".join(
        f'<span class="{"be sz" + str(e.szint) if i <= e.szint else ""}"></span>' for i in range(3)
    )
    if e.felulbiralva:
        alszoveg = (f"A szabályok módosították: a gépi modell szerint "
                    f"<b>{SZINTEK[e.modell_szint]}</b> lett volna ({e.biztonsag:.0%}).")
    else:
        alszoveg = f"A modell bizonyossága: <b>{e.biztonsag:.0%}</b>"
    szabalyok = "".join(f'<div class="jp-szabaly">⚠️ {escape(s)}</div>' for s in e.szabalyok)
    return f"""
<div class="jp-kartya">
  <h4>Erősség</h4>
  <div class="jp-szint sz{e.szint}-szin">{e.szint_nev.capitalize()}</div>
  <div class="jp-alszoveg">{SZINT_LEIRAS[e.szint]}<br>{alszoveg}</div>
  <div class="jp-mero">{szegmensek}</div>
  {szabalyok}
</div>"""


def mutatok(e: Eredmeny) -> str:
    p = [e.valoszinusegek.get(i, 0.0) * 100 for i in range(3)]
    return f"""
<div class="jp-kartya">
  <h4>Mérőszámok</h4>
  <div class="jp-mutatok">
    <div class="jp-mutato"><div class="ertek">{e.hossz}</div><div class="cimke">karakter</div></div>
    <div class="jp-mutato"><div class="ertek">{e.entropia:.2f}</div><div class="cimke">Shannon-entrópia (bit)</div></div>
    <div class="jp-mutato"><div class="ertek">{e.meglepetes:.2f}</div><div class="cimke">kiszámíthatatlanság (bit/kar.)</div></div>
  </div>
  <h4 class="jp-kozcim">A CatBoost szerinti esélyek</h4>
  <div class="jp-sav">
    <div style="width:{p[0]:.1f}%"></div><div style="width:{p[1]:.1f}%"></div><div style="width:{p[2]:.1f}%"></div>
  </div>
  <div class="jp-jelmagyarazat">
    <span>gyenge {p[0]:.0f}%</span><span>közepes {p[1]:.0f}%</span><span>erős {p[2]:.0f}%</span>
  </div>
</div>"""


def gyengesegek(e: Eredmeny) -> str:
    if e.gyengesegek:
        cimkek = "".join(
            f'<span class="jp-cimke{" kritikus" if g.startswith("KRITIKUS") else ""}">{escape(g)}</span>'
            for g in e.gyengesegek
        )
    else:
        cimkek = '<span class="jp-cimke rendben">✓ nem találtunk kiugró gyengeséget</span>'
    return f'<div class="jp-kartya"><h4>Észlelt gyengeségek</h4><div class="jp-cimkek">{cimkek}</div></div>'


def eredmeny_html(e: Eredmeny) -> str:
    return erosseg(e) + mutatok(e) + gyengesegek(e)


def ollama_allapot(elerheto: bool, modell: str) -> str:
    szin, szoveg = ("#00e5a0", "fut") if elerheto else ("#ff4d6d", "nem érhető el")
    return (f'<div class="jp-allapot"><span class="jp-pont" style="background:{szin}"></span>'
            f'{escape(modell)}: {szoveg}</div>')