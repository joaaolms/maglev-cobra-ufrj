try:
    from src.exceptions import ParametroOperacionalInvalidoError
except ModuleNotFoundError:
    from exceptions import ParametroOperacionalInvalidoError


class MotorLinear:
    VELOCIDADE_MAX_PROJETO_KMH: float = 120.0

    def __init__(self, potencia_nominal_kw: float = 120.0, eficiencia: float = 0.88) -> None:
        if potencia_nominal_kw <= 0:
            raise ParametroOperacionalInvalidoError(
                "A potência nominal do motor deve ser um valor estritamente positivo."
            )
        if not (0.0 < eficiencia <= 1.0):
            raise ParametroOperacionalInvalidoError(
                "A eficiência do motor deve estar no intervalo entre 0.0 e 1.0 (ex: 0.88 para 88%)."
            )

        self.potencia_nominal_kw: float = float(potencia_nominal_kw)
        self.eficiencia: float = float(eficiencia)
        self.frequencia_hz: float = 0.0
        self.em_operacao: bool = False

    def ajustar_velocidade_frequencia(self, velocidade_alvo_kmh: float) -> float:
        if velocidade_alvo_kmh < 0 or velocidade_alvo_kmh > self.VELOCIDADE_MAX_PROJETO_KMH:
            raise ParametroOperacionalInvalidoError(
                f"Velocidade alvo inválida ({velocidade_alvo_kmh} km/h). "
                f"Deve estar entre 0 e {self.VELOCIDADE_MAX_PROJETO_KMH} km/h."
            )

        if velocidade_alvo_kmh == 0:
            self.frequencia_hz = 0.0
            self.em_operacao = False
        else:
            self.em_operacao = True
            self.frequencia_hz = round(velocidade_alvo_kmh * 1.2, 2)

        return self.frequencia_hz

    def calcular_consumo_kwh(
        self,
        velocidade_kmh: float,
        tempo_segundos: float,
        massa_total_kg: float = 8400.0,
    ) -> float:
        if velocidade_kmh < 0 or tempo_segundos < 0:
            raise ParametroOperacionalInvalidoError(
                "Velocidade e tempo de viagem não podem ser valores negativos."
            )
        if velocidade_kmh == 0 or tempo_segundos == 0:
            return 0.0

        self.ajustar_velocidade_frequencia(velocidade_kmh)

        fator_carga_vel = min(1.0, velocidade_kmh / 70.0)  # 70 km/h como regime nominal de viagem
        fator_inercial_massa = 1.0 + 0.12 * max(0.0, (massa_total_kg - 8400.0) / 1400.0)
        potencia_efetiva_kw = (
            self.potencia_nominal_kw * fator_carga_vel * fator_inercial_massa
        ) / self.eficiencia

        horas = tempo_segundos / 3600.0
        consumo_kwh = potencia_efetiva_kw * horas
        return round(consumo_kwh, 3)

    def desligar(self) -> None:
        self.frequencia_hz = 0.0
        self.em_operacao = False

    def __str__(self) -> str:
        status = f"EM OPERACAO ({self.frequencia_hz} Hz)" if self.em_operacao else "DESLIGADO"
        return (
            f"[Motor Linear LIM] Potencia: {self.potencia_nominal_kw} kW | "
            f"Eficiencia: {self.eficiencia*100:.0f}% | Status: {status}"
        )


if __name__ == "__main__":
    print("=== TESTANDO A CLASSE MOTOR LINEAR ===")
    motor = MotorLinear()
    print(motor)

    consumo = motor.calcular_consumo_kwh(velocidade_kmh=40.0, tempo_segundos=120)
    print(f"[CONSUMO] Consumo em percurso de 120s a 40 km/h: {consumo} kWh")
    print(motor)