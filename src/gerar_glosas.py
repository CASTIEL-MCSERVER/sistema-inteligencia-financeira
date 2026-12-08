
import pandas as pd
import numpy as np
from pathlib import Path

# ==========================================
# 1. CONFIGURAÇÕES
# ==========================================

rng = np.random.default_rng(123)

PASTA_PROJETO = Path(__file__).resolve().parent.parent
PASTA_RAW = PASTA_PROJETO / "dados" / "raw"

ARQUIVO_FATURAMENTO = PASTA_RAW / "faturamento.csv"
ARQUIVO_PAGAMENTOS = PASTA_RAW / "pagamentos.csv"
ARQUIVO_CONVENIOS = PASTA_RAW / "convenios.csv"
ARQUIVO_GLOSAS = PASTA_RAW / "glosas.csv"


# ==========================================
# 2. CARREGAR OS DADOS
# ==========================================

faturas = pd.read_csv(
    ARQUIVO_FATURAMENTO,
    parse_dates=["data_emissao", "data_vencimento"]
)

pagamentos = pd.read_csv(
    ARQUIVO_PAGAMENTOS,
    parse_dates=["data_pagamento"]
)

convenios = pd.read_csv(ARQUIVO_CONVENIOS)


# ==========================================
# 3. VALIDAR A ESTRUTURA
# ==========================================

if faturas["fatura_id"].duplicated().any():
    raise ValueError("Existem faturas duplicadas.")

if not pagamentos["fatura_id"].isin(faturas["fatura_id"]).all():
    raise ValueError("Existem pagamentos sem fatura correspondente.")

if not faturas["convenio_id"].isin(convenios["convenio_id"]).all():
    raise ValueError("Existem convênios não cadastrados.")

if not {"probabilidade_glosa", "convenio_id"}.issubset(
    convenios.columns
):
    raise ValueError("Colunas necessárias não encontradas nos convênios.")


# ==========================================
# 4. CALCULAR O SALDO DAS FATURAS
# ==========================================

total_pago = pagamentos.groupby(
    "fatura_id"
)["valor_pago"].sum()

faturas["total_pago"] = (
    faturas["fatura_id"]
    .map(total_pago)
    .fillna(0)
)

faturas["saldo_disponivel"] = (
    faturas["valor_faturado"] - faturas["total_pago"]
).round(2)

if (faturas["saldo_disponivel"] < -0.01).any():
    raise ValueError("Existem faturas com pagamentos superiores ao faturamento.")

faturas["saldo_disponivel"] = (
    faturas["saldo_disponivel"].clip(lower=0).round(2)
)


# ==========================================
# 5. RELACIONAR COM A PROBABILIDADE DE GLOSA
# ==========================================

base = faturas.merge(
    convenios[["convenio_id", "probabilidade_glosa"]],
    on="convenio_id",
    how="left",
    validate="many_to_one"
)

if base["probabilidade_glosa"].isna().any():
    raise ValueError("Existem probabilidades de glosa ausentes.")


# ==========================================
# 6. SIMULAR AS GLOSAS
# ==========================================

motivos = [
    "Erro de codificacao",
    "Documentacao incompleta",
    "Divergencia contratual",
    "Procedimento nao autorizado",
    "Dados cadastrais incorretos",
    "Duplicidade de cobranca"
]

registros_glosas = []

for _, fatura in base.iterrows():

    saldo = fatura["saldo_disponivel"]

    # Não gerar glosa quando não existe saldo disponível
    if saldo <= 0:
        continue

    probabilidade = fatura["probabilidade_glosa"]

    # Determinar se haverá glosa
    possui_glosa = rng.random() < probabilidade

    if not possui_glosa:
        continue

    # Definir valor da glosa entre 10% e 80% do saldo
    percentual_glosado = rng.uniform(0.10, 0.80)

    valor_glosado = round(
        saldo * percentual_glosado, 2
    )

    # Data da glosa entre 1 e 30 dias após o vencimento
    dias_apos_vencimento = int(rng.integers(1, 31))

    data_glosa = (
        fatura["data_vencimento"]
        + pd.Timedelta(days=dias_apos_vencimento)
    )

    motivo = rng.choice(motivos)

    status = rng.choice(
        ["Em analise", "Mantida"],
        p=[0.65, 0.35]
    )

    registros_glosas.append({
        "fatura_id": fatura["fatura_id"],
        "convenio_id": fatura["convenio_id"],
        "data_glosa": data_glosa,
        "motivo_glosa": motivo,
        "valor_glosado": valor_glosado,
        "status_glosa": status
    })


# ==========================================
# 7. CRIAR A TABELA DE GLOSAS
# ==========================================

glosas = pd.DataFrame(registros_glosas)

if glosas.empty:
    raise ValueError("Nenhuma glosa foi gerada.")

glosas.insert(
    0,
    "glosa_id",
    [f"GLO{i:06d}" for i in range(1, len(glosas) + 1)]
)


# ==========================================
# 8. VALIDAR OS RESULTADOS
# ==========================================

total_glosado = glosas.groupby(
    "fatura_id"
)["valor_glosado"].sum()

saldo_por_fatura = faturas.set_index(
    "fatura_id"
)["saldo_disponivel"]

if (
    total_glosado >
    saldo_por_fatura.loc[total_glosado.index] + 0.001
).any():
    raise ValueError("Existem glosas superiores ao saldo disponível.")

if (glosas["valor_glosado"] <= 0).any():
    raise ValueError("Existem valores de glosa inválidos.")


# ==========================================
# 9. SALVAR O ARQUIVO
# ==========================================

glosas.to_csv(
    ARQUIVO_GLOSAS,
    index=False,
    encoding="utf-8-sig",
    date_format="%Y-%m-%d"
)


# ==========================================
# 10. RESUMO DA SIMULAÇÃO
# ==========================================

print("\n===== RESULTADO DA SIMULAÇÃO DE GLOSAS =====")

print(f"Total de faturas: {len(faturas)}")

print(f"Faturas com glosas: {glosas['fatura_id'].nunique()}")

print(f"Total de registros de glosas: {len(glosas)}")

print(
    f"Valor total glosado: "
    f"R$ {glosas['valor_glosado'].sum():,.2f}"
)

print("\nGlosas por motivo:")
print(glosas["motivo_glosa"].value_counts())

print("\nPrimeiras glosas:")
print(glosas.head())

print("\nArquivo salvo em:")
print(ARQUIVO_GLOSAS)
