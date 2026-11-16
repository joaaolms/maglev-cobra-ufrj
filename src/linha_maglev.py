import os
import pandas as pd
from typing import List, Dict

try:
    from src.modulo_maglev import ModuloMagLev
    from src.llm_assistant import AssistenteMagLev
    from src.exceptions import (
        MagLevException,
        SuperlotacaoError,
        PerdaSupercondutividadeError,
        LimiteLevitacaoSegurancaError,
        EntradaPassageirosInvalidaError
    )
except ModuleNotFoundError:
    from modulo_maglev import ModuloMagLev
    from llm_assistant import AssistenteMagLev
    from exceptions import (
        MagLevException,
        SuperlotacaoError,
        PerdaSupercondutividadeError,
        LimiteLevitacaoSegurancaError,
        EntradaPassageirosInvalidaError
    )


class LinhaMagLev:
    def __init__(self, nome_linha: str = "Linha Via Única Fundão"):
        self.nome_linha = nome_linha
        self.estacoes = [
            {"nome": "Reitoria", "distancia_proxima_m": 2400.0},
            {"nome": "Centro de Tecnologia (CT)", "distancia_proxima_m": 2600.0},
            {"nome": "EEFD / Educação Física", "distancia_proxima_m": 400.0},
            {"nome": "Hospital Universitário (HU)", "distancia_proxima_m": 0.0}
        ]
        self.historico_telemetria: List[Dict] = []
        self.assistente_llm = AssistenteMagLev()

    def executar_percurso_sentido(
        self,
        modulo: ModuloMagLev,
        sentido: str,
        velocidade_kmh: float,
        fluxo_passageiros: Dict[str, Dict[str, int]] = None
    ) -> bool:
        
        estacoes_rota = self.estacoes.copy() if sentido == "IDA" else list(reversed(self.estacoes))

        # Ao iniciar o sentido VOLTA, zera a lotação anterior para o novo embarque do terminal
        if sentido == "VOLTA" or len(self.historico_telemetria) == 0:
            modulo.passageiros_atuais = 0

        print(f"\n[TRILHO ÚNICO - {sentido}] {modulo.id_modulo} partindo de {estacoes_rota[0]['nome']}...")

        for i in range(len(estacoes_rota) - 1):
            estacao_atual = estacoes_rota[i]
            proxima_estacao = estacoes_rota[i + 1]
            nome_estacao = estacao_atual["nome"]
            distancia_m = (
                estacao_atual["distancia_proxima_m"]
                if sentido == "IDA"
                else proxima_estacao["distancia_proxima_m"]
            )

            print(f"\n[ESTAÇÃO] Parada em [{nome_estacao}]")

            # Fluxo de passageiros por estação
            if fluxo_passageiros and nome_estacao in fluxo_passageiros:
                pax_emb = fluxo_passageiros[nome_estacao].get("embarque", 0)
                pax_des = fluxo_passageiros[nome_estacao].get("desembarque", 0)
            else:
                pax_emb = 10 if i == 0 else 5
                pax_des = 0 if i == 0 else 5

            # Movimento de passageiros (Desembarque primeiro, depois Embarque)
            try:
                if pax_des > 0:
                    modulo.desembarcar_passageiros(pax_des)
                if pax_emb > 0:
                    modulo.embarcar_passageiros(pax_emb)
            except EntradaPassageirosInvalidaError as e:
                print(f"[AVISO] Entrada de Passageiros Inválida: {e}")
            except SuperlotacaoError as e:
                print(f"[ALERTA SUPERLOTAÇÃO] {e}")

            print(f"[TRECHO] [{nome_estacao}] -> [{proxima_estacao['nome']}] ({distancia_m}m)...")

            # Movimentação física e registro de telemetria
            try:
                telemetria = modulo.mover_trecho(distancia_m, velocidade_kmh)
            except PerdaSupercondutividadeError as e:
                print(f"[FALHA CRÍTICA] Perda de Levitação: {e}")
                return False
            except LimiteLevitacaoSegurancaError as e:
                print(f"[PERIGO MECÂNICO] {e}")
                return False
            except MagLevException as e:
                print(f"[ERRO OPERACIONAL] {e}")
                return False
            else:
                telemetria["sentido"] = sentido
                telemetria["estacao_origem"] = nome_estacao
                telemetria["estacao_destino"] = proxima_estacao["nome"]
                telemetria["id_modulo"] = modulo.id_modulo
                telemetria["passageiros_a_bordo"] = modulo.passageiros_atuais

                boletim_llm = self.assistente_llm.gerar_boletim_estacao(telemetria)
                telemetria["boletim_llm"] = boletim_llm

                self.historico_telemetria.append(telemetria)
            finally:
                altura_str = (
                    f"{modulo.criostato.calcular_altura_levitacao_mm(modulo.massa_passageiros_kg):.1f}"
                    if modulo.criostato.esta_supercondutendo()
                    else "0.0"
                )
                print(f"   [Status {modulo.id_modulo}] LN2: {modulo.criostato.nivel_ln2_l:.1f}L | Altura: {altura_str}mm")

        # Desembarque final na estação terminal de chegada
        estacao_terminal = estacoes_rota[-1]["nome"]
        if fluxo_passageiros and estacao_terminal in fluxo_passageiros:
            pax_des_final = fluxo_passageiros[estacao_terminal].get("desembarque", 0)
            if pax_des_final > 0:
                print(f"\n[ESTAÇÃO TERMINAL] Chegada a [{estacao_terminal}]")
                modulo.desembarcar_passageiros(pax_des_final)

        return True

    def simular_ciclo_completo(self, modulo: ModuloMagLev, num_ciclos: int = 1, velocidade_kmh: float = 45.0):
        print(f"\n=== INICIANDO OPERAÇÃO EM VIA ÚNICA ===")
        print(f"Veículo: {modulo.id_modulo} | Ciclos programados: {num_ciclos}\n" + "=" * 55)

        for ciclo in range(1, num_ciclos + 1):
            print(f"\n--- CICLO {ciclo}/{num_ciclos} ---")
            ok_ida = self.executar_percurso_sentido(modulo, sentido="IDA", velocidade_kmh=velocidade_kmh)
            if not ok_ida:
                break
            ok_volta = self.executar_percurso_sentido(modulo, sentido="VOLTA", velocidade_kmh=velocidade_kmh)
            if not ok_volta:
                break

        print(f"\nSimulação concluída.")
        return self.obter_dataframe_telemetria()

    def obter_dataframe_telemetria(self) -> pd.DataFrame:
        return pd.DataFrame(self.historico_telemetria)

    def salvar_telemetria_csv(self, caminho_arquivo: str = "data/telemetria_viagem.csv"):
        df = self.obter_dataframe_telemetria()
        if not df.empty:
            pasta = os.path.dirname(caminho_arquivo)
            if pasta:
                os.makedirs(pasta, exist_ok=True)
            df.to_csv(caminho_arquivo, index=False, encoding="utf-8")
            print(f"\n[SALVO] Telemetria salva em: '{caminho_arquivo}'")