from typing import Any, Dict, Optional

try:
    from src.criostato import CriostatoHTS
    from src.motor import MotorLinear
    from src.exceptions import (
        CriogeniaLN2InsuficienteError,
        DesembarqueInvalidoError,
        EntradaPassageirosInvalidaError,
        LimiteLevitacaoSegurancaError,
        ParametroOperacionalInvalidoError,
        PerdaSupercondutividadeError,
        SuperlotacaoError,
    )
except ModuleNotFoundError:
    from criostato import CriostatoHTS
    from motor import MotorLinear
    from exceptions import (
        CriogeniaLN2InsuficienteError,
        DesembarqueInvalidoError,
        EntradaPassageirosInvalidaError,
        LimiteLevitacaoSegurancaError,
        ParametroOperacionalInvalidoError,
        PerdaSupercondutividadeError,
        SuperlotacaoError,
    )


class ModuloMagLev:
    PESO_MEDIO_PASSAGEIRO_KG: float = 70.0

    def __init__(
        self,
        id_modulo: str = "Cobra-01",
        massa_vazia_kg: float = 8400.0,
        capacidade_max: int = 20,
        modo_estrito: bool = False,
    ) -> None:
        if not id_modulo or not str(id_modulo).strip():
            raise ParametroOperacionalInvalidoError("O identificador do módulo não pode ser vazio.")
        if massa_vazia_kg <= 0:
            raise ParametroOperacionalInvalidoError("A massa vazia do módulo deve ser maior que 0 kg.")
        if not isinstance(capacidade_max, int) or capacidade_max < 1 or capacidade_max > 100:
            raise ParametroOperacionalInvalidoError(
                "A capacidade máxima deve ser um inteiro entre 1 e 100 passageiros."
            )

        self.id_modulo: str = str(id_modulo).strip()
        self.massa_vazia_kg: float = float(massa_vazia_kg)
        self.capacidade_max: int = int(capacidade_max)
        self.modo_estrito: bool = bool(modo_estrito)

        self.passageiros_atuais: int = 0
        self.velocidade_kmh: float = 0.0
        self.energia_acumulada_kwh: float = 0.0
        self.distancia_acumulada_m: float = 0.0

        self.criostato: CriostatoHTS = CriostatoHTS()
        self.motor: MotorLinear = MotorLinear()

    @property
    def massa_passageiros_kg(self) -> float:
        """Retorna a massa total dos passageiros embarcadados em kg"""
        return self.passageiros_atuais * self.PESO_MEDIO_PASSAGEIRO_KG

    @property
    def massa_total_kg(self) -> float:
        """Retorna a massa total dinâmica do veículo"""
        return self.massa_vazia_kg + self.massa_passageiros_kg

    def embarcar_passageiros(self, quantidade: int, silencioso: bool = False) -> int:
        """
        Processa o embarque de passageiros na estação.

        Se ultrapassar a capacidade nominal, registra a lotação e lança SuperlotacaoError
        para auditoria operacional (ou bloqueio em modo estrito)
        """
        if isinstance(quantidade, bool) or not isinstance(quantidade, int) or quantidade <= 0:
            raise EntradaPassageirosInvalidaError(
                f"Quantidade de embarque inválida: '{quantidade}'. Deve ser um inteiro positivo."
            )

        novo_total = self.passageiros_atuais + quantidade
        if self.modo_estrito and novo_total > self.capacidade_max:
            excedente = novo_total - self.capacidade_max
            raise SuperlotacaoError(
                f"[MODO ESTRITO] Embarque bloqueado no {self.id_modulo}: {novo_total} pax excedem "
                f"a capacidade máxima de {self.capacidade_max} pax (excedente: {excedente} pax).",
                contexto={"lotacao_pretendida": novo_total, "capacidade_max": self.capacidade_max},
            )

        self.passageiros_atuais = novo_total

        if novo_total > self.capacidade_max:
            excedente = novo_total - self.capacidade_max
            raise SuperlotacaoError(
                f"Capacidade nominal excedida no {self.id_modulo}! Trem operando em superlotação com {novo_total} pax "
                f"(Capacidade: {self.capacidade_max} pax | Excedente: {excedente} pax).",
                contexto={"passageiros_atuais": novo_total, "capacidade_max": self.capacidade_max},
            )

        if not silencioso:
            print(
                f"[EMBARQUE] {quantidade} passageiros embarcaram no {self.id_modulo}. "
                f"(Total: {self.passageiros_atuais}/{self.capacidade_max})"
            )
        return quantidade

    def desembarcar_passageiros(self, quantidade: int, silencioso: bool = False) -> int:
        if isinstance(quantidade, bool) or not isinstance(quantidade, int) or quantidade < 0:
            raise EntradaPassageirosInvalidaError(
                f"Quantidade de desembarque inválida: '{quantidade}'. Deve ser um inteiro não negativo."
            )

        if quantidade > self.passageiros_atuais:
            if self.modo_estrito:
                raise DesembarqueInvalidoError(
                    f"[MODO ESTRITO] Tentativa de desembarcar {quantidade} pax com apenas "
                    f"{self.passageiros_atuais} pax a bordo no {self.id_modulo}.",
                    contexto={
                        "solicitado": quantidade,
                        "a_bordo": self.passageiros_atuais,
                    },
                )
            desembarcados = self.passageiros_atuais
        else:
            desembarcados = quantidade

        self.passageiros_atuais -= desembarcados
        if not silencioso:
            print(
                f"[DESEMBARQUE] {desembarcados} passageiros desembarcaram do {self.id_modulo}. "
                f"(Restantes: {self.passageiros_atuais})"
            )
        return desembarcados

    def mover_trecho(
        self,
        distancia_m: float,
        velocidade_alvo_kmh: float,
        silencioso: bool = False,
    ) -> Dict[str, Any]:
        if distancia_m <= 0 or velocidade_alvo_kmh <= 0:
            raise ParametroOperacionalInvalidoError(
                "Distância e velocidade devem ser estritamente positivas."
            )

        try:
            if not self.criostato.esta_supercondutendo():
                raise PerdaSupercondutividadeError(
                    f"Segurança acionada: {self.id_modulo} sem levitação supercondutora!"
                )

            self.velocidade_kmh = float(velocidade_alvo_kmh)
            tempo_segundos = distancia_m / (velocidade_alvo_kmh / 3.6)

            consumo_kwh = self.motor.calcular_consumo_kwh(
                velocidade_alvo_kmh, tempo_segundos, massa_total_kg=self.massa_total_kg
            )
            self.criostato.simular_consumo_evaporacao(
                tempo_segundos, estrito=self.modo_estrito
            )
            altura_levitacao_mm = self.criostato.calcular_altura_levitacao_mm(
                self.massa_passageiros_kg, estrito=self.modo_estrito
            )

            if altura_levitacao_mm <= self.criostato.LIMITE_MINIMO_SEGURANCA_MM and not silencioso:
                print(
                    f"[AVISO SEGURANÇA] Levitação no limite mínimo ({altura_levitacao_mm} mm) "
                    f"devido à carga elevada!"
                )

        except (
            PerdaSupercondutividadeError,
            CriogeniaLN2InsuficienteError,
            LimiteLevitacaoSegurancaError,
        ) as err:
            self.velocidade_kmh = 0.0
            raise err
        else:
            self.energia_acumulada_kwh += consumo_kwh
            self.distancia_acumulada_m += distancia_m
            telemetria: Dict[str, Any] = {
                "sucesso": True,
                "distancia_m": int(distancia_m),
                "tempo_s": round(tempo_segundos, 1),
                "velocidade_kmh": float(velocidade_alvo_kmh),
                "consumo_kwh": consumo_kwh,
                "altura_levitacao_mm": altura_levitacao_mm,
                "nivel_ln2_restante_l": round(self.criostato.nivel_ln2_l, 2),
                "massa_total_kg": int(self.massa_total_kg),
                "passageiros_a_bordo": int(self.passageiros_atuais),
            }
            return telemetria
        finally:
            self.velocidade_kmh = 0.0
            self.motor.desligar()

    def reabastecer_criostato(self, litros: Optional[float] = None) -> float:
        return self.criostato.reabastecer_ln2(litros)

    def resetar_estado(self) -> None:
        self.passageiros_atuais = 0
        self.velocidade_kmh = 0.0
        self.energia_acumulada_kwh = 0.0
        self.distancia_acumulada_m = 0.0
        self.criostato.resetar()
        self.motor.desligar()

    def __str__(self) -> str:
        altura = (
            self.criostato.calcular_altura_levitacao_mm(self.massa_passageiros_kg)
            if self.criostato.esta_supercondutendo()
            else 0.0
        )
        return (
            f"[ModuloMagLev: {self.id_modulo}] Carga: {self.passageiros_atuais}/{self.capacidade_max} pax "
            f"({self.massa_total_kg:.0f} kg) | Altura Levitação: {altura} mm | "
            f"LN2: {self.criostato.nivel_ln2_l:.1f} L"
        )