try:
    from src.exceptions import PerdaSupercondutividadeError
except ModuleNotFoundError:
    from exceptions import PerdaSupercondutividadeError


class CriostatoHTS:
    def __init__(self, temp_critica_k: float = 92.0, cap_max_ln2_l: float = 50.0):
        self.temp_critica_k = temp_critica_k
        self.cap_max_ln2_l = cap_max_ln2_l
        self.nivel_ln2_l = cap_max_ln2_l
        self.temperatura_k = 77.0     # 77 Kelvin (ebulicao do LN2)
        self.altura_base_mm = 15.0    # 15 mm nominal sem carga

    def esta_supercondutendo(self) -> bool:
        return (self.temperatura_k < self.temp_critica_k) and (self.nivel_ln2_l > 0)

    def calcular_altura_levitacao_mm(self, massa_total_kg: float) -> float:
        if not self.esta_supercondutendo():
            raise PerdaSupercondutividadeError(
                f"Falha de levitacao: Temp={self.temperatura_k:.1f}K (Critica={self.temp_critica_k}K), "
                f"LN2={self.nivel_ln2_l:.1f}L."
            )

        deformacao_mm = massa_total_kg / 250.0
        altura_efetiva = self.altura_base_mm - deformacao_mm
        return max(3.0, round(altura_efetiva, 2))

    def refrigera_sistema(self, litros: float):
        if litros <= 0:
            raise ValueError("A quantidade de LN2 para refrigeracao deve ser maior que zero.")
        self.nivel_ln2_l = min(self.cap_max_ln2_l, self.nivel_ln2_l + litros)
        self.temperatura_k = 77.0
        print(f"[REFRIGERACAO] Reabastecimento concluido. Reservatorio em {self.nivel_ln2_l:.1f}L ({self.temperatura_k}K).")

    def simular_consumo_evaporacao(self, tempo_segundos: float):
        taxa_evaporacao_l_s = 0.005
        consumido = tempo_segundos * taxa_evaporacao_l_s
        self.nivel_ln2_l = max(0.0, self.nivel_ln2_l - consumido)

        if self.nivel_ln2_l == 0:
            self.temperatura_k += tempo_segundos * 0.5
            if self.temperatura_k > 300.0:
                self.temperatura_k = 300.0
            raise PerdaSupercondutividadeError("ALERTA: Reservatorio de LN2 esgotou! Temperatura subindo.")

    def __str__(self) -> str:
        status = "OPERACIONAL (SUPERCONDUTOR)" if self.esta_supercondutendo() else "FALHA DE LEVITACAO"
        return f"[Criostato HTS] Temp: {self.temperatura_k:.1f}K | Nivel LN2: {self.nivel_ln2_l:.1f}L | Status: {status}"