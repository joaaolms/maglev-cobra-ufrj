"""
Modulo: modulo_maglev.py
Descricao: Modela o veiculo MagLev-Cobra com tratamento avancado de excecoes.
"""

try:
    from src.criostato import CriostatoHTS
    from src.motor import MotorLinear
    from src.exceptions import (
        SuperlotacaoError,
        EntradaPassageirosInvalidaError,
        LimiteLevitacaoSegurancaError,
        PerdaSupercondutividadeError
    )
except ModuleNotFoundError:
    from criostato import CriostatoHTS
    from motor import MotorLinear
    from exceptions import (
        SuperlotacaoError,
        EntradaPassageirosInvalidaError,
        LimiteLevitacaoSegurancaError,
        PerdaSupercondutividadeError
    )


class ModuloMagLev:
    PESO_MEDIO_PASSAGEIRO_KG = 70.0

    def __init__(self, id_modulo: str = "Cobra-01", massa_vazia_kg: float = 1200.0, capacidade_max: int = 30):
        self.id_modulo = id_modulo
        self.massa_vazia_kg = massa_vazia_kg
        self.capacidade_max = capacidade_max
        self.passageiros_atuais = 0
        self.velocidade_kmh = 0.0

        self.criostato = CriostatoHTS()
        self.motor = MotorLinear()

    @property
    def massa_total_kg(self) -> float:
        return self.massa_vazia_kg + (self.passageiros_atuais * self.PESO_MEDIO_PASSAGEIRO_KG)

    def embarcar_passageiros(self, quantidade: int) -> int:
        if not isinstance(quantidade, int) or quantidade <= 0:
            raise EntradaPassageirosInvalidaError(f"Quantidade de embarque invalida: '{quantidade}'. Deve ser um inteiro positivo.")

        novo_total = self.passageiros_atuais + quantidade
        if novo_total > self.capacidade_max:
            excedente = novo_total - self.capacidade_max
            raise SuperlotacaoError(
                f"Capacidade excedida no {self.id_modulo}! Tentativa de embarcar {quantidade} pax. "
                f"Vagas disponiveis: {self.capacidade_max - self.passageiros_atuais}. Excedente: {excedente} pax."
            )

        self.passageiros_atuais += quantidade
        print(f"[EMBARQUE] {quantidade} passageiros embarcaram no {self.id_modulo}. (Total: {self.passageiros_atuais}/{self.capacidade_max})")
        return quantidade

    def desembarcar_passageiros(self, quantidade: int) -> int:
        if not isinstance(quantidade, int) or quantidade < 0:
            raise EntradaPassageirosInvalidaError(f"Quantidade de desembarque invalida: '{quantidade}'.")

        desembarcados = min(quantidade, self.passageiros_atuais)
        self.passageiros_atuais -= desembarcados
        print(f"[DESEMBARQUE] {desembarcados} passageiros desembarcaram do {self.id_modulo}. (Restantes: {self.passageiros_atuais})")
        return desembarcados

    def mover_trecho(self, distancia_m: float, velocidade_alvo_kmh: float) -> dict:
        if distancia_m <= 0 or velocidade_alvo_kmh <= 0:
            raise ValueError("Distancia e velocidade devem ser estritamente positivas.")

        try:
            if not self.criostato.esta_supercondutendo():
                raise PerdaSupercondutividadeError(f"Seguranca acionada: {self.id_modulo} sem levitacao supercondutora!")

            self.velocidade_kmh = velocidade_alvo_kmh
            tempo_segundos = distancia_m / (velocidade_alvo_kmh / 3.6)

            consumo_kwh = self.motor.calcular_consumo_kwh(velocidade_alvo_kmh, tempo_segundos)
            self.criostato.simular_consumo_evaporacao(tempo_segundos)
            altura_levitacao_mm = self.criostato.calcular_altura_levitacao_mm(self.massa_total_kg)

            if altura_levitacao_mm <= 3.0:
                print(f"[AVISO SEGURANCA] Levitacao no limite minimo ({altura_levitacao_mm} mm) devido a carga elevada!")

        except (PerdaSupercondutividadeError, LimiteLevitacaoSegurancaError) as err:
            self.velocidade_kmh = 0.0
            raise err
        else:
            telemetria = {
                "sucesso": True,
                "distancia_m": distancia_m,
                "tempo_s": round(tempo_segundos, 1),
                "velocidade_kmh": velocidade_alvo_kmh,
                "consumo_kwh": consumo_kwh,
                "altura_levitacao_mm": altura_levitacao_mm,
                "nivel_ln2_restante_l": round(self.criostato.nivel_ln2_l, 1),
                "massa_total_kg": self.massa_total_kg
            }
            return telemetria
        finally:
            self.velocidade_kmh = 0.0

    def __str__(self) -> str:
        altura = self.criostato.calcular_altura_levitacao_mm(self.massa_total_kg) if self.criostato.esta_supercondutendo() else 0.0
        return (f"[ModuloMagLev: {self.id_modulo}] Carga: {self.passageiros_atuais}/{self.capacidade_max} pax "
                f"({self.massa_total_kg:.0f} kg) | Altura Levitacao: {altura} mm")