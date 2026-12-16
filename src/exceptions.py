from typing import Any, Dict, Optional

class MagLevException(Exception):
    codigo_erro: str = "MAGLEV_ERR"
    severidade: str = "ERRO"

    def __init__(
        self,
        mensagem: str,
        codigo_erro: Optional[str] = None,
        severidade: Optional[str] = None,
        contexto: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(mensagem)
        self.mensagem: str = str(mensagem)
        if codigo_erro:
            self.codigo_erro = codigo_erro
        if severidade:
            self.severidade = severidade
        self.contexto: Dict[str, Any] = contexto or {}

    def para_dict(self) -> Dict[str, Any]:
        return {
            "codigo": self.codigo_erro,
            "tipo": self.__class__.__name__,
            "severidade": self.severidade,
            "mensagem": self.mensagem,
            "contexto": self.contexto,
        }


# Exceções Físicas (Criogenio HTS e Levitação Magnética)


class ErroFisicoMagLevError(MagLevException):

    codigo_erro = "FISICA_ERR"
    severidade = "CRITICO"


class PerdaSupercondutividadeError(ErroFisicoMagLevError):
    codigo_erro = "HTS_PERDA_SUPERCONDUTIVIDADE"
    severidade = "CRITICO"


class CriogeniaLN2InsuficienteError(ErroFisicoMagLevError):
    codigo_erro = "HTS_LN2_CRITICO"
    severidade = "CRITICO"


class LimiteLevitacaoSegurancaError(ErroFisicoMagLevError):
    codigo_erro = "HTS_LIMITE_LEVITACAO"
    severidade = "CRITICO"


# Exceções Operacionais e de Parâmetros


class ErroOperacionalMagLevError(MagLevException):
    codigo_erro = "OPERACIONAL_ERR"
    severidade = "ALERTA"


class SuperlotacaoError(ErroOperacionalMagLevError):
    codigo_erro = "OP_SUPERLOTACAO"
    severidade = "ALERTA"


class EntradaPassageirosInvalidaError(ValueError, ErroOperacionalMagLevError):
    codigo_erro = "OP_ENTRADA_PAX_INVALIDA"
    severidade = "ERRO"


class DesembarqueInvalidoError(ErroOperacionalMagLevError):
    codigo_erro = "OP_DESEMBARQUE_INVALIDO"
    severidade = "ALERTA"


class ParametroOperacionalInvalidoError(ValueError, ErroOperacionalMagLevError):
    codigo_erro = "OP_PARAMETRO_INVALIDO"
    severidade = "ERRO"


# Exceções de Rota e Malha Ferroviária

class ErroRotaMagLevError(MagLevException):
    codigo_erro = "ROTA_ERR"
    severidade = "ERRO"


class SentidoInvalidoError(ErroRotaMagLevError):
    codigo_erro = "ROTA_SENTIDO_INVALIDO"


class EstacaoInexistenteError(ErroRotaMagLevError):
    codigo_erro = "ROTA_ESTACAO_INEXISTENTE"


class TrechoDescontinuoError(ErroRotaMagLevError):
    codigo_erro = "ROTA_TRECHO_DESCONTINUO"


# Exceções de telemetria e camada LLM


class ErroTelemetriaMagLevError(MagLevException):
    codigo_erro = "TELEMETRIA_ERR"
    severidade = "ERRO"


class TelemetriaVaziaError(ErroTelemetriaMagLevError):
    codigo_erro = "TELEMETRIA_VAZIA"


class ExportacaoDadosError(ErroTelemetriaMagLevError):
    codigo_erro = "TELEMETRIA_EXPORT_ERR"


class ErroAssistenteLLMError(MagLevException):
    codigo_erro = "LLM_ERR"
    severidade = "AVISO"


class ChaveAPIAusenteError(ErroAssistenteLLMError):
    codigo_erro = "LLM_API_KEY_AUSENTE"


class FalhaComunicacaoLLMError(ErroAssistenteLLMError):
    codigo_erro = "LLM_COMUNICACAO_ERR"


class RespostaLLMInvalidaError(ErroAssistenteLLMError):
    codigo_erro = "LLM_RESPOSTA_INVALIDA"