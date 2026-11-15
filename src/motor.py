class MotorLinear:
    def __init__(self, potencia_nominal_kw: float = 120.0, eficiencia: float = 0.88):
        """
        Inicializa o motor linear com validacao de parametros
        :param potencia_nominal_kw: Potencia maxima em kW (Padrao: 120 kW)
        :param eficiencia: Eficiencia energetica entre 0.0 e 1.0 (Padrao: 0.88 / 88%)
        """
        if potencia_nominal_kw <= 0:
            raise ValueError("A potencia nominal do motor deve ser um valor estritamente positivo.")
        if not (0.0 < eficiencia <= 1.0):
            raise ValueError("A eficiencia do motor deve estar no intervalo entre 0.0 e 1.0 (ex: 0.88 para 88%).")

        self.potencia_nominal_kw = potencia_nominal_kw
        self.eficiencia = eficiencia
        self.frequencia_hz = 0.0
        self.em_operacao = False

    def ajustar_velocidade_frequencia(self, velocidade_alvo_kmh: float):
        """Ajusta a frequencia do inversor para controlar a velocidade do veiculo"""
        if velocidade_alvo_kmh < 0:
            raise ValueError("A velocidade alvo nao pode ser negativa.")

        if velocidade_alvo_kmh == 0:
            self.frequencia_hz = 0.0
            self.em_operacao = False
        else:
            self.em_operacao = True
            # Relacao entre frequencia de alimentacao e velocidade do campo magnetico
            self.frequencia_hz = round(velocidade_alvo_kmh * 1.2, 2)

    def calcular_consumo_kwh(self, velocidade_kmh: float, tempo_segundos: float) -> float:
        """Calcula a energia eletrica consumida (kWh) em um trecho de simulacao"""
        if velocidade_kmh < 0 or tempo_segundos < 0:
            raise ValueError("Velocidade e tempo de viagem nao podem ser valores negativos.")
        if velocidade_kmh == 0 or tempo_segundos == 0:
            return 0.0

        self.ajustar_velocidade_frequencia(velocidade_kmh)

        fator_carga = min(1.0, velocidade_kmh / 70.0)  # 70 km/h como velocidade maxima nominal
        potencia_efetiva_kw = (self.potencia_nominal_kw * fator_carga) / self.eficiencia

        horas = tempo_segundos / 3600.0
        consumo_kwh = potencia_efetiva_kw * horas
        return round(consumo_kwh, 3)

    def __str__(self) -> str:
        status = f"EM OPERACAO ({self.frequencia_hz} Hz)" if self.em_operacao else "DESLIGADO"
        return f"[Motor Linear LIM] Potencia: {self.potencia_nominal_kw} kW | Eficiencia: {self.eficiencia*100:.0f}% | Status: {status}"


# --- Testes ---
if __name__ == "__main__":
    print("=== TESTANDO A CLASSE MOTOR LINEAR ===")
    motor = MotorLinear()
    print(motor)

    consumo = motor.calcular_consumo_kwh(velocidade_kmh=40.0, tempo_segundos=120)
    print(f"[CONSUMO] Consumo em percurso de 120s a 40 km/h: {consumo} kWh")
    print(motor)