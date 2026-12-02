import os
from pathlib import Path

import gradio as gr

from asszisztens.tanacsado import ALAP_MODELL, Tanacsado
from felulet import html_elemek as h
from motor.elemzes import Beallitasok, Elemzo, Eredmeny
from motor.generator import jelmondat

GYOKER = Path(__file__).resolve().parent
STILUS = GYOKER / "felulet" / "stilus.css"

SOTET_MOD = """() => {
  const url = new URL(window.location);
  if (url.searchParams.get('__theme') !== 'dark') {
    url.searchParams.set('__theme', 'dark');
    window.location.href = url.href;
  }
}"""

TEMA = gr.themes.Base(
    primary_hue="violet",
    secondary_hue="teal",
    neutral_hue="slate",
    radius_size="lg",
    font=[gr.themes.GoogleFont("Space Grotesk"), "system-ui", "sans-serif"],
    font_mono=[gr.themes.GoogleFont("JetBrains Mono"), "ui-monospace", "monospace"],
).set(
    body_background_fill_dark="#0e1020",
    background_fill_primary_dark="#0e1020",
    background_fill_secondary_dark="#171a30",
    block_background_fill_dark="#171a30",
    block_border_color_dark="#262a4a",
    border_color_primary_dark="#262a4a",
    input_background_fill_dark="#11142a",
    input_border_color_dark="#2e3358",
    button_primary_background_fill_dark="linear-gradient(135deg, #5b3df0, #7c5cff)",
    button_primary_background_fill_hover_dark="linear-gradient(135deg, #6a4ef5, #8f74ff)",
    button_primary_text_color_dark="#ffffff",
    slider_color_dark="#7c5cff",
    checkbox_background_color_selected_dark="#7c5cff",
)


# ---------------------------------------------------------------- modellek
def elemzo_betoltese() -> Elemzo:
    try:
        return Elemzo.betolt()
    except Exception as hiba:
        print(f"A modellek nem tölthetők be ({hiba}), újratanítás (kb. 30 mp)...")
        import tanitas
        tanitas.tanit()
        return Elemzo.betolt()


ELEMZO = elemzo_betoltese()


# ---------------------------------------------------------------- segédek
def beallitasok(min_hossz, szigoru, szemelyes_szoveg) -> Beallitasok:
    szemelyes = tuple(sorted({s.strip() for s in (szemelyes_szoveg or "").split(",")
                              if len(s.strip()) >= 3}))
    return Beallitasok(min_hossz=int(min_hossz), szigoru=bool(szigoru), szemelyes=szemelyes)


# ---------------------------------------------------------------- események
def elemzes(jelszo, min_hossz, szigoru, szemelyes):
    if not jelszo:
        return None, h.URES, "", gr.update(visible=False)
    e = ELEMZO.elemez(jelszo, beallitasok(min_hossz, szigoru, szemelyes))
    return e, h.eredmeny_html(e), "⏳ *A nyelvi modell gondolkodik...*", gr.update(visible=True)


def ai_ertekeles(e: Eredmeny | None):
    if e is None:
        return ""
    return Tanacsado(modell=ALAP_MODELL).ertekel(e)


def ollama_allapot():
    return h.ollama_allapot(Tanacsado(modell=ALAP_MODELL).elerheto(), ALAP_MODELL)


def uj_javaslat(szoszam, elvalaszto, min_hossz, szigoru, szemelyes):
    j = jelmondat(int(szoszam), elvalaszto)
    e = ELEMZO.elemez(j, beallitasok(min_hossz, szigoru, szemelyes))
    return j, (f"A Jelszópajzs szerint: **{e.szint_nev}** · {e.hossz} karakter · "
               f"kiszámíthatatlanság {e.meglepetes:.2f} bit/kar.")


# ---------------------------------------------------------------- felület
def felulet() -> gr.Blocks:
    with gr.Blocks(title="Jelszópajzs") as app:
        allapot = gr.State(None)  # az utolsó Eredmeny (jelszó nélkül)

        # ---- oldalsáv: beállítások
        with gr.Sidebar(label="Beállítások", width=300):
            gr.Markdown("### ⚙️ Beállítások")
            min_hossz = gr.Slider(6, 20, value=8, step=1, label="Minimális hossz",
                                  info="Ennél rövidebb jelszó nem lehet „erős”.")
            szigoru = gr.Checkbox(label="Szigorú mód",
                                  info="Erőshöz 12+ karakter kell; személyes adattal gyenge.")
            szemelyes = gr.Textbox(label="Személyes adataid (nem kötelező)",
                                   placeholder="pl. Bence, 1998, Bodri, Szeged",
                                   info="Vesszővel elválasztva. Csak helyben használjuk, nem mentjük.")
            gr.Markdown("### 🤖 Nyelvi modell")
            allapot_html = gr.HTML()
            frissit = gr.Button("Kapcsolat ellenőrzése", size="sm")

        gr.HTML(h.FEJLEC)

        with gr.Tabs():
            # ---- Elemzés
            with gr.Tab("🔍 Elemzés"):
                with gr.Row(equal_height=True):
                    jelszo = gr.Textbox(type="password", label="Vizsgálandó jelszó", max_length=64,
                                        placeholder="Ide jön a jelszó...", scale=5)
                    elemez_gomb = gr.Button("Elemzés", variant="primary", scale=1, min_width=120)
                gr.Markdown("🔒 <small>Éles, valóban használt jelszót ne adj meg. Az elemzés a gépeden fut, "
                            "a nyelvi modell a jelszót nem kapja meg.</small>")
                eredmeny_html = gr.HTML(h.URES)

                with gr.Group(elem_classes="jp-ai", visible=False) as ai_doboz:
                    gr.Markdown("#### 🤖 Az AI értékelése (angolul)", padding=True)
                    ai_szoveg = gr.Markdown(padding=True)

            # ---- Jelszó-ötlet
            with gr.Tab("✨ Jelszó-ötlet"):
                gr.Markdown("Hosszú, véletlen szavakból álló jelmondat: könnyű megjegyezni, nehéz kitalálni.")
                with gr.Row():
                    szoszam = gr.Slider(3, 6, value=4, step=1, label="Szavak száma")
                    elvalaszto = gr.Dropdown(["-", ".", "_", "+"], value="-", label="Elválasztó")
                javaslat = gr.Textbox(label="Javaslat", interactive=False, buttons=["copy"],
                                      elem_classes="jp-javaslat")
                javaslat_info = gr.Markdown()
                javaslat_gomb = gr.Button("🎲 Új javaslat", variant="primary")


        # ---- események
        elemzes_be = [jelszo, min_hossz, szigoru, szemelyes]
        elemzes_ki = [allapot, eredmeny_html, ai_szoveg, ai_doboz]
        for esemeny in (elemez_gomb.click, jelszo.submit, min_hossz.release,
                        szigoru.change, szemelyes.submit):
            esemeny(elemzes, elemzes_be, elemzes_ki).then(ai_ertekeles, allapot, ai_szoveg)

        frissit.click(ollama_allapot, None, allapot_html)

        javaslat_be = [szoszam, elvalaszto, min_hossz, szigoru, szemelyes]
        javaslat_gomb.click(uj_javaslat, javaslat_be, [javaslat, javaslat_info])

        app.load(ollama_allapot, None, allapot_html)
        app.load(uj_javaslat, javaslat_be, [javaslat, javaslat_info])
    return app


if __name__ == "__main__":
    felulet().launch(theme=TEMA, css_paths=STILUS, js=SOTET_MOD, inbrowser=True,
                     server_port=int(os.environ.get("JELSZOPAJZS_PORT", 7860)))