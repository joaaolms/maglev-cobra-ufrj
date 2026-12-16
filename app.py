import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

try:
    from google import genai
    TEM_GOOGLE_GENAI = True
except ImportError:
    TEM_GOOGLE_GENAI = False

try:
    from streamlit_option_menu import option_menu
    TEM_OPTION_MENU = True
except ImportError:
    TEM_OPTION_MENU = False

from src.modulo_maglev import ModuloMagLev
from src.linha_maglev import LinhaMagLev
from src.llm_assistant import AssistenteMagLev
from src.exceptions import MagLevException


def obter_chave_gemini(chave_interface: str | None = None) -> str | None:
    """Busca a chave Gemini na interface, no st.secrets ou nas variáveis de ambiente"""
    if chave_interface and chave_interface.strip():
        return chave_interface.strip()

    try:
        chave_secret = st.secrets.get("GEMINI_API_KEY") or st.secrets.get("GOOGLE_API_KEY")
        if chave_secret and str(chave_secret).strip():
            return str(chave_secret).strip()
    except Exception:
        pass

    chave_env = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if chave_env and chave_env.strip():
        return chave_env.strip()

    return None


def criar_cliente_gemini(api_key: str | None):
    """Inicializa o cliente Gemini suportando tanto chaves AIza quanto AQ"""
    if not api_key or not TEM_GOOGLE_GENAI:
        return None

    chave = api_key.strip()
    if chave.startswith("AIza"):
        return genai.Client(api_key=chave)
    elif chave.startswith("AQ."):
        return genai.Client(vertexai=True, api_key=chave)
    else:
        try:
            return genai.Client(api_key=chave)
        except Exception:
            return genai.Client(vertexai=True, api_key=chave)


st.set_page_config(
    page_title="Simulador MagLev-Cobra | UFRJ",
    page_icon=":material/train:",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .stApp {
            background-color: #0E1117;
            color: #FAFAFA;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.75rem;
            font-weight: 700;
            color: #FFFFFF;
        }
        div[data-testid="stExpander"] {
            border: 1px solid #262730;
            border-radius: 8px;
            background-color: #161A24;
        }
        /* Oculta os textos cinzas automáticos ("Press Enter to submit form" / "Press Enter to apply") */
        [data-testid="InputInstructions"] {
            display: none !important;
        }
        .status-card {
            background: linear-gradient(135deg, #161B26 0%, #1E2534 100%);
            border: 1px solid #2E3748;
            border-radius: 12px;
            padding: 18px 22px;
            margin-bottom: 16px;
        }
        .telemetry-strip {
            border-top: 1px solid #2A3344;
            margin-top: 12px;
            padding-top: 12px;
            display: flex;
            flex-wrap: wrap;
            gap: 24px;
            font-size: 0.92rem;
            color: #CBD5E1;
        }
        .telemetry-label {
            color: #64748B;
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            display: block;
        }
        .badge-ida {
            background-color: #1D4ED8;
            color: #FFFFFF;
            padding: 4px 10px;
            border-radius: 6px;
            font-weight: 700;
            font-size: 0.8rem;
            letter-spacing: 0.04em;
        }
        .badge-volta {
            background-color: #B45309;
            color: #FFFFFF;
            padding: 4px 10px;
            border-radius: 6px;
            font-weight: 700;
            font-size: 0.8rem;
            letter-spacing: 0.04em;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

TRECHOS_POR_SENTIDO = {
    "IDA": [
        {"origem": "Reitoria", "destino": "Centro de Tecnologia (CT)", "distancia_m": 2400},
        {"origem": "Centro de Tecnologia (CT)", "destino": "EEFD / Educação Física", "distancia_m": 2600},
        {"origem": "EEFD / Educação Física", "destino": "Hospital Universitário (HU)", "distancia_m": 400},
    ],
    "VOLTA": [
        {"origem": "Hospital Universitário (HU)", "destino": "EEFD / Educação Física", "distancia_m": 400},
        {"origem": "EEFD / Educação Física", "destino": "Centro de Tecnologia (CT)", "distancia_m": 2600},
        {"origem": "Centro de Tecnologia (CT)", "destino": "Reitoria", "distancia_m": 2400},
    ],
}


def criar_bloco_padrao(sentido: str) -> dict:
    if sentido == "IDA":
        return {
            "sentido": "IDA",
            "Reitoria": {"embarque": 0, "desembarque": 0},
            "Centro de Tecnologia (CT)": {"embarque": 0, "desembarque": 0},
            "EEFD / Educação Física": {"embarque": 0, "desembarque": 0},
            "Hospital Universitário (HU)": {"embarque": 0, "desembarque": 0},
        }
    return {
        "sentido": "VOLTA",
        "Hospital Universitário (HU)": {"embarque": 0, "desembarque": 0},
        "EEFD / Educação Física": {"embarque": 0, "desembarque": 0},
        "Centro de Tecnologia (CT)": {"embarque": 0, "desembarque": 0},
        "Reitoria": {"embarque": 0, "desembarque": 0},
    }


def renderizar_bloco_expander(idx_bloco: int, bloco: dict) -> None:
    sent = bloco["sentido"]
    icone = ":material/arrow_forward:" if sent == "IDA" else ":material/arrow_back:"
    rota_desc = (
        "Reitoria → CT → EEFD → HU" if sent == "IDA" else "HU → EEFD → CT → Reitoria"
    )
    with st.expander(
        f"Etapa #{idx_bloco + 1} — SENTIDO {sent}",
        icon=icone,
        expanded=(idx_bloco < 2),
    ):
        st.caption(rota_desc)
        if sent == "IDA":
            bloco["Reitoria"]["embarque"] = st.slider(
                "Reitoria (Ida): Embarque", 0, 45, bloco["Reitoria"]["embarque"], key=f"b_{idx_bloco}_r_in"
            )
            c1, c2 = st.columns(2)
            bloco["Centro de Tecnologia (CT)"]["desembarque"] = c1.number_input(
                "CT Ida: Desemb.", 0, 45, bloco["Centro de Tecnologia (CT)"]["desembarque"], key=f"b_{idx_bloco}_ct_out"
            )
            bloco["Centro de Tecnologia (CT)"]["embarque"] = c2.number_input(
                "CT Ida: Emb.", 0, 45, bloco["Centro de Tecnologia (CT)"]["embarque"], key=f"b_{idx_bloco}_ct_in"
            )
            c3, c4 = st.columns(2)
            bloco["EEFD / Educação Física"]["desembarque"] = c3.number_input(
                "EEFD Ida: Desemb.", 0, 45, bloco["EEFD / Educação Física"]["desembarque"], key=f"b_{idx_bloco}_ee_out"
            )
            bloco["EEFD / Educação Física"]["embarque"] = c4.number_input(
                "EEFD Ida: Emb.", 0, 45, bloco["EEFD / Educação Física"]["embarque"], key=f"b_{idx_bloco}_ee_in"
            )
            bloco["Hospital Universitário (HU)"]["desembarque"] = st.slider(
                "HU Ida: Desembarque Final", 0, 45, bloco["Hospital Universitário (HU)"]["desembarque"], key=f"b_{idx_bloco}_hu_out"
            )
        else:
            bloco["Hospital Universitário (HU)"]["embarque"] = st.slider(
                "HU Volta: Embarque Retorno", 0, 45, bloco["Hospital Universitário (HU)"]["embarque"], key=f"b_{idx_bloco}_hu_in"
            )
            c1, c2 = st.columns(2)
            bloco["EEFD / Educação Física"]["desembarque"] = c1.number_input(
                "EEFD Volta: Desemb.", 0, 45, bloco["EEFD / Educação Física"]["desembarque"], key=f"b_{idx_bloco}_eev_out"
            )
            bloco["EEFD / Educação Física"]["embarque"] = c2.number_input(
                "EEFD Volta: Emb.", 0, 45, bloco["EEFD / Educação Física"]["embarque"], key=f"b_{idx_bloco}_eev_in"
            )
            c3, c4 = st.columns(2)
            bloco["Centro de Tecnologia (CT)"]["desembarque"] = c3.number_input(
                "CT Volta: Desemb.", 0, 45, bloco["Centro de Tecnologia (CT)"]["desembarque"], key=f"b_{idx_bloco}_ctv_out"
            )
            bloco["Centro de Tecnologia (CT)"]["embarque"] = c4.number_input(
                "CT Volta: Emb.", 0, 45, bloco["Centro de Tecnologia (CT)"]["embarque"], key=f"b_{idx_bloco}_ctv_in"
            )
            bloco["Reitoria"]["desembarque"] = st.slider(
                "Reitoria Volta: Desembarque Final", 0, 45, bloco["Reitoria"]["desembarque"], key=f"b_{idx_bloco}_rv_out"
            )


def renderizar_graficos_plotly(df: pd.DataFrame) -> None:
    df_plot = df.copy().reset_index(drop=True)
    df_plot["passo_label"] = [f"#{i + 1}" for i in range(len(df_plot))]
    df_plot["rota_completa"] = df_plot.apply(
        lambda r: f"[{r['sentido']}] {r['estacao_origem']} → {r['estacao_destino']}",
        axis=1,
    )

    col_g1, col_g2 = st.columns(2)

    with col_g1:
        st.subheader(":material/monitoring: Altura de Levitação HTS (mm)")
        fig_lev = go.Figure()
        fig_lev.add_trace(
            go.Scatter(
                x=df_plot["passo_label"],
                y=df_plot["altura_levitacao_mm"],
                mode="lines+markers+text" if len(df_plot) <= 18 else "lines+markers",
                name="Levitação HTS",
                line=dict(color="#38BDF8", width=3),
                marker=dict(size=8 if len(df_plot) <= 18 else 5, color="#38BDF8"),
                text=[f"{v:.1f}mm" for v in df_plot["altura_levitacao_mm"]],
                textposition="top center",
                customdata=df_plot[
                    ["rota_completa", "passageiros_a_bordo", "massa_total_kg", "velocidade_kmh"]
                ],
                hovertemplate=(
                    "<b>Trecho %{x}: %{customdata[0]}</b><br>"
                    "Altura Levitação: <b>%{y:.2f} mm</b><br>"
                    "Passageiros a Bordo: <b>%{customdata[1]} pax</b><br>"
                    "Massa Total: <b>%{customdata[2]} kg</b><br>"
                    "Velocidade: <b>%{customdata[3]:.0f} km/h</b><extra></extra>"
                ),
            )
        )
        fig_lev.add_hline(
            y=3.0,
            line_dash="dash",
            line_color="#EF4444",
            annotation_text="Limite Mínimo de Segurança (3.0 mm)",
            annotation_position="bottom right",
            annotation_font_color="#EF4444",
        )
        fig_lev.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0E1117",
            plot_bgcolor="#161A24",
            yaxis=dict(title="Altura (mm)", range=[0, 17.5]),
            xaxis=dict(title="Sequência de Trechos (passe o mouse para detalhes)"),
            margin=dict(l=20, r=20, t=20, b=30),
            height=340,
            showlegend=False,
        )
        st.plotly_chart(fig_lev, use_container_width=True)

    with col_g2:
        st.subheader(":material/ac_unit: Reservatório de LN₂ (Litros)")
        fig_ln2 = go.Figure()
        fig_ln2.add_trace(
            go.Bar(
                x=df_plot["passo_label"],
                y=df_plot["nivel_ln2_restante_l"],
                name="Nível LN2",
                marker_color="#0284C7",
                text=[f"{v:.1f}L" for v in df_plot["nivel_ln2_restante_l"]] if len(df_plot) <= 18 else None,
                textposition="outside",
                customdata=df_plot[["rota_completa", "consumo_kwh", "tempo_s"]],
                hovertemplate=(
                    "<b>Trecho %{x}: %{customdata[0]}</b><br>"
                    "LN₂ Restante: <b>%{y:.2f} L</b><br>"
                    "Consumo LIM no Trecho: <b>%{customdata[1]:.3f} kWh</b><br>"
                    "Tempo de Percurso: <b>%{customdata[2]:.1f} s</b><extra></extra>"
                ),
            )
        )
        fig_ln2.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0E1117",
            plot_bgcolor="#161A24",
            yaxis=dict(title="LN₂ Útil (L)", range=[0, 38]),
            xaxis=dict(title="Sequência de Trechos (passe o mouse para detalhes)"),
            margin=dict(l=20, r=20, t=20, b=30),
            height=340,
            showlegend=False,
        )
        st.plotly_chart(fig_ln2, use_container_width=True)


def renderizar_painel_ia_e_tabela(
    df: pd.DataFrame,
    assistente: AssistenteMagLev,
    historico_excecoes: list,
    chave_prefixo: str,
) -> None:
    """Renderiza o Copiloto Operacional (IA), log de exceções e tabela detalhada."""
    st.divider()
    aba_ia, aba_tabela = st.tabs(
        [
            ":material/psychology: Copiloto de Diagnóstico Operacional (IA)",
            ":material/table_chart: Tabela Detalhada de Telemetria",
        ]
    )

    with aba_ia:
        idx_pior = df["altura_levitacao_mm"].idxmin()
        pior_linha = df.loc[idx_pior].to_dict()
        pior_linha["nivel_ln2_restante_l"] = float(df["nivel_ln2_restante_l"].iloc[-1])

        diag = assistente.diagnosticar_risco_seguranca(pior_linha)
        nivel = diag["nivel_risco"]

        if nivel == "VERMELHO":
            st.error(
                f"**Alerta Crítico de Segurança:** {diag['recomendacao_ia']}",
                icon=":material/error:",
            )
        elif nivel == "AMARELO":
            st.warning(
                f"**Atenção Operacional:** {diag['recomendacao_ia']}",
                icon=":material/warning:",
            )
        else:
            st.success(
                f"**Status Operacional:** {diag['recomendacao_ia']}",
                icon=":material/check_circle:",
            )

        st.caption(f"Resumo Telemétrico: {diag['parecer_tecnico']}")
        for alerta in diag["alertas"]:
            st.markdown(f"- {alerta}")

        col_btn_ia, col_status_ia = st.columns([1, 2])
        with col_btn_ia:
            if st.button(
                "Gerar Parecer Técnico Completo",
                icon=":material/analytics:",
                key=f"{chave_prefixo}_btn_parecer",
                use_container_width=True,
            ):
                with st.spinner("Analisando telemetria HTS e LIM..."):
                    st.session_state[f"{chave_prefixo}_parecer_md"] = (
                        assistente.analisar_viagem_completa(df, historico_excecoes)
                    )
        with col_status_ia:
            if assistente.ia_ativa:
                st.info(
                    "Chave API GEMINI ativa (AIza / AQ). Clique em gerar parecer ou envie uma pergunta abaixo.",
                    icon=":material/check_circle:",
                )
            else:
                st.caption(
                    "Modo determinístico local ativo. Informe sua Chave API GEMINI (AIza... ou AQ....) na barra lateral para habilitar respostas generativas."
                )

        if f"{chave_prefixo}_parecer_md" in st.session_state:
            st.markdown(st.session_state[f"{chave_prefixo}_parecer_md"])

        with st.expander(
            "Perguntar ao Engenheiro Copiloto sobre esta Telemetria",
            icon=":material/chat:",
        ):
            pergunta = st.text_input(
                "Ex: Qual trecho teve menor altura de levitação e por quê?",
                key=f"{chave_prefixo}_pergunta_ia",
            )
            if (
                st.button(
                    "Enviar Pergunta",
                    icon=":material/send:",
                    key=f"{chave_prefixo}_enviar_pergunta",
                )
                and pergunta.strip()
            ):
                with st.spinner("Consultando Copiloto..."):
                    resposta = assistente.responder_pergunta_engenheiro(pergunta, df)
                st.markdown(resposta)

        if historico_excecoes:
            with st.expander(
                f"Registro Auditável de Exceções Tratadas ({len(historico_excecoes)})",
                icon=":material/warning:",
            ):
                st.dataframe(pd.DataFrame(historico_excecoes), use_container_width=True)

    with aba_tabela:
        st.dataframe(df, use_container_width=True)
        csv_bytes = df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
        st.download_button(
            label="Baixar Telemetria (CSV)",
            icon=":material/download:",
            data=csv_bytes,
            file_name="telemetria_maglev_cobra.csv",
            mime="text/csv",
            key=f"{chave_prefixo}_download_csv",
        )


# BARRA LATERAL
with st.sidebar:
    st.markdown("### :material/tune: Painel de Controle")

    if TEM_OPTION_MENU:
        modo_operacao = option_menu(
            menu_title=None,
            options=["Análise Completa", "Modo Tempo Real"],
            icons=["bar-chart-line", "play-circle"],
            default_index=0,
            styles={
                "container": {"padding": "4px", "background-color": "#161A24"},
                "icon": {"color": "#FFFFFF", "font-size": "16px"},
                "nav-link": {
                    "font-size": "14px",
                    "text-align": "left",
                    "margin": "2px",
                    "color": "#FAFAFA",
                    "--hover-color": "#262730",
                },
                "nav-link-selected": {
                    "background-color": "#FF4B4B",
                    "color": "#FFFFFF",
                },
            },
        )
    else:
        modo_operacao = st.radio(
            "Modo de Simulação",
            ["Análise Completa", "Modo Tempo Real"],
            index=0,
        )

    st.divider()
    st.markdown("### :material/settings: Parâmetros de Operação")

    velocidade_kmh = st.slider(
        "Velocidade de Cruzeiro (km/h)",
        min_value=20.0,
        max_value=100.0,
        value=45.0,
        step=5.0,
    )
    massa_vazia = st.number_input(
        "Massa Vazia do Módulo (kg)",
        min_value=1000.0,
        max_value=25000.0,
        value=8400.0,
        step=100.0,
    )
    capacidade_max = int(
        st.number_input(
            "Capacidade Máxima (pax)",
            min_value=5,
            max_value=60,
            value=20,
            step=1,
        )
    )
    modo_estrito = st.toggle(
        "Modo Estrito de Segurança",
        value=False,
        help="Se ativado, bloqueia imediatamente a operação ao atingir superlotação ou levitação <= 3,0 mm.",
    )

    with st.expander("Chave API Gemini (Opcional)", icon=":material/key:"):
        api_key_input = st.text_input(
            "Chave API GEMINI (AIza... ou AQ....)",
            type="password",
            value=obter_chave_gemini() or "",
            placeholder="Cole sua chave AIza... ou AQ.... aqui",
        )

    chave_resolvida = obter_chave_gemini(api_key_input)
    assistente_global = AssistenteMagLev(api_key=chave_resolvida)

    # Garante suporte universal (AIza... e AQ....) no cliente interno de AssistenteMagLev
    if chave_resolvida:
        cliente_universal = criar_cliente_gemini(chave_resolvida)
        if cliente_universal is not None:
            assistente_global.api_key = chave_resolvida
            assistente_global._cliente = cliente_universal
            assistente_global._sdk_tipo = "google-genai"
            assistente_global.ultimo_erro_api = None

    # --- CONTROLES ESPECÍFICOS DO MODO ANÁLISE COMPLETA ---
    btn_simular_escala = False
    if modo_operacao == "Análise Completa":
        st.divider()
        st.markdown("### :material/schedule: Escala Operacional (Ida & Volta)")

        if "escala_blocos" not in st.session_state:
            st.session_state.escala_blocos = [
                criar_bloco_padrao("IDA"),
                criar_bloco_padrao("VOLTA"),
            ]

        total_etapas = len(st.session_state.escala_blocos)
        st.caption(f"Total programado na escala: **{total_etapas} percurso(s)**")

        for idx_bloco, bloco in enumerate(st.session_state.escala_blocos):
            renderizar_bloco_expander(idx_bloco, bloco)

        # --- 1. ADIÇÃO INDIVIDUAL COM ALTERNÂNCIA ESTRITA (IDA -> VOLTA -> IDA...) ---
        st.markdown("**Adicionar Trecho Individual**")
        ultimo_sentido = st.session_state.escala_blocos[-1]["sentido"]
        pode_adicionar_ida = ultimo_sentido == "VOLTA"
        pode_adicionar_volta = ultimo_sentido == "IDA"

        col_add1, col_add2 = st.columns(2)
        with col_add1:
            if st.button(
                "Nova IDA",
                icon=":material/add:",
                type="primary" if pode_adicionar_ida else "secondary",
                disabled=not pode_adicionar_ida,
                use_container_width=True,
                key="btn_add_ida",
            ):
                st.session_state.escala_blocos.append(criar_bloco_padrao("IDA"))
                st.rerun()
        with col_add2:
            if st.button(
                "Nova VOLTA",
                icon=":material/add:",
                type="primary" if pode_adicionar_volta else "secondary",
                disabled=not pode_adicionar_volta,
                use_container_width=True,
                key="btn_add_volta",
            ):
                st.session_state.escala_blocos.append(criar_bloco_padrao("VOLTA"))
                st.rerun()

        # --- 2. ADIÇÃO EM LOTE ---
        st.markdown("**Adicionar Vários Percursos (Idas/Voltas)**")
        with st.form("form_adicionar_lote", clear_on_submit=False):
            qtd_lote = int(
                st.number_input(
                    "Quantidade de percursos a adicionar (par ou ímpar)",
                    min_value=1,
                    max_value=None,
                    value=2,
                    step=1,
                    help="Ex.: se a escala termina em VOLTA e você digitar 3, serão adicionados IDA → VOLTA → IDA.",
                )
            )
            submit_lote = st.form_submit_button(
                "Adicionar Percursos à Escala",
                icon=":material/playlist_add:",
                use_container_width=True,
            )

        if submit_lote and qtd_lote >= 1:
            for _ in range(qtd_lote):
                ult = st.session_state.escala_blocos[-1]["sentido"]
                prox_sentido = "IDA" if ult == "VOLTA" else "VOLTA"
                st.session_state.escala_blocos.append(criar_bloco_padrao(prox_sentido))
            st.rerun()

        col_rem1, col_rem2 = st.columns(2)
        with col_rem1:
            if st.button(
                "Remover Última",
                icon=":material/delete:",
                disabled=(len(st.session_state.escala_blocos) <= 1),
                use_container_width=True,
                key="btn_rem_ultima",
            ):
                st.session_state.escala_blocos.pop()
                st.rerun()
        with col_rem2:
            if st.button(
                "Resetar Escala",
                icon=":material/refresh:",
                use_container_width=True,
                key="btn_reset_escala",
            ):
                st.session_state.escala_blocos = [
                    criar_bloco_padrao("IDA"),
                    criar_bloco_padrao("VOLTA"),
                ]
                st.rerun()

        st.divider()
        btn_simular_escala = st.button(
            "Executar Simulação da Escala",
            icon=":material/play_arrow:",
            type="primary",
            use_container_width=True,
        )


# TÍTULO PRINCIPAL
st.title("Simulador Operacional MagLev-Cobra (UFRJ Fundão)")
st.caption(
    "Sistema de Levitação Supercondutora HTS (YBCO / LN₂) e Propulsão Linear LIM • Poli / COPPE / UFRJ"
)

# ANÁLISE COMPLETA
if modo_operacao == "Análise Completa":
    def executar_escala_completa() -> tuple:
        cobra = ModuloMagLev(
            id_modulo="Cobra-01",
            massa_vazia_kg=massa_vazia,
            capacidade_max=capacidade_max,
            modo_estrito=modo_estrito,
        )
        linha = LinhaMagLev("Circuito Fundão - Via Única", assistente_llm=assistente_global)
        erro_critico = None

        for bloco in st.session_state.escala_blocos:
            sentido_bloco = bloco["sentido"]
            fluxo_bloco = {k: v for k, v in bloco.items() if k != "sentido"}
            try:
                ok = linha.executar_percurso_sentido(
                    cobra,
                    sentido=sentido_bloco,
                    velocidade_kmh=velocidade_kmh,
                    fluxo_passageiros=fluxo_bloco,
                    gerar_boletim=False,
                    silencioso=True,
                )
                if not ok:
                    erro_critico = (
                        linha.historico_excecoes[-1]["mensagem"]
                        if linha.historico_excecoes
                        else "Operação interrompida por regra de segurança."
                    )
                    break
            except MagLevException as exc:
                erro_critico = str(exc)
                break

        return linha.obter_dataframe_telemetria(), linha.historico_excecoes, erro_critico

    if btn_simular_escala or "df_escala" not in st.session_state:
        df_res, exc_res, err_res = executar_escala_completa()
        st.session_state.df_escala = df_res
        st.session_state.exc_escala = exc_res
        st.session_state.err_escala = err_res

    if st.session_state.err_escala:
        st.error(
            f"**Simulação Interrompida (Modo Estrito):** {st.session_state.err_escala}",
            icon=":material/error:",
        )

    df_analise = st.session_state.df_escala
    if not df_analise.empty:
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("Distância Total", f"{df_analise['distancia_m'].sum() / 1000.0:.2f} km")
        k2.metric("Tempo em Movimento", f"{df_analise['tempo_s'].sum() / 60.0:.1f} min")
        k3.metric("Consumo Motor LIM", f"{df_analise['consumo_kwh'].sum():.2f} kWh")
        k4.metric("Mínima Levitação", f"{df_analise['altura_levitacao_mm'].min():.1f} mm")
        k5.metric("LN₂ Restante Final", f"{df_analise['nivel_ln2_restante_l'].iloc[-1]:.1f} L")

        renderizar_graficos_plotly(df_analise)
        renderizar_painel_ia_e_tabela(
            df_analise,
            assistente_global,
            st.session_state.exc_escala,
            chave_prefixo="analise",
        )
    else:
        st.warning("Nenhum trecho foi concluído antes da interrupção de segurança.")

# TEMPO REAL
else:
    def inicializar_estado_tempo_real() -> None:
        st.session_state.tr_modulo = ModuloMagLev(
            id_modulo="Cobra-01",
            massa_vazia_kg=massa_vazia,
            capacidade_max=capacidade_max,
            modo_estrito=modo_estrito,
        )
        st.session_state.tr_linha = LinhaMagLev(
            "Operação Tempo Real - Fundão", assistente_llm=assistente_global
        )
        st.session_state.tr_sentido = "IDA"
        st.session_state.tr_passo_idx = 0
        st.session_state.tr_encerrado = False
        st.session_state.tr_ultimo_erro = None

    if "tr_modulo" not in st.session_state:
        inicializar_estado_tempo_real()

    cobra_tr: ModuloMagLev = st.session_state.tr_modulo
    linha_tr: LinhaMagLev = st.session_state.tr_linha
    cobra_tr.modo_estrito = modo_estrito
    linha_tr.assistente_llm = assistente_global

    if not linha_tr.historico_telemetria:
        cobra_tr.massa_vazia_kg = float(massa_vazia)
        cobra_tr.capacidade_max = int(capacidade_max)

    sentido_atual: str = st.session_state.tr_sentido
    passo_idx: int = st.session_state.tr_passo_idx
    trecho_atual = TRECHOS_POR_SENTIDO[sentido_atual][passo_idx]

    badge_cls = "badge-ida" if sentido_atual == "IDA" else "badge-volta"
    lev_atual = (
        cobra_tr.criostato.calcular_altura_levitacao_mm(cobra_tr.massa_passageiros_kg)
        if cobra_tr.criostato.esta_supercondutendo()
        else 0.0
    )

    st.markdown(
        f"""
        <div class="status-card">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                <span class="{badge_cls}">SENTIDO {sentido_atual} • TRECHO {passo_idx + 1}/3</span>
                <span style="color:#94A3B8; font-size:0.88rem;">Distância do próximo trecho: <b>{trecho_atual['distancia_m']} m</b></span>
            </div>
            <span class="telemetry-label">Estação Atual → Próxima Parada</span>
            <h3 style="margin:4px 0 0 0; font-weight:600;">
                {trecho_atual['origem']} <span style="color:#64748B; margin:0 6px;">→</span> {trecho_atual['destino']}
            </h3>
            <div class="telemetry-strip">
                <div><span class="telemetry-label">Lotação</span><b>{cobra_tr.passageiros_atuais}/{cobra_tr.capacidade_max} pax</b></div>
                <div><span class="telemetry-label">Massa Total</span><b>{cobra_tr.massa_total_kg:.0f} kg</b></div>
                <div><span class="telemetry-label">Levitação Atual</span><b>{lev_atual:.2f} mm</b></div>
                <div><span class="telemetry-label">LN₂ Útil</span><b>{cobra_tr.criostato.nivel_ln2_l:.2f} L</b></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.tr_ultimo_erro:
        st.error(st.session_state.tr_ultimo_erro, icon=":material/error:")

    if not st.session_state.tr_encerrado:
        col_in1, col_in2, col_prev = st.columns([1, 1, 1.3])
        with col_in1:
            desembarque_estacao = int(
                st.number_input(
                    f"Desembarque em {trecho_atual['origem']}",
                    min_value=0,
                    max_value=int(cobra_tr.passageiros_atuais),
                    value=0,
                    step=1,
                    key=f"tr_des_{len(linha_tr.historico_telemetria)}",
                )
            )
        with col_in2:
            embarque_estacao = int(
                st.number_input(
                    f"Embarque em {trecho_atual['origem']}",
                    min_value=0,
                    max_value=60,
                    value=0,
                    step=1,
                    key=f"tr_emb_{len(linha_tr.historico_telemetria)}",
                )
            )

        pax_previsto = cobra_tr.passageiros_atuais - desembarque_estacao + embarque_estacao
        massa_pax_prev = pax_previsto * cobra_tr.PESO_MEDIO_PASSAGEIRO_KG
        lev_prevista = max(3.0, round(15.0 - (massa_pax_prev / 150.0), 2))

        with col_prev:
            st.info(
                f"**Prévia da Partida:**\n\n"
                f"Lotação: **{pax_previsto}/{cobra_tr.capacidade_max} pax** | "
                f"Levitação estimada: **{lev_prevista:.2f} mm**"
            )

        b1, b2, b3 = st.columns([2, 1.2, 1])
        with b1:
            partir = st.button(
                f"Partir para {trecho_atual['destino']}",
                icon=":material/arrow_forward:",
                type="primary",
                use_container_width=True,
                key=f"tr_go_{len(linha_tr.historico_telemetria)}",
            )
        with b2:
            terminar = st.button(
                "Terminar Agora",
                icon=":material/stop:",
                use_container_width=True,
                key="tr_stop",
            )
        with b3:
            reiniciar = st.button(
                "Reiniciar",
                icon=":material/refresh:",
                use_container_width=True,
                key="tr_reset",
            )

        if reiniciar:
            inicializar_estado_tempo_real()
            st.rerun()

        if terminar:
            st.session_state.tr_encerrado = True
            st.rerun()

        if partir:
            try:
                linha_tr.executar_trecho_individual(
                    modulo=cobra_tr,
                    sentido=sentido_atual,
                    estacao_origem=trecho_atual["origem"],
                    estacao_destino=trecho_atual["destino"],
                    velocidade_kmh=velocidade_kmh,
                    embarque=embarque_estacao,
                    desembarque_origem=desembarque_estacao,
                    desembarque_destino_final=0,
                    gerar_boletim=False,
                    silencioso=True,
                )
            except MagLevException as exc:
                st.session_state.tr_ultimo_erro = str(exc)
                if modo_estrito:
                    st.session_state.tr_encerrado = True
                st.rerun()
            else:
                st.session_state.tr_ultimo_erro = None
                st.session_state.tr_passo_idx += 1
                if st.session_state.tr_passo_idx >= 3:
                    st.session_state.tr_passo_idx = 0
                    st.session_state.tr_sentido = "VOLTA" if sentido_atual == "IDA" else "IDA"
                st.rerun()
    else:
        st.warning("**Operação em Tempo Real Encerrada.**", icon=":material/info:")
        if st.button(
            "Iniciar Novo Turno em Tempo Real",
            icon=":material/refresh:",
            type="primary",
        ):
            inicializar_estado_tempo_real()
            st.rerun()

    df_tr = linha_tr.obter_dataframe_telemetria()
    if not df_tr.empty:
        st.divider()
        tk1, tk2, tk3, tk4, tk5 = st.columns(5)
        tk1.metric("Trechos Executados", f"{len(df_tr)}")
        tk2.metric("Distância Acumulada", f"{df_tr['distancia_m'].sum() / 1000.0:.2f} km")
        tk3.metric("Consumo Acumulado LIM", f"{df_tr['consumo_kwh'].sum():.2f} kWh")
        tk4.metric("Mínima Levitação", f"{df_tr['altura_levitacao_mm'].min():.1f} mm")
        tk5.metric("LN₂ Restante", f"{df_tr['nivel_ln2_restante_l'].iloc[-1]:.2f} L")

        renderizar_graficos_plotly(df_tr)
        renderizar_painel_ia_e_tabela(
            df_tr,
            assistente_global,
            linha_tr.historico_excecoes,
            chave_prefixo="tempo_real",
        )
    else:
        st.caption("Ajuste o embarque/desembarque acima e clique em Partir para iniciar a telemetria ao vivo.")