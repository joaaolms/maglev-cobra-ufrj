from src.modulo_maglev import ModuloMagLev
from src.linha_maglev import LinhaMagLev
from src.exceptions import (
    EntradaPassageirosInvalidaError,
    PerdaSupercondutividadeError,
    SentidoInvalidoError,
    SuperlotacaoError,
    TrechoDescontinuoError,
)


def executar_bateria_testes_excecoes() -> None:
    print("\n" + "=" * 60)
    print("BATERIA DE TESTES DE EXCEÇÕES DE ENGENHARIA (MagLevException)")
    print("=" * 60)

    # Teste 1: Superlotação
    try:
        modulo_teste = ModuloMagLev(id_modulo="Cobra-Teste", capacidade_max=20)
        modulo_teste.embarcar_passageiros(25, silencioso=True)
    except SuperlotacaoError as e:
        print(f"[OK] SuperlotacaoError capturada: {e}")

    # Teste 2: Entrada negativa de passageiros
    try:
        modulo_teste.embarcar_passageiros(-3, silencioso=True)
    except EntradaPassageirosInvalidaError as e:
        print(f"[OK] EntradaPassageirosInvalidaError capturada: {e}")

    # Teste 3: Perda de supercondutividade por esgotamento de LN2
    try:
        modulo_seco = ModuloMagLev(id_modulo="Cobra-Criogenia")
        modulo_seco.criostato.nivel_ln2_l = 0.0
        modulo_seco.mover_trecho(400.0, 40.0, silencioso=True)
    except PerdaSupercondutividadeError as e:
        print(f"[OK] PerdaSupercondutividadeError capturada: {e}")

    # Teste 4: Sentido inválido e trecho descontínuo na linha
    linha_teste = LinhaMagLev()
    try:
        linha_teste.executar_percurso_sentido(ModuloMagLev(), sentido="NORTE", velocidade_kmh=40.0, silencioso=True)
    except SentidoInvalidoError as e:
        print(f"[OK] SentidoInvalidoError capturada: {e}")

    try:
        linha_teste.executar_trecho_individual(
            ModuloMagLev(),
            sentido="IDA",
            estacao_origem="Reitoria",
            estacao_destino="Hospital Universitário (HU)",
            velocidade_kmh=45.0,
        )
    except TrechoDescontinuoError as e:
        print(f"[OK] TrechoDescontinuoError capturada: {e}")


def main() -> None:
    cobra = ModuloMagLev(id_modulo="Cobra-01", massa_vazia_kg=8400.0, capacidade_max=20)
    linha = LinhaMagLev(nome_linha="Circuito Campus Ilha do Fundão - Via Única")

    df_telemetria = linha.simular_ciclo_completo(
        modulo=cobra,
        num_ciclos=1,
        velocidade_kmh=45.0,
        gerar_boletim=True,
    )

    print("\n=== RESUMO DA TELEMETRIA COLETADA ===")
    colunas_exibicao = [
        "sentido",
        "estacao_origem",
        "estacao_destino",
        "passageiros_a_bordo",
        "altura_levitacao_mm",
        "nivel_ln2_restante_l",
        "consumo_kwh",
    ]
    print(df_telemetria[colunas_exibicao].to_string(index=False))

    linha.salvar_telemetria_csv("data/telemetria_viagem.csv")
    executar_bateria_testes_excecoes()


if __name__ == "__main__":
    main()