from typing import Optional

try:
    from src.exceptions import (
        CriogeniaLN2InsuficienteError,
        LimiteLevitacaoSegurancaError,
        ParametroOperacionalInvalidoError,
        PerdaSupercondutividadeError,
    )
except ModuleNotFoundError:
    from exceptions import (
        CriogeniaLN2InsuficienteError,
        LimiteLevitacaoSegurancaError,
        ParametroOperacionalInvalidoError,
        PerdaSupercondutividadeError,
    )


class CriostatoHTS:
    NUM_CRIOSTATOS_POR_MODULO: int = 8
    VOL_EXTERNO_UNITARIO_L: float = 6.0         # 40 cm x 15 cm x 10 cm (6 Litros)
    VOL_EXTERNO_TOTAL_L: float = 48.0           # 8 x 6,0 L = 48 Litros por módulo (4 por lado)
    CONSUMO_DIARIO_EVAPORACAO_L: float = 20.0   # 20 Litros/dia por módulo em repouso
    LIMITE_MINIMO_SEGURANCA_MM: float = 3.0     # Batente mecânico de segurança
    NIVEL_CRITICO_LN2_L: float = 5.0            # Reserva mínima de segurança criogênica

    def __init__(self, temp_critica_k: float = 92.0, cap_util_ln2_l: float = 32.0) -> None:
        if temp_critica_k <= 77.0:
            raise ParametroOperacionalInvalidoError(
                f"Temperatura crítica inválida ({temp_critica_k} K). Deve ser superior a 77 K."
            )
        if cap_util_ln2_l <= 0 or cap_util_ln2_l > self.VOL_EXTERNO_TOTAL_L:
            raise ParametroOperacionalInvalidoError(
                f"Capacidade útil de LN2 inválida ({cap_util_ln2_l} L). Deve estar entre 0 e {self.VOL_EXTERNO_TOTAL_L} L."
            )

        self.temp_critica_k: float = float(temp_critica_k)
        self.cap_max_ln2_l: float = float(cap_util_ln2_l)
        self.nivel_ln2_l: float = float(cap_util_ln2_l)
        self.temperatura_k: float = 77.0      # 77 Kelvin (-196 °C)
        self.altura_base_mm: float = 15.0     # 15 mm nominal sem carga de passageiros

    def esta_supercondutendo(self) -> bool:
        return (self.temperatura_k < self.temp_critica_k) and (self.nivel_ln2_l > 0.0)

    def calcular_altura_levitacao_mm(
        self, massa_passageiros_kg: float, estrito: bool = False
    ) -> float:
        """
        Calcula o gap magnético (mm) entre os criostatos e os trilhos de NdFeB.

        Em modo padrão (estrito=False), satura no piso mecânico de 3,0 mm
        Em modo estrito (estrito=True), lança LimiteLevitacaoSegurancaError ao atingir <= 3,0 mm
        """
        if massa_passageiros_kg < 0:
            raise ParametroOperacionalInvalidoError(
                f"A massa de passageiros não pode ser negativa ({massa_passageiros_kg} kg)."
            )

        if not self.esta_supercondutendo():
            raise PerdaSupercondutividadeError(
                f"Falha de levitação HTS: Temp={self.temperatura_k:.1f} K (Crítica={self.temp_critica_k} K), "
                f"LN2={self.nivel_ln2_l:.1f} L.",
                contexto={"temperatura_k": self.temperatura_k, "nivel_ln2_l": self.nivel_ln2_l},
            )

        deformacao_mm = massa_passageiros_kg / 150.0
        altura_efetiva = self.altura_base_mm - deformacao_mm
        altura_final = max(self.LIMITE_MINIMO_SEGURANCA_MM, round(altura_efetiva, 2))

        if estrito and altura_efetiva <= self.LIMITE_MINIMO_SEGURANCA_MM:
            raise LimiteLevitacaoSegurancaError(
                f"Segurança acionada: altura teórica de levitação ({altura_efetiva:.2f} mm) atingiu "
                f"o piso mínimo de {self.LIMITE_MINIMO_SEGURANCA_MM} mm.",
                contexto={
                    "altura_teorica_mm": round(altura_efetiva, 2),
                    "massa_passageiros_kg": massa_passageiros_kg,
                },
            )

        return altura_final

    def simular_consumo_evaporacao(self, tempo_segundos: float, estrito: bool = False) -> float:
        if tempo_segundos < 0:
            raise ParametroOperacionalInvalidoError(
                f"O tempo de deslocamento não pode ser negativo ({tempo_segundos} s)."
            )
        if tempo_segundos == 0:
            return self.nivel_ln2_l

        taxa_base_l_s = self.CONSUMO_DIARIO_EVAPORACAO_L / 86400.0  # ~0,000231 L/s em repouso
        taxa_operacional_l_s = taxa_base_l_s * 5.0                  # Incremento dinâmico em operação
        consumido = tempo_segundos * taxa_operacional_l_s
        self.nivel_ln2_l = max(0.0, self.nivel_ln2_l - consumido)

        if self.nivel_ln2_l == 0.0:
            self.temperatura_k = min(300.0, self.temperatura_k + tempo_segundos * 0.5)
            raise PerdaSupercondutividadeError(
                "ALERTA CRÍTICO: Reservatório de LN2 esgotado! Temperatura dos criostatos subindo acima de 92 K.",
                contexto={"temperatura_k": self.temperatura_k, "nivel_ln2_l": 0.0},
            )

        if estrito and self.nivel_ln2_l < self.NIVEL_CRITICO_LN2_L:
            raise CriogeniaLN2InsuficienteError(
                f"Reserva criogênica crítica: {self.nivel_ln2_l:.2f} L restantes "
                f"(mínimo operacional: {self.NIVEL_CRITICO_LN2_L:.1f} L).",
                contexto={"nivel_ln2_l": round(self.nivel_ln2_l, 2)},
            )

        return self.nivel_ln2_l

    def reabastecer_ln2(self, litros: Optional[float] = None) -> float:
        if litros is None:
            self.nivel_ln2_l = self.cap_max_ln2_l
        else:
            if litros <= 0:
                raise ParametroOperacionalInvalidoError(
                    f"O volume de recarga de LN2 deve ser positivo ({litros} L)."
                )
            self.nivel_ln2_l = min(self.cap_max_ln2_l, self.nivel_ln2_l + float(litros))

        self.temperatura_k = 77.0
        return self.nivel_ln2_l

    def resetar(self) -> None:
        self.nivel_ln2_l = self.cap_max_ln2_l
        self.temperatura_k = 77.0

    def __str__(self) -> str:
        status = "OPERACIONAL (SUPERCONDUTOR)" if self.esta_supercondutendo() else "FALHA DE LEVITAÇÃO"
        return (
            f"[Conjunto de {self.NUM_CRIOSTATOS_POR_MODULO} Criostatos] Vol Ext Total: {self.VOL_EXTERNO_TOTAL_L}L | "
            f"LN2 Útil: {self.nivel_ln2_l:.1f}/{self.cap_max_ln2_l}L | Temp: {self.temperatura_k:.1f}K (-196°C) | Status: {status}"
        )