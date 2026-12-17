import json
import os
from typing import Any, Dict, List, Optional

import pandas as pd
import requests

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    from src.exceptions import (
        ChaveAPIAusenteError,
        FalhaComunicacaoLLMError,
        RespostaLLMInvalidaError,
    )
except ModuleNotFoundError:
    from exceptions import (
        ChaveAPIAusenteError,
        FalhaComunicacaoLLMError,
        RespostaLLMInvalidaError,
    )

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


class AssistenteMagLev:
    def __init__(
        self,
        api_key: Optional[str] = None,
        modelo: Optional[str] = None,
    ) -> None:
        chave_bruta = api_key or os.environ.get("OPENROUTER_API_KEY")
        self.api_key: Optional[str] = (
            chave_bruta.strip() if chave_bruta and chave_bruta.strip() else None
        )
        modelo_env = modelo or os.environ.get("OPENROUTER_MODEL") or "openrouter/free"
        self.modelo: str = modelo_env.strip()
        self.ultimo_erro_api: Optional[str] = None

    @property
    def ia_ativa(self) -> bool:
        return bool(self.api_key)

    def _gerar_texto_llm(self, prompt: str, exigir_api: bool = False) -> str:
        if not self.api_key:
            if exigir_api:
                raise ChaveAPIAusenteError(
                    "Chave OPENROUTER_API_KEY não configurada. Informe a chave no .env ou na barra lateral."
                )
            return ""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-OpenRouter-Title": "Simulador MagLev-Cobra UFRJ",
        }
        payload = {
            "model": self.modelo,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Você é um engenheiro especialista em sistemas MagLev supercondutores (HTS/YBCO/LN2) "
                        "e propulsão linear (LIM) no projeto MagLev-Cobra da UFRJ. Responda em português "
                        "de forma técnica, objetiva e clara."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
        }

        try:
            resp = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=30)
            resp.raise_for_status()
            dados = resp.json()

            choices = dados.get("choices") or []
            if not choices:
                raise RespostaLLMInvalidaError("A resposta do OpenRouter não contém 'choices'.")

            mensagem = choices[0].get("message") or {}
            texto = (mensagem.get("content") or "").strip()
            if not texto:
                raise RespostaLLMInvalidaError("O modelo retornou conteúdo vazio no OpenRouter.")

            self.ultimo_erro_api = None
            return texto
        except RespostaLLMInvalidaError as exc:
            self.ultimo_erro_api = str(exc)
            raise
        except requests.RequestException as exc:
            detalhe = ""
            if getattr(exc, "response", None) is not None:
                detalhe = f" | HTTP {exc.response.status_code}: {exc.response.text[:250]}"
            msg = f"Falha na requisição ao OpenRouter: {exc}{detalhe}"
            self.ultimo_erro_api = msg
            raise FalhaComunicacaoLLMError(msg) from exc
        except Exception as exc:
            self.ultimo_erro_api = str(exc)
            raise FalhaComunicacaoLLMError(f"Erro inesperado ao consultar OpenRouter: {exc}") from exc

    def _formatar_aviso_erro_api(self) -> str:
        if not self.ultimo_erro_api:
            return ""
        return (
            f"\n\n> **Aviso da API OpenRouter:** Não foi possível concluir a chamada remota "
            f"(`{self.ultimo_erro_api}`)."
        )

    def gerar_boletim_estacao(self, telemetria: Dict[str, Any]) -> str:
        prompt = (
            f"Analise a telemetria do trecho [{telemetria.get('estacao_origem')} -> {telemetria.get('estacao_destino')}]:\n"
            f"- Veículo: {telemetria.get('id_modulo')}\n"
            f"- Passageiros a Bordo: {telemetria.get('passageiros_a_bordo')} pax\n"
            f"- Massa Total: {telemetria.get('massa_total_kg')} kg\n"
            f"- Altura de Levitação HTS: {telemetria.get('altura_levitacao_mm')} mm (limite mínimo: 3,0 mm)\n"
            f"- Nível de LN2: {telemetria.get('nivel_ln2_restante_l')} Litros\n"
            f"- Consumo Elétrico LIM: {telemetria.get('consumo_kwh')} kWh\n"
            f"- Tempo de Deslocamento: {telemetria.get('tempo_s')} s\n"
            "Escreva um boletim operacional técnico curto (2 frases objetivas) resumindo a estabilidade HTS e o consumo."
        )

        try:
            texto = self._gerar_texto_llm(prompt, exigir_api=False)
            if texto:
                return texto
        except Exception:
            pass

        return self._gerar_boletim_offline(telemetria)

    def diagnosticar_risco_seguranca(self, telemetria: Dict[str, Any]) -> Dict[str, Any]:
        altura = float(telemetria.get("altura_levitacao_mm", 15.0))
        ln2 = float(telemetria.get("nivel_ln2_restante_l", 32.0))
        massa = float(telemetria.get("massa_total_kg", 8400.0))

        alertas: List[str] = []
        nivel_risco = "VERDE"
        risco_levitacao = False
        risco_ln2 = False

        if altura <= 3.0:
            alertas.append(
                "[ALERTA CRÍTICO] Altura de levitação no limite mínimo de 3,0 mm. Risco de atrito mecânico por superlotação."
            )
            nivel_risco = "VERMELHO"
            risco_levitacao = True
        elif altura <= 5.0:
            alertas.append(
                "[ATENÇÃO] Altura de levitação reduzida (<= 5,0 mm) devido à carga elevada de passageiros."
            )
            nivel_risco = "AMARELO"
            risco_levitacao = True

        if ln2 <= 10.0:
            alertas.append(
                "[ALERTA CRÍTICO] Reservatório de LN2 em nível crítico (<= 10 L). Necessária recarga imediata."
            )
            nivel_risco = "VERMELHO"
            risco_ln2 = True
        elif ln2 <= 20.0:
            alertas.append(
                "[ATENÇÃO] Reservatório de LN2 abaixo de 20 L. Programar reabastecimento criogênico."
            )
            if nivel_risco != "VERMELHO":
                nivel_risco = "AMARELO"
            risco_ln2 = True

        if risco_levitacao and risco_ln2:
            recomendacao = (
                "ATENÇÃO CRÍTICA: Recomenda-se desembarcar passageiros para reduzir a carga "
                "E programar recarga de LN2 no pátio."
            )
        elif risco_levitacao:
            recomendacao = (
                "ALERTA DE CARGA: Recomenda-se limitar o embarque e desembarcar passageiros nas próximas estações "
                "para restaurar a levitação nominal (LN2 em nível seguro)."
            )
        elif risco_ln2:
            recomendacao = (
                "ALERTA TÉRMICO: Recomenda-se programar a recarga de LN2 no pátio na próxima parada "
                "(levitação e carga estão nominais)."
            )
        else:
            recomendacao = (
                "SISTEMAS OPERACIONAIS: Todos os sistemas operando dentro dos padrões nominais "
                "de estabilidade HTS, levitação e propulsão LIM."
            )

        return {
            "nivel_risco": nivel_risco,
            "alertas": alertas,
            "recomendacao_ia": recomendacao,
            "parecer_tecnico": f"Massa Pico: {massa:.0f} kg | Levitação Mínima: {altura:.2f} mm | LN2 Restante: {ln2:.2f} L",
        }

    def analisar_viagem_completa(
        self,
        df_telemetria: pd.DataFrame,
        historico_excecoes: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        if df_telemetria.empty:
            return "Nenhum dado de telemetria disponível para análise."

        resumo_dados = {
            "trechos_percorridos": int(len(df_telemetria)),
            "distancia_total_km": round(float(df_telemetria["distancia_m"].sum()) / 1000.0, 2),
            "consumo_total_kwh": round(float(df_telemetria["consumo_kwh"].sum()), 3),
            "levitacao_minima_mm": round(float(df_telemetria["altura_levitacao_mm"].min()), 2),
            "levitacao_media_mm": round(float(df_telemetria["altura_levitacao_mm"].mean()), 2),
            "ln2_final_l": round(float(df_telemetria["nivel_ln2_restante_l"].iloc[-1]), 2),
            "lotacao_maxima_pax": int(df_telemetria["passageiros_a_bordo"].max()),
            "velocidade_media_kmh": round(float(df_telemetria["velocidade_kmh"].mean()), 1),
            "excecoes_registradas": len(historico_excecoes or []),
        }

        prompt = (
            "Analise os indicadores consolidados desta simulação na Ilha do Fundão:\n"
            f"{json.dumps(resumo_dados, ensure_ascii=False, indent=2)}\n\n"
            "Produza um parecer técnico estruturado em 3 tópicos curtos em Markdown:\n"
            "1. **Estabilidade Magnética HTS (YBCO / NdFeB)**\n"
            "2. **Eficiência Energética do Motor Linear (LIM) e Autonomia de LN₂**\n"
            "3. **Recomendações Operacionais para a Escala**"
        )

        try:
            texto = self._gerar_texto_llm(prompt, exigir_api=False)
            if texto:
                return texto
        except Exception:
            pass

        status_hts = (
            "atingiu o piso mecânico de **3,0 mm** em trechos de pico, exigindo controle de embarque"
            if resumo_dados["levitacao_minima_mm"] <= 3.0
            else f"manteve margem segura em todo o percurso (mínimo de **{resumo_dados['levitacao_minima_mm']} mm**)"
        )
        parecer_local = (
            f"1. **Estabilidade Magnética HTS:** Com lotação máxima de **{resumo_dados['lotacao_maxima_pax']} passageiros**, "
            f"o gap magnético {status_hts}.\n"
            f"2. **Eficiência Energética LIM & Criogenia:** Foram consumidos **{resumo_dados['consumo_total_kwh']} kWh** "
            f"ao longo de **{resumo_dados['distancia_total_km']} km** (velocidade média de {resumo_dados['velocidade_media_kmh']} km/h), "
            f"encerrando com **{resumo_dados['ln2_final_l']} L** de LN₂ útil nos criostatos.\n"
            f"3. **Recomendação Operacional:** Operar em velocidade de cruzeiro entre **45 e 55 km/h** equilibra o tempo de ciclo "
            f"no Campus Fundão com o consumo específico (kWh/km) do inversor trifásico."
        )
        return parecer_local + self._formatar_aviso_erro_api()

    def responder_pergunta_engenheiro(
        self, pergunta: str, df_telemetria: pd.DataFrame
    ) -> str:
        tabela_resumo = df_telemetria[
            [
                "sentido",
                "estacao_origem",
                "estacao_destino",
                "passageiros_a_bordo",
                "altura_levitacao_mm",
                "nivel_ln2_restante_l",
                "consumo_kwh",
                "velocidade_kmh",
            ]
        ].to_dict(orient="records")

        prompt = (
            "Responda de forma clara, técnica e objetiva usando exclusivamente os dados abaixo:\n"
            f"TELEMETRIA: {json.dumps(tabela_resumo, ensure_ascii=False)}\n\n"
            f"PERGUNTA DO OPERADOR: {pergunta}"
        )

        try:
            texto = self._gerar_texto_llm(prompt, exigir_api=False)
            if texto:
                return texto
        except Exception:
            pass

        idx_min_lev = df_telemetria["altura_levitacao_mm"].idxmin()
        pior_trecho = df_telemetria.loc[idx_min_lev]
        resposta_local = (
            f"Com base na telemetria atual ({len(df_telemetria)} trechos), o ponto mais crítico ocorreu em "
            f"**[{pior_trecho['sentido']}] {pior_trecho['estacao_origem']} → {pior_trecho['estacao_destino']}**, "
            f"com **{pior_trecho['passageiros_a_bordo']} passageiros**, levitação de **{pior_trecho['altura_levitacao_mm']} mm** "
            f"e consumo acumulado de **{df_telemetria['consumo_kwh'].sum():.3f} kWh**."
        )
        if self.ultimo_erro_api:
            return resposta_local + self._formatar_aviso_erro_api()
        return (
            resposta_local
            + " *(Informe sua Chave API OpenRouter na barra lateral para respostas generativas livres.)*"
        )

    def _gerar_boletim_offline(self, t: Dict[str, Any]) -> str:
        status_lev = (
            "estável"
            if float(t.get("altura_levitacao_mm", 0)) > 5.0
            else "próxima ao limite de segurança"
        )
        return (
            f"[BOLETIM ASSISTENTE - {t.get('id_modulo')}] Chegada a [{t.get('estacao_destino')}] "
            f"em {t.get('tempo_s')} s. Levitação supercondutora {status_lev} "
            f"({t.get('altura_levitacao_mm')} mm), consumo de {t.get('consumo_kwh')} kWh no trecho."
        )