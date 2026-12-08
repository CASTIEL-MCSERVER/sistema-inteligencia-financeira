
import pandas as pd
import numpy as np
from pathlib import Path

# ==========================================
# 1. CONFIGURAÇÕES INICIAIS
# ==========================================

rng = np.random.default_rng(42)

PASTA_PROJETO = Path(__file__).resolve().parent.parent
PASTA_RAW = PASTA_PROJETO / "dados" / "raw"

ARQUIVO_FATURAMENTO = PASTA_RAW / "faturamento.csv"
ARQUIVO_CONVENIOS = PASTA_RAW / "convenios.csv"
ARQUIVO_PAGAMENTOS = PASTA_RAW / "pagamentos.csv"


# ==========================================
# 2. CARREGAMENTO DOS DADOS
# ==========================================

faturas = pd.read_csv(
    ARQUIVO_FATURAMENTO,
    parse_dates=["data_emissao", "data_vencimento"]
)

convenios = pd.read_csv(ARQUIVO_CONVENIOS)


# ==========================================
# 3. VERIFICAÇÃO DA ESTRUTURA
# ==========================================

colunas_faturas = [
    "fatura_id",
    "convenio_id",
    "data_emissao",
    "data_vencimento",
    "valor_faturado"
]

colunas_convenios = [
    "convenio_id",
    "perfil_pagamento"
]

if not all(col in faturas.columns for col in colunas_faturas):
    raise ValueError("Existem colunas ausentes no faturamento.")

if not all(col in convenios.columns for col in colunas_convenios):
    raise ValueError("Existem colunas ausentes nos convênios.")

if faturas["fatura_id"].duplicated().any():
    raise ValueError("Existem identificadores de fatura duplicados.")

if not faturas["convenio_id"].isin(convenios["convenio_id"]).all():
    raise ValueError("Existem faturas com convênios não cadastrados.")

if (faturas["valor_faturado"] <= 0).any():
    raise ValueError("Existem faturas com valores inválidos.")


# ==========================================
# 4. RELACIONAR FATURAS E CONVÊNIOS
# ==========================================

base = faturas.merge(
    convenios[colunas_convenios],
    on="convenio_id",
    how="left",
    validate="many_to_one"
)


# ==========================================
# 5. DEFINIR AS PROBABILIDADES DE PAGAMENTO
# ==========================================

probabilidades = {
    "Pontual": 0.94,
    "Regular": 0.82,
    "Atrasado": 0.68
}

base["probabilidade_pagamento"] = (
    base["perfil_pagamento"].map(probabilidades)
)

if base["probabilidade_pagamento"].isna().any():
    raise ValueError("Existe perfil de pagamento desconhecido.")

base["recebeu_pagamento"] = (
    rng.random(len(base))
    < base["probabilidade_pagamento"]
)


# ==========================================
# 6. DEFINIR O COMPORTAMENTO DOS PAGAMENTOS
# ==========================================

registros_pagamentos = []

for _, fatura in base.iterrows():

    # Faturas sem recebimento não geram movimentações
    if not fatura["recebeu_pagamento"]:
        continue

    valor_faturado = round(
        float(fatura["valor_faturado"]), 2
    )

    # 65% de chance de pagamento integral
    pagamento_integral = rng.random() < 0.65

    if pagamento_integral:
        valor_total_pago = valor_faturado
    else:
        # Pagamento parcial entre 30% e 85%
        percentual_pago = rng.uniform(0.30, 0.85)

        valor_total_pago = round(
            valor_faturado * percentual_pago, 2
        )

    # Quantidade de parcelas
    if pagamento_integral:
        numero_parcelas = int(
            rng.choice([1, 2], p=[0.80, 0.20])
        )
    else:
        numero_parcelas = int(
            rng.choice([1, 2, 3], p=[0.35, 0.45, 0.20])
        )

    # Definir atraso conforme o perfil do convênio
    perfil = fatura["perfil_pagamento"]

    if perfil == "Pontual":
        atraso_dias = int(rng.integers(-5, 6))

    elif perfil == "Regular":
        atraso_dias = int(rng.integers(0, 21))

    else:
        atraso_dias = int(rng.integers(10, 61))

    primeira_data = (
        fatura["data_vencimento"]
        + pd.Timedelta(days=atraso_dias)
    )

    # Garantir que o pagamento não aconteça antes da emissão
    primeira_data = max(
        primeira_data,
        fatura["data_emissao"]
    )

    # Dividir os valores entre as parcelas
    if numero_parcelas == 1:
        valores_parcelas = [valor_total_pago]

    else:
        proporcoes = rng.dirichlet(
            np.ones(numero_parcelas)
        )

        valores_parcelas = [
            round(valor_total_pago * proporcao, 2)
            for proporcao in proporcoes[:-1]
        ]

        # Ajustar a última parcela para fechar os centavos
        ultimo_valor = round(
            valor_total_pago - sum(valores_parcelas), 2
        )

        valores_parcelas.append(ultimo_valor)

    # Registrar cada pagamento
    for parcela, valor in enumerate(valores_parcelas, start=1):

        data_pagamento = (
            primeira_data
            + pd.Timedelta(days=30 * (parcela - 1))
        )

        registros_pagamentos.append({
            "fatura_id": fatura["fatura_id"],
            "convenio_id": fatura["convenio_id"],
            "data_pagamento": data_pagamento,
            "numero_parcela": parcela,
            "valor_pago": valor
        })


# ==========================================
# 7. CRIAR A TABELA DE PAGAMENTOS
# ==========================================

pagamentos = pd.DataFrame(registros_pagamentos)

if pagamentos.empty:
    raise ValueError("Nenhum pagamento foi gerado.")

pagamentos.insert(
    0,
    "pagamento_id",
    [f"PAG{i:06d}" for i in range(1, len(pagamentos) + 1)]
)

pagamentos["valor_pago"] = pagamentos["valor_pago"].round(2)


# ==========================================
# 8. VALIDAR OS PAGAMENTOS
# ==========================================

total_por_fatura = pagamentos.groupby(
    "fatura_id"
)["valor_pago"].sum()

valores_faturados = faturas.set_index(
    "fatura_id"
)["valor_faturado"]

if (total_por_fatura > valores_faturados.loc[total_por_fatura.index] + 0.001).any():
    raise ValueError("Existem pagamentos superiores ao valor faturado.")

if (pagamentos["valor_pago"] <= 0).any():
    raise ValueError("Existem pagamentos com valores inválidos.")

if pagamentos["fatura_id"].isna().any():
    raise ValueError("Existem pagamentos sem fatura associada.")


# ==========================================
# 9. SALVAR O ARQUIVO
# ==========================================

pagamentos.to_csv(
    ARQUIVO_PAGAMENTOS,
    index=False,
    encoding="utf-8-sig",
    date_format="%Y-%m-%d"
)


# ==========================================
# 10. RESUMO DA SIMULAÇÃO
# ==========================================

print("\n===== RESULTADO DA SIMULAÇÃO =====")

print(f"Total de faturas: {len(faturas)}")

print(
    f"Faturas com pagamento: "
    f"{pagamentos['fatura_id'].nunique()}"
)

print(
    f"Faturas sem pagamento: "
    f"{len(faturas) - pagamentos['fatura_id'].nunique()}"
)

print(f"Total de movimentações: {len(pagamentos)}")

print(
    f"Valor total recebido: "
    f"R$ {pagamentos['valor_pago'].sum():,.2f}"
)

print("\nPrimeiros pagamentos:")
print(pagamentos.head())

print("\nArquivo salvo em:")
print(ARQUIVO_PAGAMENTOS)
