try:
    from src.exceptions import PerdaSupercondutividadeError
except ModuleNotFoundError:
    from exceptions import PerdaSupercondutividadeError


class CriostatoHTS:
    NUM_CRIOSTATOS_POR_MODULO = 8
    VOL_EXTERNO_UNITARIO_L = 6.0        # 40 cm x 15 cm x 10 cm (6 Litros)
    VOL_EXTERNO_TOTAL_L = 48.0          # 8 x 6.0 L = 48 Litros por vagão (4 de cada lado)
    CONSUMO_DIARIO_EVAPORACAO_L = 20.0  # 20 Litros/dia por módulo 

    def __init__(self, temp_critica_k: float = 92.0, cap_util_ln2_l: float = 32.0):
        self.temp_critica_k = temp_critica_k
        self.cap_max_ln2_l = cap_util_ln2_l
        self.nivel_ln2_l = cap_util_ln2_l
        self.temperatura_k = 77.0     # 77 Kelvin (-196 °C)
        self.altura_base_mm = 15.0    # 15 mm nominal sem carga de passageiros

    def esta_supercondutendo(self) -> bool:
        return (self.temperatura_k < self.temp_critica_k) and (self.nivel_ln2_l > 0)

    def calcular_altura_levitacao_mm(self, massa_passageiros_kg: float) -> float:
        if not self.esta_supercondutendo():
            raise PerdaSupercondutividadeError(
                f"Falha de levitação: Temp={self.temperatura_k:.1f}K (Crítica={self.temp_critica_k}K), "
                f"LN2={self.nivel_ln2_l:.1f}L."
            )

        deformacao_mm = massa_passageiros_kg / 150.0
        altura_efetiva = self.altura_base_mm - deformacao_mm
        return max(3.0, round(altura_efetiva, 2))

    def simular_consumo_evaporacao(self, tempo_segundos: float):
        taxa_base_l_s = self.CONSUMO_DIARIO_EVAPORACAO_L / 86400.0  # ~0.000231 L/s em repouso
        taxa_operacional_l_s = taxa_base_l_s * 5.0  # Incremento dinâmico em movimento
        consumido = tempo_segundos * taxa_operacional_l_s
        self.nivel_ln2_l = max(0.0, self.nivel_ln2_l - consumido)

        if self.nivel_ln2_l == 0:
            self.temperatura_k += tempo_segundos * 0.5
            if self.temperatura_k > 300.0:
                self.temperatura_k = 300.0
            raise PerdaSupercondutividadeError("ALERTA: Reservatório de LN2 esgotou! Temperatura subindo.")

    def __str__(self) -> str:
        status = "OPERACIONAL (SUPERCONDUTOR)" if self.esta_supercondutendo() else "FALHA DE LEVITAÇÃO"
        return (
            f"[Conjunto de {self.NUM_CRIOSTATOS_POR_MODULO} Criostatos] Vol Ext Total: {self.VOL_EXTERNO_TOTAL_L}L | "
            f"LN2 Útil: {self.nivel_ln2_l:.1f}/{self.cap_max_ln2_l}L | Temp: {self.temperatura_k:.1f}K (-196°C) | Status: {status}"
        )