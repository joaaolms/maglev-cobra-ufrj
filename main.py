from src.modulo_maglev import ModuloMagLev
from src.linha_maglev import LinhaMagLev
from src.exceptions import SuperlotacaoError


def executar_simulacao():
    print("=" * 60)
    print(" SIMULADOR DE OPERACAO MAGLEV-COBRA (UFRJ - CAMPUS FUNDAO)")
    print("=" * 60)

    cobra = ModuloMagLev(id_modulo="Cobra-01", massa_vazia_kg=1250.0, capacidade_max=30)
    linha_fundao = LinhaMagLev(nome_linha="Linha 1 - Via Unica Fundao")

    velocidade_operacao_kmh = 45.0
    df_resultado = linha_fundao.simular_ciclo_completo(
        cobra,
        num_ciclos=1,
        velocidade_kmh=velocidade_operacao_kmh
    )

    print("\n" + "=" * 60)
    print(" RESUMO EXECUTIVO DA VIAGEM DE TELEMETRIA")
    print("=" * 60)

    if not df_resultado.empty:
        consumo_total_kwh = df_resultado["consumo_kwh"].sum()
        distancia_total_km = df_resultado["distancia_m"].sum() / 1000.0
        tempo_total_min = df_resultado["tempo_s"].sum() / 60.0
        ln2_final_l = df_resultado["nivel_ln2_restante_l"].iloc[-1]

        print(f"- Percurso Total Percorrido: {distancia_total_km:.2f} km")
        print(f"- Tempo Total em Movimento: {tempo_total_min:.1f} minutos")
        print(f"- Consumo Eletrico Total do Motor: {consumo_total_kwh:.3f} kWh")
        print(f"- Nivel de LN2 Restante no Criostato: {ln2_final_l:.1f} Litros")

        linha_fundao.salvar_telemetria_csv("data/telemetria_viagem.csv")
    else:
        print("[AVISO] A simulacao foi encerrada prematuramente por falha tecnica.")

    print("\n--- TESTANDO EXCECAO DE SUPERLOTACAO ---")
    try:
        cobra_teste = ModuloMagLev("Cobra-Teste", capacidade_max=30)
        cobra_teste.embarcar_passageiros(50)
    except SuperlotacaoError as err:
        print(f"[SUCESSO] Excecao SuperlotacaoError capturada com sucesso: {err}")


if __name__ == "__main__":
    executar_simulacao()