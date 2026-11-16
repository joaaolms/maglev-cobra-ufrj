import os
from typing import Dict, Any

class AssistenteMagLev:
    def __init__(self, api_key: str = None, modelo: str = "gemini-1.5-flash"):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("OPENAI_API_KEY")
        self.modelo = modelo
        self._cliente = None
        self._inicializar_cliente()

    def _inicializar_cliente(self):
        if self.api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self._cliente = genai.GenerativeModel(self.modelo)
            except Exception:
                self._cliente = None

    def gerar_boletim_estacao(self, telemetria: Dict[str, Any]) -> str:
        prompt = (
            f"Voce e o assistente de IA do sistema MagLev-Cobra da UFRJ.\n"
            f"Analise a telemetria do trecho [{telemetria.get('estacao_origem')} -> {telemetria.get('estacao_destino')}]:\n"
            f"- Veiculo: {telemetria.get('id_modulo')}\n"
            f"- Massa Total: {telemetria.get('massa_total_kg')} kg\n"
            f"- Altura de Levitacao: {telemetria.get('altura_levitacao_mm')} mm\n"
            f"- Nivel de LN2: {telemetria.get('nivel_ln2_restante_l')} Litros\n"
            f"- Consumo Eletrico: {telemetria.get('consumo_kwh')} kWh\n"
            f"- Tempo de Deslocamento: {telemetria.get('tempo_s')} s\n"
            f"Escreva um boletim operacional curto (2-3 frases) resumindo a estabilidade HTS e o consumo."
        )

        if self._cliente:
            try:
                resposta = self._cliente.generate_content(prompt)
                return resposta.text.strip()
            except Exception:
                pass

        return self._gerar_boletim_offline(telemetria)

    def diagnosticar_risco_seguranca(self, telemetria: Dict[str, Any]) -> Dict[str, Any]:

        altura = telemetria.get("altura_levitacao_mm", 15.0)
        ln2 = telemetria.get("nivel_ln2_restante_l", 32.0)
        massa = telemetria.get("massa_total_kg", 8400.0)

        alertas = []
        nivel_risco = "VERDE"
        risco_levitacao = False
        risco_ln2 = False

        # Análise de Levitação / Peso de Passageiros
        if altura <= 3.0:
            alertas.append("[ALERTA CRÍTICO] Altura de levitação no limite mínimo de 3.0 mm. Risco de atrito mecânico por superlotação.")
            nivel_risco = "VERMELHO"
            risco_levitacao = True
        elif altura <= 5.0:
            alertas.append("[ATENÇÃO] Altura de levitação reduzida devido à carga elevada de passageiros.")
            nivel_risco = "AMARELO" if nivel_risco != "VERMELHO" else "VERMELHO"
            risco_levitacao = True

        # Análise de Nível de LN2
        if ln2 <= 10.0:
            alertas.append("[ALERTA CRÍTICO] Reservatório de LN2 em nível crítico (< 10L). Necessária recarga imediata.")
            nivel_risco = "VERMELHO"
            risco_ln2 = True
        elif ln2 <= 20.0:
            alertas.append("[ATENÇÃO] Reservatório de LN2 abaixo de 40% da capacidade útil.")
            nivel_risco = "AMARELO" if nivel_risco != "VERMELHO" else "VERMELHO"
            risco_ln2 = True

        # Tipo específico de alerta
        if risco_levitacao and risco_ln2:
            recomendacao = "ATENÇÃO CRÍTICA: Recomenda-se desembarcar passageiros para reduzir a carga E programar recarga de LN2 no pátio."
        elif risco_levitacao:
            recomendacao = "ALERTA DE CARGA: Recomenda-se limitar o embarque e desembarcar passageiros nas próximas estações para restaurar a levitação nominal (LN2 está em nível seguro)."
        elif risco_ln2:
            recomendacao = "ALERTA TÉRMICO: Recomenda-se programar a recarga de LN2 no pátio na próxima parada (Levitação e carga estão nominais)."
        else:
            recomendacao = "SISTEMAS OPERACIONAIS: Todos os sistemas operando dentro dos padrões nominais de estabilidade HTS, levitação e propulsão LIM."

        return {
            "nivel_risco": nivel_risco,
            "alertas": alertas,
            "recomendacao_ia": recomendacao,
            "parecer_tecnico": f"Massa: {massa:.0f}kg | Levitação: {altura:.1f}mm | LN2 Útil: {ln2:.1f}L"
        }

    def _gerar_boletim_offline(self, t: Dict[str, Any]) -> str:
        status_lev = "estavel" if t.get("altura_levitacao_mm", 0) > 5.0 else "no limite de seguranca"
        return (
            f"[BOLETIM ASSISTENTE LLM - {t.get('id_modulo')}] Chegada a estacao [{t.get('estacao_destino')}] "
            f"registrada em {t.get('tempo_s')}s. Levitacao supercondutora {status_lev} ({t.get('altura_levitacao_mm')} mm), "
            f"consumo de {t.get('consumo_kwh')} kWh no trecho."
        )