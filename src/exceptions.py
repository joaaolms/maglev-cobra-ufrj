class MagLevException(Exception):
    '''Classe base para todas as exceções do simulador MagLev''' 
    pass 

class PerdaSupercondutividadeError(MagLevException): 
    '''Disparada quando o LN2 zera ou a temperatura excede a Temp. Crítica (92K)''' 
    pass 

class SuperlotacaoError(MagLevException): 
    '''Disparada quando o número de passageiros excede a capacidade máxima''' 
    pass 

class LimiteLevitacaoSegurancaError(MagLevException): 
    '''Disparada quando a massa sobrecarrega o veículo e a levitação atinge o limite crítico (<= 3.0 mm)''' 
    pass 

class EntradaPassageirosInvalidaError(ValueError, MagLevException): 
    '''Disparada quando o usuário digita um valor negativo ou não numérico''' 
    pass 