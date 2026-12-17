# **Simulador Operacional MagLev-Cobra (UFRJ)**

Simulador operacional do veículo de levitação supercondutora **MagLev-Cobra (Poli / COPPE / UFRJ)**, modelando o circuito de via única do **Campus Ilha do Fundão** entre as estações Reitoria, Centro de Tecnologia (CT), EEFD / Educação Física e Hospital Universitário (HU).

O projeto foi desenvolvido com foco em **Programação Orientada a Objetos**, tratamento de **exceções customizadas**, análise de telemetria em interface interativa (**Streamlit**) e integração com **LLM via OpenRouter** com fallback determinístico local.

## **Objetivo do Projeto**

O simulador permite avaliar o comportamento físico e operacional do módulo MagLev-Cobra sob diferentes velocidades constantes, massas e fluxos de embarque e desembarque de passageiros. Em cada trecho percorrido, o sistema calcula:

- **Altura de levitação supercondutora HTS (mm)**, com limite mínimo mecânico de segurança em **3,0 mm**.
- **Consumo e evaporação de nitrogênio líquido (LN2)** nos criostatos.
- **Consumo energético do motor linear de indução (LIM)** em kWh e tempo de deslocamento.
- **Alertas de segurança** e registro auditável de exceções operacionais e físicas.

## **Estrutura do Projeto**

```text
maglev-cobra-ufrj/
├── data/
│   └── telemetria_viagem.csv
├── src/
│   ├── criostato.py        # Modelo térmico/criogênico HTS (LN2 e altura de levitação)
│   ├── exceptions.py       # Hierarquia de exceções customizadas (MagLevException)
│   ├── linha_maglev.py     # Topologia da linha, execução de trechos e exportação CSV
│   ├── llm_assistant.py    # Copiloto de diagnóstico via OpenRouter com fallback local
│   ├── modulo_maglev.py    # Modelo do veículo (embarque, desembarque e deslocamento)
│   └── motor.py            # Modelo do motor linear de indução (frequência e consumo)
├── app.py                  # Interface interativa em Streamlit
├── main.py                 # Execução via terminal e bateria de testes de exceções
└── requirements.txt
```

## **Como Executar**

### **1. Instalar as dependências**

No terminal, dentro da pasta raiz do projeto (de preferência com o ambiente virtual ativado), execute: `pip install -r requirements.txt`. Caso `requests` ou `python-dotenv` não estejam instalados no ambiente, instale-os também para o uso da API do OpenRouter.

### **2. Executar a simulação via terminal (CLI)**

Execute `python main.py`. O script executa um ciclo completo de ida e volta no circuito do Fundão, exibe o resumo da telemetria, salva os dados em `data/telemetria_viagem.csv` e roda a bateria de testes das exceções customizadas.

### **3. Executar o Streamlit**

Execute `streamlit run app.py`. A interface disponibiliza dois modos de operação:

- **Análise Completa:** permite montar uma escala dinâmica de idas e voltas (com alternância estrita IDA/VOLTA), simular todos os trechos e inspecionar gráficos, tabela de telemetria e parecer operacional.
- **Modo Tempo Real:** executa a operação trecho a trecho, perguntando embarque e desembarque em cada estação e atualizando os gráficos e indicadores a cada partida.

## **Configuração do Copiloto de IA (Opcional)**

O simulador funciona normalmente sem chave de API, utilizando o **modo determinístico local** para emitir alertas de risco, diagnósticos e pareceres técnicos.

Para habilitar respostas generativas via **OpenRouter**, crie uma chave de API em openrouter.ai e informe-a diretamente no campo **Chave API OpenRouter** na barra lateral da interface Streamlit, ou configure a variável `OPENROUTER_API_KEY` em um arquivo `.env` na raiz do projeto (ou em `.streamlit/secrets.toml`).