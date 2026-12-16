import os
from typing import Any, Dict, List, Optional

import pandas as pd

try:
    from src.modulo_maglev import ModuloMagLev
    from src.llm_assistant import AssistenteMagLev
    from src.exceptions import (
        CriogeniaLN2InsuficienteError,
        DesembarqueInvalidoError,
        EntradaPassageirosInvalidaError,
        EstacaoInexistenteError,
        ExportacaoDadosError,
        LimiteLevitacaoSegurancaError,
        MagLevException,
        PerdaSupercondutividadeError,
        SentidoInvalidoError,
        SuperlotacaoError,
        TelemetriaVaziaError,
        TrechoDescontinuoError,
    )
except ModuleNotFoundError:
    from modulo_maglev import ModuloMagLev
    from llm_assistant import AssistenteMagLev
    from exceptions import (
        CriogeniaLN2InsuficienteError,
        DesembarqueInvalidoError,
        EntradaPassageirosInvalidaError,
        EstacaoInexistenteError,
        ExportacaoDadosError,
        LimiteLevitacaoSegurancaError,
        MagLevException,
        PerdaSupercondutividadeError,
        SentidoInvalidoError,
        SuperlotacaoError,
        TelemetriaVaziaError,
        TrechoDescontinuoError,
    )


class LinhaMagLev:

    def __init__(
        self,
        nome_linha: str = "Linha Via Única Fundão",
        assistente_llm: Optional[AssistenteMagLev] = None,
    ) -> None:
        self.nome_linha: str = nome_linha
        self.estacoes: List[Dict[str, Any]] = [
            {"nome": "Reitoria", "distancia_proxima_m": 2400.0},
            {"nome": "Centro de Tecnologia (CT)", "distancia_proxima_m": 2600.0},
            {"nome": "EEFD / Educação Física", "distancia_proxima_m": 400.0},
            {"nome": "Hospital Universitário (HU)", "distancia_proxima_m": 0.0},
        ]
        self.historico_telemetria: List[Dict[str, Any]] = []
        self.historico_excecoes: List[Dict[str, Any]] = []
        self.assistente_llm: AssistenteMagLev = assistente_llm or AssistenteMagLev()

    def _obter_rota_sentido(self, sentido: str) -> List[Dict[str, Any]]:
        sentido_norm = str(sentido).strip().upper()
        if sentido_norm == "IDA":
            return self.estacoes.copy()
        if sentido_norm == "VOLTA":
            return list(reversed(self.estacoes))
        raise SentidoInvalidoError(
            f"Sentido de viagem inválido: '{sentido}'. Utilize 'IDA' ou 'VOLTA'."
        )

    def _nomes_estacoes_validas(self) -> List[str]:
        return [e["nome"] for e in self.estacoes]

    def _registrar_excecao(self, exc: MagLevException, trecho: str) -> None:
        item = exc.para_dict()
        item["trecho"] = trecho
        self.historico_excecoes.append(item)

    def executar_trecho_individual(
        self,
        modulo: ModuloMagLev,
        sentido: str,
        estacao_origem: str,
        estacao_destino: str,
        velocidade_kmh: float,
        embarque: int = 0,
        desembarque_origem: int = 0,
        desembarque_destino_final: int = 0,
        gerar_boletim: bool = False,
        silencioso: bool = True,
    ) -> Dict[str, Any]:
        sentido_norm = str(sentido).strip().upper()
        estacoes_rota = self._obter_rota_sentido(sentido_norm)
        nomes_validos = self._nomes_estacoes_validas()

        if estacao_origem not in nomes_validos:
            raise EstacaoInexistenteError(f"Estação de origem inexistente: '{estacao_origem}'.")
        if estacao_destino not in nomes_validos:
            raise EstacaoInexistenteError(f"Estação de destino inexistente: '{estacao_destino}'.")

        distancia_m: Optional[float] = None
        eh_ultimo_trecho_sentido = False

        for idx in range(len(estacoes_rota) - 1):
            if (
                estacoes_rota[idx]["nome"] == estacao_origem
                and estacoes_rota[idx + 1]["nome"] == estacao_destino
            ):
                distancia_m = (
                    estacoes_rota[idx]["distancia_proxima_m"]
                    if sentido_norm == "IDA"
                    else estacoes_rota[idx + 1]["distancia_proxima_m"]
                )
                eh_ultimo_trecho_sentido = idx == len(estacoes_rota) - 2
                break

        if distancia_m is None or distancia_m <= 0:
            raise TrechoDescontinuoError(
                f"Trecho inválido ou não adjacente no sentido {sentido_norm}: "
                f"'{estacao_origem}' -> '{estacao_destino}'."
            )

        rotulo_trecho = f"[{sentido_norm}] {estacao_origem} -> {estacao_destino}"
        alertas_trecho: List[str] = []

        # 1. Movimentação de passageiros na estação de embarque (desembarque antes do embarque)
        try:
            if desembarque_origem > 0:
                modulo.desembarcar_passageiros(int(desembarque_origem), silencioso=silencioso)
            if embarque > 0:
                modulo.embarcar_passageiros(int(embarque), silencioso=silencioso)
        except (EntradaPassageirosInvalidaError, DesembarqueInvalidoError) as e:
            self._registrar_excecao(e, rotulo_trecho)
            if modulo.modo_estrito:
                raise
            alertas_trecho.append(str(e))
        except SuperlotacaoError as e:
            self._registrar_excecao(e, rotulo_trecho)
            if modulo.modo_estrito:
                raise
            alertas_trecho.append(str(e))
            if not silencioso:
                print(f"[ALERTA SUPERLOTAÇÃO] {e}")

        # 2. Deslocamento físico entre as estações
        try:
            telemetria = modulo.mover_trecho(
                distancia_m, velocidade_kmh, silencioso=silencioso
            )
        except (
            PerdaSupercondutividadeError,
            CriogeniaLN2InsuficienteError,
            LimiteLevitacaoSegurancaError,
            MagLevException,
        ) as e:
            self._registrar_excecao(e, rotulo_trecho)
            raise
        else:
            telemetria["sentido"] = sentido_norm
            telemetria["estacao_origem"] = estacao_origem
            telemetria["estacao_destino"] = estacao_destino
            telemetria["id_modulo"] = modulo.id_modulo
            telemetria["passageiros_a_bordo"] = modulo.passageiros_atuais
            telemetria["alertas"] = " | ".join(alertas_trecho) if alertas_trecho else "Nominal"

            if gerar_boletim:
                telemetria["boletim_llm"] = self.assistente_llm.gerar_boletim_estacao(telemetria)
            else:
                telemetria["boletim_llm"] = self.assistente_llm._gerar_boletim_offline(telemetria)

            self.historico_telemetria.append(telemetria)

            # 3. Se chegou no terminal final do sentido, processa desembarque terminal
            if eh_ultimo_trecho_sentido and desembarque_destino_final > 0:
                try:
                    modulo.desembarcar_passageiros(
                        int(desembarque_destino_final), silencioso=silencioso
                    )
                except (EntradaPassageirosInvalidaError, DesembarqueInvalidoError) as e:
                    self._registrar_excecao(e, rotulo_trecho)
                    if modulo.modo_estrito:
                        raise

            return telemetria

    def executar_percurso_sentido(
        self,
        modulo: ModuloMagLev,
        sentido: str,
        velocidade_kmh: float,
        fluxo_passageiros: Optional[Dict[str, Dict[str, int]]] = None,
        gerar_boletim: bool = True,
        silencioso: bool = False,
    ) -> bool:
        sentido_norm = str(sentido).strip().upper()
        estacoes_rota = self._obter_rota_sentido(sentido_norm)
        nomes_validos = self._nomes_estacoes_validas()

        if fluxo_passageiros:
            for est_nome in fluxo_passageiros:
                if est_nome not in nomes_validos:
                    raise EstacaoInexistenteError(
                        f"Estação '{est_nome}' no fluxo de passageiros não existe na linha."
                    )

        if not silencioso:
            print(
                f"\n[TRILHO ÚNICO - {sentido_norm}] {modulo.id_modulo} partindo de "
                f"{estacoes_rota[0]['nome']} (Passageiros a bordo: {modulo.passageiros_atuais})..."
            )

        for i in range(len(estacoes_rota) - 1):
            nome_estacao = estacoes_rota[i]["nome"]
            proxima_estacao = estacoes_rota[i + 1]["nome"]

            if fluxo_passageiros is not None:
                mov = fluxo_passageiros.get(nome_estacao, {})
                pax_emb = int(mov.get("embarque", 0))
                pax_des = int(mov.get("desembarque", 0))
            else:
                pax_emb = 10 if i == 0 else 5
                pax_des = 0 if i == 0 else 5

            pax_des_final = 0
            if i == len(estacoes_rota) - 2 and fluxo_passageiros is not None:
                pax_des_final = int(fluxo_passageiros.get(proxima_estacao, {}).get("desembarque", 0))

            if not silencioso:
                print(f"\n[ESTAÇÃO] Parada em [{nome_estacao}]")

            try:
                self.executar_trecho_individual(
                    modulo=modulo,
                    sentido=sentido_norm,
                    estacao_origem=nome_estacao,
                    estacao_destino=proxima_estacao,
                    velocidade_kmh=velocidade_kmh,
                    embarque=pax_emb,
                    desembarque_origem=pax_des,
                    desembarque_destino_final=pax_des_final,
                    gerar_boletim=gerar_boletim,
                    silencioso=silencioso,
                )
            except PerdaSupercondutividadeError as e:
                if not silencioso:
                    print(f"[FALHA CRÍTICA] Perda de Levitação: {e}")
                return False
            except LimiteLevitacaoSegurancaError as e:
                if not silencioso:
                    print(f"[PERIGO MECÂNICO] {e}")
                return False
            except MagLevException as e:
                if not silencioso:
                    print(f"[ERRO OPERACIONAL] {e}")
                return False
            finally:
                if not silencioso:
                    altura_str = (
                        f"{modulo.criostato.calcular_altura_levitacao_mm(modulo.massa_passageiros_kg):.1f}"
                        if modulo.criostato.esta_supercondutendo()
                        else "0.0"
                    )
                    print(
                        f"   [Status {modulo.id_modulo}] LN2: {modulo.criostato.nivel_ln2_l:.1f}L | "
                        f"Altura: {altura_str}mm"
                    )

        return True

    def simular_ciclo_completo(
        self,
        modulo: ModuloMagLev,
        num_ciclos: int = 1,
        velocidade_kmh: float = 45.0,
        gerar_boletim: bool = True,
    ) -> pd.DataFrame:
        print("\n=== INICIANDO OPERAÇÃO EM VIA ÚNICA ===")
        print(f"Veículo: {modulo.id_modulo} | Ciclos programados: {num_ciclos}\n" + "=" * 55)

        for ciclo in range(1, num_ciclos + 1):
            print(f"\n--- CICLO {ciclo}/{num_ciclos} ---")
            ok_ida = self.executar_percurso_sentido(
                modulo, sentido="IDA", velocidade_kmh=velocidade_kmh, gerar_boletim=gerar_boletim
            )
            if not ok_ida:
                break
            ok_volta = self.executar_percurso_sentido(
                modulo, sentido="VOLTA", velocidade_kmh=velocidade_kmh, gerar_boletim=gerar_boletim
            )
            if not ok_volta:
                break

        print("\nSimulação concluída.")
        return self.obter_dataframe_telemetria()

    def obter_dataframe_telemetria(self) -> pd.DataFrame:
        return pd.DataFrame(self.historico_telemetria)

    def salvar_telemetria_csv(self, caminho_arquivo: str = "data/telemetria_viagem.csv") -> str:
        df = self.obter_dataframe_telemetria()
        if df.empty:
            raise TelemetriaVaziaError("Não há registros de telemetria para exportar.")

        try:
            pasta = os.path.dirname(caminho_arquivo)
            if pasta:
                os.makedirs(pasta, exist_ok=True)
            df.to_csv(caminho_arquivo, index=False, encoding="utf-8-sig")
            print(f"\n[SALVO] Telemetria salva em: '{caminho_arquivo}'")
            return caminho_arquivo
        except (OSError, PermissionError) as exc:
            raise ExportacaoDadosError(
                f"Falha ao salvar telemetria em '{caminho_arquivo}': {exc}"
            ) from exc

    def limpar_historico(self) -> None:
        self.historico_telemetria.clear()
        self.historico_excecoes.clear()