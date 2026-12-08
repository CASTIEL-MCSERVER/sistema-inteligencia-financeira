import pandas as pd
import numpy as np
from pathlib import Path

# Caminho principal do projeto
PASTA_PROJETO = Path(__file__).resolve().parent.parent

# Pasta dos dados originais
PASTA_RAW = PASTA_PROJETO / "dados" / "raw"

# Garantir que a pasta exista
PASTA_RAW.mkdir(parents=True, exist_ok=True)

# Controlar a aleatoriedade
rng = np.random.default_rng(42)

# Cadastro dos convênios
convenios = pd.DataFrame({
    "convenio_id": [
        f"COV{i:03d}" for i in range(1, 13)
    ],

    "nome_convenio": [
        "VidaPlena",
        "SaudeMais",
        "BemEstar",
        "MedPrime",
        "Unisaude",
        "ClinicaTotal",
        "ProtegeSaude",
        "IdealMed",
        "NacionalSaude",
        "PrevMed",
        "MasterVida",
        "IntegralSaude"
    ],

    "prazo_contratual_dias": rng.choice(
        [20, 30, 45, 60],
        size=12
    ),

    "probabilidade_glosa": rng.uniform(
        0.02, 0.12,
        size=12
    ),

    "perfil_pagamento": rng.choice(
        ["Pontual", "Regular", "Atrasado"],
        size=12,
        p=[0.40, 0.40, 0.20]
    )
})

# Salvar o cadastro
convenios.to_csv(
    PASTA_RAW / "convenios.csv",
    index=False,
    encoding="utf-8-sig"
)

print(convenios)

unidades = pd.DataFrame({
    "unidade_id": [
        f"UNI{i:03d}" for i in range(1, 6)
    ],

    "nome_unidade": [
        "Unidade Central",
        "Unidade Norte",
        "Unidade Sul",
        "Unidade Leste",
        "Unidade Oeste"
    ],

    "tipo_unidade": [
        "Hospital",
        "Clinica",
        "Clinica",
        "Centro Diagnostico",
        "Hospital"
    ]
})

unidades.to_csv(
    PASTA_RAW / "unidades.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\nCadastro de unidades:")
print(unidades)


# ==========================================
# ETAPA 2 - GERACAO DAS FATURAS
# ==========================================

# Quantidade de faturas
N_FATURAS = 5000

# Periodo da simulacao
DATA_INICIAL = "2024-01-01"
DATA_FINAL = "2025-12-31"

# Criar intervalo de datas disponiveis
periodo = pd.date_range(
    start=DATA_INICIAL,
    end=DATA_FINAL,
    freq="D"
)

# Selecionar datas aleatorias de emissao
datas_emissao = rng.choice(
    periodo,
    size=N_FATURAS
)

# Criar identificadores unicos
fatura_id = [
    f"FAT{i:05d}" for i in range(1, N_FATURAS + 1)
]

# Selecionar convenios
convenios_selecionados = rng.choice(
    convenios["convenio_id"],
    size=N_FATURAS
)

# Selecionar unidades
unidades_selecionadas = rng.choice(
    unidades["unidade_id"],
    size=N_FATURAS
)

# Tipos de servicos oferecidos
tipos_servico = [
    "Consulta",
    "Exame",
    "Cirurgia",
    "Internacao",
    "Procedimento"
]

# Probabilidade de cada tipo de servico
probabilidades_servico = [
    0.35,
    0.30,
    0.08,
    0.07,
    0.20
]

servicos_selecionados = rng.choice(
    tipos_servico,
    size=N_FATURAS,
    p=probabilidades_servico
)

# Valor de referencia por tipo de servico
valores_referencia = {
    "Consulta": 180,
    "Exame": 350,
    "Cirurgia": 4500,
    "Internacao": 7000,
    "Procedimento": 900
}

# Gerar valores com variacao aleatoria
valores_base = np.array([
    valores_referencia[servico]
    for servico in servicos_selecionados
])

valores_faturados = (
    valores_base *
    rng.lognormal(mean=0, sigma=0.45, size=N_FATURAS)
)

# Limitar valores a uma faixa plausivel para a simulacao
valores_faturados = np.clip(
    valores_faturados,
    80,
    25000
)

# Recuperar o prazo contratual de cada convenio
prazos = (
    convenios
    .set_index("convenio_id")["prazo_contratual_dias"]
)

prazos_faturas = pd.Series(
    convenios_selecionados
).map(prazos).to_numpy()

# Calcular a data de vencimento
datas_vencimento = (
    pd.to_datetime(datas_emissao) +
    pd.to_timedelta(prazos_faturas, unit="D")
)

# Montar a tabela de faturamento
faturamento = pd.DataFrame({
    "fatura_id": fatura_id,
    "convenio_id": convenios_selecionados,
    "unidade_id": unidades_selecionadas,
    "tipo_servico": servicos_selecionados,
    "data_emissao": pd.to_datetime(datas_emissao),
    "data_vencimento": datas_vencimento,
    "valor_faturado": np.round(valores_faturados, 2)
})

# Organizar por data de emissao
faturamento = faturamento.sort_values(
    "data_emissao"
).reset_index(drop=True)

# Salvar arquivo CSV
faturamento.to_csv(
    PASTA_RAW / "faturamento.csv",
    index=False,
    encoding="utf-8-sig"
)

# ==========================================
# VALIDACAO DA TABELA
# ==========================================

print("\n===== FATURAMENTO =====")

print("\nPrimeiras 10 faturas:")
print(faturamento.head(10))

print("\nDimensoes da tabela:")
print(faturamento.shape)

print("\nEstatisticas dos valores:")
print(faturamento["valor_faturado"].describe())

print("\nTotal faturado:")
print(
    faturamento["valor_faturado"].sum()
)

print("\nFaturas duplicadas:")
print(
    faturamento["fatura_id"].duplicated().sum()
)
