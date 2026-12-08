# Sistema de Inteligência Financeira — Monitoramento de Recebíveis

Projeto de análise de dados desenvolvido para monitorar faturamento, recebimentos, inadimplência e glosas, transformando dados financeiros em informações estratégicas para a tomada de decisão.

> **Projeto de portfólio | Dados sintéticos | Período de referência: 2024–2025**

## 1. Objetivo do projeto

Desenvolver um sistema de inteligência financeira capaz de consolidar informações de faturamento, pagamentos e glosas, permitindo identificar atrasos, acompanhar valores em aberto e priorizar ações de cobrança.

## 2. Problema de negócio

A gestão de recebíveis exige acompanhamento constante de indicadores financeiros. Sem uma visão consolidada, torna-se mais difícil:

- Identificar convênios com maior concentração de valores em aberto.
- Monitorar recebíveis vencidos há mais de 90 dias.
- Acompanhar o desempenho dos recebimentos.
- Identificar motivos recorrentes de glosas.
- Priorizar ações de cobrança e recuperação financeira.

## 3. Tecnologias utilizadas

- **Python:** geração, tratamento e validação dos dados.
- **Pandas:** manipulação e análise de dados.
- **Jupyter Notebook:** análise exploratória.
- **Power BI:** construção do dashboard e visualização dos indicadores.
- **Git e GitHub:** versionamento e documentação do projeto.

## 4. Indicadores financeiros

| Indicador | Resultado |
|---|---:|
| Faturamento total | R$ 6.909.037,08 |
| Recebimentos | R$ 4.585.991,79 |
| Saldo em aberto | R$ 2.323.045,29 |
| Saldo acima de 90 dias | R$ 1.648.698,54 |
| Total de glosas | R$ 55.899,46 |
| Glosas mantidas | R$ 13.213,88 |
| Taxa de recebimento | 66,38% |
| Participação acima de 90 dias | 70,97% |
| Taxa de glosas sobre faturamento | 0,81% |

## 5. Estrutura do projeto

```text
sistema-inteligencia-financeira/
│
├── dados/
│   ├── raw/
│   └── processed/
│
├── notebooks/
│   └── 01_analise_exploratoria.ipynb
│
├── powerBi/
│   ──└ dashboard.png.pbix
│     └ dashboard.png.jpg
├── src/
│   ├── gerar_base.py
│   ├── gerar_glosas.py
│   ├── gerar_pagamentos.py
│   └── validar_base.py
│
├── requirements.txt
└── README.md
```

## 6. Análises desenvolvidas
O projeto contempla:

- Evolução mensal do faturamento.
- Recebimentos por período.
- Saldo em aberto por convênio.
- Distribuição do saldo por faixa de atraso (aging).
- Identificação de recebíveis acima de 90 dias.
- Análise de glosas por motivo e convênio.
- Comparação entre saldo em aberto e saldo vencido há mais de 90 dias.
- Faturamento por unidade.
![Dashboard Power BI](powerBi/dashboard.png.jpg)
# 7. Resultados e visão gerencial
Os indicadores permitem identificar a concentração de recebíveis antigos, avaliar a recuperação financeira e priorizar cobranças.

# 8. Observações sobre os dados
Projeto desenvolvido com dados sintéticos para fins educacionais e demonstração de competências técnicas. Os valores não representam uma empresa real.

# 9. Autor
Projeto de portfólio em Estatística, Ciência de Dados e Business Intelligence.
