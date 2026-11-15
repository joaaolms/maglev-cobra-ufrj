import os
import pandas as pd
from typing import List, Dict

try:
    from src.modulo_maglev import ModuloMagLev
    from src.exceptions import (
        MagLevException,
        SuperlotacaoError,
        PerdaSupercondutividadeError,
        LimiteLevitacaoSegurancaError,
        EntradaPassageirosInvalidaError
    )
except ModuleNotFoundError:
    from modulo_maglev import ModuloMagLev
    from exceptions import (
        MagLevException,
        SuperlotacaoError,
        PerdaSupercondutividadeError,
        LimiteLevitacaoSegurancaError,
        EntradaPassageirosInvalidaError
    )


class LinhaMagLev:
    def __init__(self, nome_linha: str = "Linha Via Unica Fundao"):
        self.nome_linha = nome_linha
        self.estacoes = [
            {"nome": "Reitoria", "distancia_proxima_m": 2400.0},
            {"nome": "Centro de Tecnologia (CT)", "distancia_proxima_m": 2600.0},
            {"nome": "EEFD / Educacao Fisica", "distancia_proxima_m": 400.0},
            {"nome": "Hospital Universitario (HU)", "distancia_proxima_m": 0.0}
        ]
        self.historico_telemetria: List[Dict] = []

    def executar_percurso_sentido(self, modulo: ModuloMagLev, sentido: str, velocidade_kmh: float, pax_embarque: int = 10, pax_desembarque: int = 5):
        estacoes_rota = self.estacoes.copy() if sentido == "IDA" else list(reversed(self.estacoes))

        print(f"\n[TRILHO UNICO - {sentido}] {modulo.id_modulo} partindo de {estacoes_rota[0]['nome']}...")

        for i in range(len(estacoes_rota) - 1):
            estacao_atual = estacoes_rota[i]
            proxima_estacao = estacoes_rota[i + 1]
            distancia_m = estacao_atual["distancia_proxima_m"] if sentido == "IDA" else proxima_estacao["distancia_proxima_m"]

            print(f"\n[ESTACAO] Parada em [{estacao_atual['nome']}]")

            try:
                modulo.desembarcar_passageiros(pax_desembarque)
                modulo.embarcar_passageiros(pax_embarque)
            except EntradaPassageirosInvalidaError as e:
                print(f"[AVISO] Entrada de Passageiros Invalida: {e}")
            except SuperlotacaoError as e:
                print(f"[ALERTA SUPERLOTACAO] {e}")
                print("   -> Lotacao ajustada para a capacidade maxima do veiculo.")
                modulo.passageiros_atuais = modulo.capacidade_max

            print(f"[TRECHO] [{estacao_atual['nome']}] -> [{proxima_estacao['nome']}] ({distancia_m}m)...")

            try:
                telemetria = modulo.mover_trecho(distancia_m, velocidade_kmh)
            except PerdaSupercondutividadeError as e:
                print(f"[FALHA CRITICA] Perda de Levitacao: {e}")
                print("   -> Freio de emergencia ativado! Trem parado no trilho.")
                return False
            except LimiteLevitacaoSegurancaError as e:
                print(f"[PERIGO MECANICO] {e}")
                return False
            except MagLevException as e:
                print(f"[ERRO OPERACIONAL] {e}")
                return False
            else:
                telemetria["sentido"] = sentido
                telemetria["estacao_origem"] = estacao_atual["nome"]
                telemetria["estacao_destino"] = proxima_estacao["nome"]
                telemetria["id_modulo"] = modulo.id_modulo
                self.historico_telemetria.append(telemetria)
            finally:
                altura_str = (
                    f"{modulo.criostato.calcular_altura_levitacao_mm(modulo.massa_total_kg):.1f}"
                    if modulo.criostato.esta_supercondutendo()
                    else "0.0"
                )
                print(f"   [Status {modulo.id_modulo}] LN2: {modulo.criostato.nivel_ln2_l:.1f}L | Altura: {altura_str}mm")

        return True

    def simular_ciclo_completo(self, modulo: ModuloMagLev, num_ciclos: int = 1, velocidade_kmh: float = 45.0):
        print(f"\n=== INICIANDO OPERACAO EM VIA UNICA ===")
        print(f"Veiculo: {modulo.id_modulo} | Ciclos programados: {num_ciclos}\n" + "="*55)

        for ciclo in range(1, num_ciclos + 1):
            print(f"\n--- CICLO {ciclo}/{num_ciclos} ---")
            ok_ida = self.executar_percurso_sentido(modulo, sentido="IDA", velocidade_kmh=velocidade_kmh)
            if not ok_ida:
                break
            ok_volta = self.executar_percurso_sentido(modulo, sentido="VOLTA", velocidade_kmh=velocidade_kmh)
            if not ok_volta:
                break

        print(f"\nSimulacao concluida.")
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