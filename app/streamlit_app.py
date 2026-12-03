"""
Football Intelligence - MVP (Streamlit)
Ejecutar desde la raíz del repositorio:  streamlit run app/streamlit_app.py

Lee el ranking calculado en la entrega 3 (results/ranking_infravalorados_2025_26.csv) y aplica
los filtros con src/recommend.py. Es una herramienta de CRIBADO: ayuda a decidir a quién ir a ver.
"""
import html
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from recommend import recommend  # noqa: E402

RANKING = ROOT / "results" / "ranking_infravalorados_2025_26.csv"
LO = 2.5e4          # valor mínimo de Transfermarkt (25.000 €): origen de la escala logarítmica
BAND = 0.45          # error porcentual mediano del modelo en test (entrega 3: 45,4 %)
MIN_MINUTES_WARN, VETERAN_AGE = 900, 33
POSICIONES = {"Delantero": "Attack", "Centrocampista": "Midfield"}
PRESUPUESTOS = [0.1, 0.25, 0.5, 1, 2, 3, 5, 10, 20, 50, 100]   # millones de euros
LIGAS = {"BE1": "Pro League belga", "DK1": "Superliga danesa", "ES1": "LaLiga", "FR1": "Ligue 1",
         "GB1": "Premier League", "GR1": "Super League griega", "IT1": "Serie A", "L1": "Bundesliga",
         "NL1": "Eredivisie", "PO1": "Liga Portugal", "RU1": "Liga premier rusa",
         "SC1": "Premiership escocesa", "TR1": "Süper Lig", "UKR1": "Liga premier ucraniana"}
PUESTOS = {"Centre-Forward": "Delantero centro", "Second Striker": "Segundo delantero",
           "Left Winger": "Extremo izquierdo", "Right Winger": "Extremo derecho",
           "Attacking Midfield": "Mediapunta", "Central Midfield": "Centrocampista central",
           "Defensive Midfield": "Pivote", "Left Midfield": "Interior izquierdo",
           "Right Midfield": "Interior derecho"}

st.set_page_config(page_title="Football Intelligence", page_icon="⚽", layout="wide")
st.markdown("""<style>
.fi-head{background:#1F6B4A;color:#fff;padding:14px 22px;border-radius:8px;margin-bottom:14px}
.fi-head b{font-size:20px}.fi-head span{opacity:.85;font-size:13px;margin-left:14px}
.fi-note{border-left:3px solid #C9892B;background:#FBF1DC;color:#8A5A12;padding:9px 12px;margin:10px 0;font-size:14px}
.fi-row{display:grid;grid-template-columns:230px 130px 1fr 64px;gap:14px;align-items:center;padding:10px 6px;border-bottom:1px solid #D5DCD8}
.fi-row small{color:#5B6773}.fi-bar{position:relative;height:32px}.fi-t{position:absolute;left:0;right:0;top:9px;height:2px;background:#D5DCD8}
.fi-band{position:absolute;top:4px;height:14px;background:#BFDCCD;border-radius:3px}.fi-est{position:absolute;top:2px;width:3px;height:18px;background:#1F6B4A}
.fi-cur{position:absolute;top:5px;width:12px;height:12px;border-radius:50%;background:#17212B;margin-left:-6px}
.fi-lbl{position:absolute;top:20px;left:0;font-size:12px;color:#5B6773;white-space:nowrap}
.fi-pill{text-align:center;font-weight:600;font-size:12px;border-radius:10px;padding:3px 0;color:#fff}
.fi-leg{font-size:12.5px;color:#5B6773;margin-top:8px}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load_ranking() -> pd.DataFrame:
    return pd.read_csv(RANKING)


def m(x: float) -> str:
    return f"{x / 1e6:.1f}".replace(".", ",")


def miles(n: float) -> str:
    return f"{int(n):,}".replace(",", ".")


def bar(actual: float, est: float, top: float) -> str:
    # Escala logarítmica: la banda de ±45 % mide siempre lo mismo y se ve cuántas veces más vale el jugador
    pos = lambda v: min(max((np.log10(max(v, LO)) - np.log10(LO)) / (np.log10(top) - np.log10(LO)) * 100, 0), 100)
    lo, hi = pos(est * (1 - BAND)), pos(est * (1 + BAND))
    return (f'<div class="fi-bar"><div class="fi-t"></div><div class="fi-band" style="left:{lo}%;width:{hi - lo}%"></div>'
            f'<div class="fi-est" style="left:{pos(est)}%"></div><div class="fi-cur" style="left:{pos(actual)}%"></div>'
            f'<div class="fi-lbl">actual {m(actual)} M€ · estimado {m(est)} M€</div></div>')


def relax_hint(rk, pos, budget, minutes, age, leagues) -> str:
    """Si no hay resultados, indica qué filtro relajar (el que más jugadores recupera)."""
    opts = {"subir el presupuesto a 10 M€": dict(max_budget_eur=1e7, min_minutes=minutes, max_age=age),
            "bajar los minutos mínimos a 450": dict(max_budget_eur=budget, min_minutes=450, max_age=age),
            "subir la edad máxima a 40": dict(max_budget_eur=budget, min_minutes=minutes, max_age=40)}
    best = max(opts, key=lambda k: len(recommend(pos, top_n=10**6, leagues=leagues, ranking=rk, **opts[k])))
    n = len(recommend(pos, top_n=10**6, leagues=leagues, ranking=rk, **opts[best]))
    return f"Prueba a {best}: así habría {n} jugadores." if n else "Prueba a ampliar varios filtros a la vez."


rk = load_ranking()
st.markdown('<div class="fi-head"><b>Football Intelligence</b><span>Datos Transfermarkt · temporada 2025/26 · '
            '14 ligas · delanteros y centrocampistas</span></div>', unsafe_allow_html=True)

with st.sidebar:
    st.subheader("Qué necesitas")
    pos_label = st.radio("Posición", list(POSICIONES), horizontal=True)
    budget_m = st.select_slider("Presupuesto máximo (valor de mercado actual, M€)", PRESUPUESTOS, value=3)
    minutes = st.slider("Minutos mínimos", 450, 3500, 900, 50)
    age = st.slider("Edad máxima", 17, 40, 35)
    leagues = st.multiselect("Liga", list(LIGAS), default=list(LIGAS), format_func=LIGAS.get)
    n_show = st.slider("Candidatos a mostrar", 3, 10, 5)

pos, budget = POSICIONES[pos_label], budget_m * 1e6
allm = recommend(pos, budget, 10**6, minutes, age, leagues or None, rk)
shown = allm.head(n_show).reset_index(drop=True)

if shown.empty:
    st.markdown(f"### Ningún {pos_label.lower()} cumple estos filtros")
    st.info(relax_hint(rk, pos, budget, minutes, age, leagues or None))
    st.stop()

few = f" Solo {len(shown)} cumplen los filtros." if len(allm) < n_show else f" Cumplen los filtros {len(allm)} jugadores; aquí, los {len(shown)} con señal más fuerte."
st.markdown(f"## {len(shown)} candidatos para ir a ver")
st.caption(f"{pos_label} · hasta {budget_m:g} M€ · más de {miles(minutes)} min · hasta {age} años.{few}")
st.markdown('<div class="fi-note"><b>Es una lista para decidir a quién ver jugar, no una valoración.</b> El valor estimado '
            'puede desviarse alrededor de un 45 %: mira minutos y aportación antes de concluir nada.</div>', unsafe_allow_html=True)

mx = (shown["predicted_value_eur"] * (1 + BAND)).max()
top = next(v for v in [5e5, 1e6, 2e6, 5e6, 1e7, 2e7, 5e7, 1e8, 2e8, 1e9] if v >= mx)
colour = {"alta": "#1F6B4A", "media": "#6E9C85", "baja": "#8A949C"}
rows = "".join(
    f'<div class="fi-row"><div><b>{html.escape(r["name"])}</b><br><small>{PUESTOS.get(r["sub_position"], r["sub_position"])} · '
    f'{LIGAS.get(r["competition_id"], r["competition_id"])} · {r["age"]:.0f} años</small></div>'
    f'<div><b>{miles(r["minutes_played"])}</b> min<br><small>{r["goals"]} goles · {r["assists"]} asist.</small></div>'
    f'{bar(r["market_value_in_eur"], r["predicted_value_eur"], top)}'
    f'<div class="fi-pill" style="background:{colour[r["signal_strength"]]}">{r["signal_strength"].capitalize()}</div></div>'
    for _, r in shown.iterrows())
left, right = st.columns([2.1, 1])
with left:
    st.markdown(rows, unsafe_allow_html=True)
    st.markdown(f'<div class="fi-leg">● Valor actual &nbsp; ▌Valor estimado &nbsp; ▬ Rango orientativo (±45 %) · escala logarítmica (de 0,025 a {top / 1e6:g} M€): '
                'si el rango queda lejos del valor actual, la diferencia supera el error típico del modelo.</div>', unsafe_allow_html=True)
    export = shown.rename(columns={"name": "jugador", "sub_position": "puesto", "competition_id": "liga", "age": "edad",
                                   "minutes_played": "minutos", "goals": "goles", "assists": "asistencias",
                                   "market_value_in_eur": "valor_actual_eur", "predicted_value_eur": "valor_estimado_eur",
                                   "undervaluation_score": "puntuacion", "signal_strength": "senal"})
    st.download_button("Exportar lista (CSV)", export.to_csv(index=False).encode("utf-8-sig"),
                       "candidatos_football_intelligence.csv", "text/csv")
with right:
    p = shown.iloc[st.selectbox("Ver detalle de", range(len(shown)), format_func=lambda i: shown.loc[i, "name"])]
    ga90 = (p["goals"] + p["assists"]) / (p["minutes_played"] / 90)
    st.markdown(f"### {p['name']}")
    st.caption(f"{PUESTOS.get(p['sub_position'], p['sub_position'])} · {LIGAS.get(p['competition_id'])} · {p['age']:.0f} años")
    if p["minutes_played"] < MIN_MINUTES_WARN:
        st.warning(f"Solo {miles(p['minutes_played'])} minutos: muestra pequeña, la estadística es poco fiable.")
    else:
        st.success(f"{miles(p['minutes_played'])} minutos (unos {p['minutes_played'] / 90:.0f} partidos completos): muestra suficiente.")
    st.success(f"{p['goals']} goles y {p['assists']} asistencias: {ga90:.2f} por 90 minutos.")
    if p["age"] >= VETERAN_AGE:
        st.warning("Jugador veterano: su valor baja con la edad. Revisa su rendimiento reciente.")
    st.warning("El modelo no ve el juego sin balón, el potencial ni las lesiones: solo usa goles, asistencias y tarjetas. Míralo jugar.")
    st.warning("El modelo ya tiene en cuenta posición y liga, pero su error cambia de una liga a otra.")

st.caption("Modelo entrenado con 2021/22–2024/25 · valores a 30-jun-2026 · error porcentual mediano del modelo ≈ 45 % (entrega 3).")
