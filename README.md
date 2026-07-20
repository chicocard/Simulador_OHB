# Simulador OHB

Simulador financeiro para servicos de **Oxigenoterapia Hiperbarica (OHB)**, construido com [Streamlit](https://streamlit.io). Permite avaliar a viabilidade economica de uma unidade de OHB por meio de projecoes deterministicas, analise de sensibilidade e cenarios de retorno sobre o investimento.

## Modulos

| Modulo | Descricao |
|---|---|
| Dashboard Analitico | KPIs mensais (receita, resultado, break-even, payback, ROI), waterfall do resultado e composicao detalhada de custos |
| Simulador Financeiro | Projecao de 12 meses com ramp-up automatico, EBITDA, caixa acumulado e exportacao para Excel |
| Analise de Sensibilidade | Tornado chart, spider chart, mapas de calor e sensibilidade ao crescimento da ocupacao |
| ROI & Projecao 5 Anos | Tres cenarios (conservador, moderado, agressivo) com fluxo de caixa de 60 meses |
| Parametros da Literatura | Valores de referencia com fontes (CBHPM, HOTFIG, SBMH, ABNT, White Martins) |
| Glossario de Termos | Definicoes e formulas de todos os termos financeiros e clinicos utilizados |

## Custo operacional detalhado

O custo fixo mensal e informado por componente, na barra lateral:

- **Equipe de operacao** — folha e encargos (medico hiperbarista, enfermagem, tecnicos)
- **Energia eletrica** — compressores, climatizacao e instalacoes
- **Manutencao de equipamentos** — camara, compressores e sistemas de gases
- **Manutencao de instalacoes** — conservacao predial e adequacoes sanitarias
- **Arrendamento de equipamentos** — leasing da camara (alternativa ao CAPEX)
- **Seguros** e **outros custos fixos**
- **Custo de oxigenio por sessao** (variavel)

## Como executar

```bash
pip install -r requirements.txt
streamlit run app.py
```

O aplicativo abre em `http://localhost:8501`.

### Windows (script pronto)

Renomeie `Iniciar.bat.TXT` para `Iniciar.bat` e execute com um duplo clique (requer Python instalado e no PATH).

### Docker

```bash
docker compose up --build
```

## Estrutura

```
app.py            # aplicativo Streamlit completo (pagina unica de codigo)
requirements.txt  # dependencias Python
Dockerfile        # imagem para execucao em container
docker-compose.yml
Iniciar.bat.TXT   # atalho de execucao para Windows
```

## Fontes dos parametros padrao

Os valores pre-carregados baseiam-se em: **CBHPM 2024** (R$ 1.515,43/sessao, codigo 2.01.04.32-5), **HOTFIG 2023** (capacidade e equipe minima), **SBMH** (protocolos clinicos), **Senior Consultoria** (CAPEX e ocupacao), **White Martins** (custo de O2), **ABNT NBR 15943** (vida util) e **CFC** (deducoes fiscais). Ajuste todos os parametros na barra lateral conforme o seu cenario.

> **Aviso:** este simulador e uma ferramenta de apoio a analise e nao substitui avaliacao profissional de viabilidade economico-financeira.
