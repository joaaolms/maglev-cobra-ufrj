import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from src.modulo_maglev import ModuloMagLev
from src.linha_maglev import LinhaMagLev
from src.llm_assistant import AssistenteMagLev

# Configuração da página
st.set_page_config(
    page_title="MagLev-Cobra UFRJ - Simulador",
    page_icon="🚝",
    layout="wide"
)

st.title("🚝 Simulador Operacional MagLev-Cobra (UFRJ Fundão)")
st.caption("Sistema de Levitação Supercondutora HTS e Propulsão Linear LIM - Poli / COPPE / UFRJ")

# --- BARRA LATERAL (SIDEBAR) ---
st.sidebar.header("⚙️ Parâmetros de Operação")
velocidade_kmh = st.sidebar.slider("Velocidade de Cruzeiro (km/h)", 20.0, 100.0, 45.0, 5.0)
massa_vazia = st.sidebar.number_input("Massa Vazia do Módulo (kg)", 1000.0, 15000.0, 8400.0, 100.0)
capacidade_max = st.sidebar.number_input("Capacidade Máxima (pax)", 1, 50, 20, 1)

st.sidebar.markdown("---")
st.sidebar.header("🔵 Fluxo de Passageiros - SENTIDO IDA")
st.sidebar.caption("Reitoria ➔ CT ➔ EEFD ➔ HU")

# Ida - Reitoria
st.sidebar.subheader("📍 1. Reitoria (Origem Ida)")
pax_r_ida_in = st.sidebar.slider("Reitoria (Ida): Embarque", 0, 30, 10, key="r_ida_in")

# Ida - CT
st.sidebar.subheader("📍 2. Centro de Tecnologia (CT)")
c1, c2 = st.sidebar.columns(2)
with c1:
    pax_ct_ida_out = st.number_input("CT Ida: Desembarque", 0, 30, 3, key="ct_ida_out")
with c2:
    pax_ct_ida_in = st.number_input("CT Ida: Embarque", 0, 30, 8, key="ct_ida_in")

# Ida - EEFD
st.sidebar.subheader("📍 3. EEFD (Educação Física)")
c3, c4 = st.sidebar.columns(2)
with c3:
    pax_eefd_ida_out = st.number_input("EEFD Ida: Desembarque", 0, 30, 4, key="eefd_ida_out")
with c4:
    pax_eefd_ida_in = st.number_input("EEFD Ida: Embarque", 0, 30, 6, key="eefd_ida_in")

# Ida - HU
st.sidebar.subheader("📍 4. Hospital Universitário (HU)")
pax_hu_ida_out = st.sidebar.slider("HU Ida: Desembarque Final da Ida", 0, 30, 17, key="hu_ida_out")

st.sidebar.markdown("---")
st.sidebar.header("🔄 Fluxo de Passageiros - SENTIDO VOLTA")
st.sidebar.caption("HU ➔ EEFD ➔ CT ➔ Reitoria")

# Volta - HU
st.sidebar.subheader("📍 1. Hospital Universitário (HU - Origem Volta)")
pax_hu_volta_in = st.sidebar.slider("HU Volta: Embarque de Retorno", 0, 30, 10, key="hu_volta_in")

# Volta - EEFD
st.sidebar.subheader("📍 2. EEFD (Educação Física)")
c5, c6 = st.sidebar.columns(2)
with c5:
    pax_eefd_volta_out = st.number_input("EEFD Volta: Desembarque", 0, 30, 5, key="eefd_volta_out")
with c6:
    pax_eefd_volta_in = st.number_input("EEFD Volta: Embarque", 0, 30, 10, key="eefd_volta_in")

# Volta - CT
st.sidebar.subheader("📍 3. Centro de Tecnologia (CT)")
c7, c8 = st.sidebar.columns(2)
with c7:
    pax_ct_volta_out = st.number_input("CT Volta: Desembarque", 0, 30, 10, key="ct_volta_out")
with c8:
    pax_ct_volta_in = st.number_input("CT Volta: Embarque", 0, 30, 5, key="ct_volta_in")

# Volta - Reitoria
st.sidebar.subheader("📍 4. Reitoria (Terminal Volta)")
pax_r_volta_out = st.sidebar.slider("Reitoria Volta: Desembarque Final", 0, 30, 10, key="r_volta_out")

st.sidebar.markdown("---")
btn_simular = st.sidebar.button("Executar Simulação Ida e Volta", type="primary", use_container_width=True)

# --- EXECUÇÃO DA SIMULAÇÃO ---
if btn_simular or "df_telemetria" not in st.session_state:
    cobra = ModuloMagLev("Cobra-01", massa_vazia_kg=massa_vazia, capacidade_max=capacidade_max)
    linha = LinhaMagLev("Circuito Fundão - Via Única")

    fluxo_ida = {
        "Reitoria": {"embarque": pax_r_ida_in, "desembarque": 0},
        "Centro de Tecnologia (CT)": {"embarque": pax_ct_ida_in, "desembarque": pax_ct_ida_out},
        "EEFD / Educação Física": {"embarque": pax_eefd_ida_in, "desembarque": pax_eefd_ida_out},
        "Hospital Universitário (HU)": {"embarque": 0, "desembarque": pax_hu_ida_out}
    }

    fluxo_volta = {
        "Hospital Universitário (HU)": {"embarque": pax_hu_volta_in, "desembarque": 0},
        "EEFD / Educação Física": {"embarque": pax_eefd_volta_in, "desembarque": pax_eefd_volta_out},
        "Centro de Tecnologia (CT)": {"embarque": pax_ct_volta_in, "desembarque": pax_ct_volta_out},
        "Reitoria": {"embarque": 0, "desembarque": pax_r_volta_out}
    }

    linha.executar_percurso_sentido(cobra, "IDA", velocidade_kmh, fluxo_passageiros=fluxo_ida)
    linha.executar_percurso_sentido(cobra, "VOLTA", velocidade_kmh, fluxo_passageiros=fluxo_volta)

    st.session_state.df_telemetria = linha.obter_dataframe_telemetria()

df = st.session_state.df_telemetria

# --- CARDS DE MÉTRICAS (KPIs) ---
kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
kpi1.metric("Distância Total", f"{df['distancia_m'].sum() / 1000.0:.2f} km")
kpi2.metric("Tempo em Movimento", f"{df['tempo_s'].sum() / 60.0:.1f} min")
kpi3.metric("Consumo Motor LIM", f"{df['consumo_kwh'].sum():.2f} kWh")
kpi4.metric("LN₂ Restante Final", f"{df['nivel_ln2_restante_l'].iloc[-1]:.1f} L")
kpi5.metric("Mínima Levitação", f"{df['altura_levitacao_mm'].min():.1f} mm")

st.markdown("---")

# --- INFOGRÁFICOS INTERATIVOS (PLOTLY) ---
g1, g2 = st.columns(2)
df["rotulo_trecho"] = df.apply(lambda r: f"[{r['sentido']}] {r['estacao_origem']} ➔ {r['estacao_destino']}", axis=1)

with g1:
    st.subheader("📉 Altura de Levitação HTS (mm)")
    fig_alt = go.Figure()
    fig_alt.add_trace(go.Scatter(
        x=df["rotulo_trecho"],
        y=df["altura_levitacao_mm"],
        mode="lines+markers+text",
        text=df.apply(lambda r: f"{r['altura_levitacao_mm']:.1f}mm ({r.get('passageiros_a_bordo', 0)} pax)", axis=1),
        textposition="top center",
        name="Altura Real",
        line=dict(color="#1f77b4", width=3),
        marker=dict(size=8)
    ))
    fig_alt.add_hline(
        y=3.0,
        line_dash="dash",
        line_color="red",
        annotation_text="Limite Mínimo de Segurança (3.0 mm)",
        annotation_position="bottom right"
    )
    fig_alt.update_layout(
        xaxis_title="Trecho da Viagem",
        yaxis_title="Altura (mm)",
        yaxis=dict(range=[2.0, 16.0]),
        xaxis=dict(tickangle=-25),
        margin=dict(l=40, r=40, t=40, b=80),
        height=400
    )
    st.plotly_chart(fig_alt, use_container_width=True)

with g2:
    st.subheader("❄️ Reservatório de LN₂ (Litros)")
    fig_ln2 = px.bar(
        df,
        x="rotulo_trecho",
        y="nivel_ln2_restante_l",
        color="nivel_ln2_restante_l",
        color_continuous_scale="Blues",
        text_auto=".1f",
        labels={"rotulo_trecho": "Trecho da Viagem", "nivel_ln2_restante_l": "LN₂ (L)"}
    )
    fig_ln2.update_layout(
        yaxis=dict(range=[0, 35]),
        xaxis=dict(tickangle=-25),
        margin=dict(l=40, r=40, t=40, b=80),
        height=400,
        coloraxis_showscale=False
    )
    st.plotly_chart(fig_ln2, use_container_width=True)

# --- COPILOTO DE DIAGNÓSTICO COM IA (LLM) ---
st.markdown("---")
st.subheader("Copiloto de Diagnóstico Operacional (IA)")
assistente = AssistenteMagLev()
diag = assistente.diagnosticar_risco_seguranca(df.iloc[-1].to_dict())

if diag["nivel_risco"] == "VERDE":
    st.success(f"**Status Operacional:** {diag['recomendacao_ia']}")
elif diag["nivel_risco"] == "AMARELO":
    st.warning(f"**Atenção Operacional:** {diag['recomendacao_ia']}")
else:
    st.error(f"**Alerta Crítico de Segurança:** {diag['recomendacao_ia']}")

for alerta in diag["alertas"]:
    st.write(f"- {alerta}")

# --- TABELA DETALHADA DE TELEMETRIA ---
st.markdown("---")
st.subheader("Tabela Detalhada de Telemetria da Viagem")
colunas_exibir = [
    "sentido",
    "estacao_origem",
    "estacao_destino",
    "passageiros_a_bordo",
    "altura_levitacao_mm",
    "nivel_ln2_restante_l",
    "massa_total_kg",
    "consumo_kwh",
    "velocidade_kmh",
    "distancia_m",
    "tempo_s"
]
colunas_presentes = [c for c in colunas_exibir if c in df.columns]
df_exibicao = df[colunas_presentes].rename(columns={
    "sentido": "Sentido",
    "estacao_origem": "Origem",
    "estacao_destino": "Destino",
    "passageiros_a_bordo": "Passageiros a Bordo",
    "altura_levitacao_mm": "Levitação (mm)",
    "nivel_ln2_restante_l": "LN₂ Restante (L)",
    "massa_total_kg": "Massa Total (kg)",
    "consumo_kwh": "Consumo (kWh)",
    "velocidade_kmh": "Velocidade (km/h)",
    "distancia_m": "Distância (m)",
    "tempo_s": "Tempo (s)"
})
st.dataframe(df_exibicao, use_container_width=True, hide_index=True)