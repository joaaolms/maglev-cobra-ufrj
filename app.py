import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from src.modulo_maglev import ModuloMagLev
from src.linha_maglev import LinhaMagLev
from src.llm_assistant import AssistenteMagLev

st.set_page_config(page_title="MagLev-Cobra UFRJ", layout="wide")
st.title("Simulador Operacional MagLev-Cobra (UFRJ Fundao)")

# Controles laterais
st.sidebar.header("Parametros de Operacao")
velocidade_kmh = st.sidebar.slider("Velocidade de Cruzeiro (km/h)", 20.0, 70.0, 45.0, 5.0)
massa_vazia = st.sidebar.number_input("Massa Vazia (kg)", 1000.0, 2000.0, 1250.0, 50.0)
capacidade_max = st.sidebar.number_input("Capacidade Maxima", 10, 50, 30, 5)

st.sidebar.subheader("Fluxo de Passageiros por Estacao")
pax_reitoria_in = st.sidebar.slider("Reitoria: Embarque", 0, 30, 10)
pax_ct_in = st.sidebar.slider("CT: Embarque", 0, 30, 12)
pax_ct_out = st.sidebar.slider("CT: Desembarque", 0, 30, 5)
pax_eefd_in = st.sidebar.slider("EEFD: Embarque", 0, 30, 8)
pax_eefd_out = st.sidebar.slider("EEFD: Desembarque", 0, 30, 6)
pax_hu_in = st.sidebar.slider("HU: Embarque", 0, 30, 10)
pax_hu_out = st.sidebar.slider("HU: Desembarque", 0, 30, 10)

btn_simular = st.sidebar.button("Executar Simulacao", type="primary")

if btn_simular or "df_telemetria" not in st.session_state:
    cobra = ModuloMagLev("Cobra-01", massa_vazia_kg=massa_vazia, capacidade_max=capacidade_max)
    linha = LinhaMagLev("Circuito Fundao - Via Unica")

    linha.executar_percurso_sentido(cobra, "IDA", velocidade_kmh, pax_reitoria_in, 0)
    linha.executar_percurso_sentido(cobra, "IDA", velocidade_kmh, pax_ct_in, pax_ct_out)
    linha.executar_percurso_sentido(cobra, "IDA", velocidade_kmh, pax_eefd_in, pax_eefd_out)
    linha.executar_percurso_sentido(cobra, "VOLTA", velocidade_kmh, pax_hu_in, pax_hu_out)

    st.session_state.df_telemetria = linha.obter_dataframe_telemetria()

df = st.session_state.df_telemetria

# KPI Cards
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Distancia Total", f"{df['distancia_m'].sum() / 1000.0:.2f} km")
col2.metric("Tempo de Viagem", f"{df['tempo_s'].sum() / 60.0:.1f} min")
col3.metric("Consumo Motor", f"{df['consumo_kwh'].sum():.2f} kWh")
col4.metric("Nivel LN2 Final", f"{df['nivel_ln2_restante_l'].iloc[-1]:.1f} L")
col5.metric("Menor Levitacao", f"{df['altura_levitacao_mm'].min():.1f} mm")

# Infograficos com Plotly
g1, g2 = st.columns(2)

with g1:
    fig_alt = go.Figure()
    fig_alt.add_trace(go.Scatter(
        x=df["estacao_destino"],
        y=df["altura_levitacao_mm"],
        mode="lines+markers+text",
        text=df["altura_levitacao_mm"].apply(lambda x: f"{x}mm"),
        name="Altura Levitacao (mm)"
    ))
    fig_alt.add_hline(y=3.0, line_dash="dash", line_color="red", annotation_text="Limite de Seguranca (3.0 mm)")
    fig_alt.update_layout(yaxis_title="Altura (mm)", xaxis_title="Estacao")
    st.plotly_chart(fig_alt, use_container_width=True)

with g2:
    fig_ln2 = px.bar(
        df,
        x="estacao_destino",
        y="nivel_ln2_restante_l",
        color="nivel_ln2_restante_l",
        text_auto=".1f"
    )
    fig_ln2.update_layout(yaxis_title="Nivel LN2 (L)")
    st.plotly_chart(fig_ln2, use_container_width=True)

# LLM
st.subheader("Copiloto de Diagnostico com IA (LLM)")
assistente = AssistenteMagLev()
diag = assistente.diagnosticar_risco_seguranca(df.iloc[-1].to_dict())
st.info(f"Parecer da IA: {diag['recomendacao_ia']}")

st.dataframe(df, use_container_width=True)