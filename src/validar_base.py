
from pathlib import Path
import pandas as pd

# ============================================================
# 1. CONFIGURAÇÃO DOS CAMINHOS
# ============================================================

# Identifica automaticamente a pasta principal do projeto
PASTA_PROJETO = Path(__file__).resolve().parent.parent
PASTA_DADOS = PASTA_PROJETO / "dados" / "raw"

# Arquivos que serão analisados
ARQUIVO_FATURAMENTO = PASTA_DADOS / "faturamento.csv"
ARQUIVO_PAGAMENTOS = PASTA_DADOS / "pagamentos.csv"
ARQUIVO_GLOSAS = PASTA_DADOS / "glosas.csv"
ARQUIVO_CONVENIOS = PASTA_DADOS / "convenios.csv"
ARQUIVO_UNIDADES = PASTA_DADOS / "unidades.csv"

convenios = pd.read_csv(ARQUIVO_CONVENIOS)
unidades = pd.read_csv(ARQUIVO_UNIDADES)


# ============================================================
# 2. CARREGAMENTO DOS DADOS
# ============================================================

print("\n" + "=" * 60)
print("AUDITORIA DA BASE DE DADOS")
print("=" * 60)

faturamento = pd.read_csv(
    ARQUIVO_FATURAMENTO,
    parse_dates=["data_emissao", "data_vencimento"]
)

pagamentos = pd.read_csv(
    ARQUIVO_PAGAMENTOS,
    parse_dates=["data_pagamento"]
)

glosas = pd.read_csv(
    ARQUIVO_GLOSAS,
    parse_dates=["data_glosa"]
)

print("\nArquivos carregados com sucesso!")


# ============================================================
# 3. ESTRUTURA ESPERADA DAS TABELAS
# ============================================================

colunas_esperadas = {
    "faturamento": [
        "fatura_id",
        "convenio_id",
        "unidade_id",
        "tipo_servico",
        "data_emissao",
        "data_vencimento",
        "valor_faturado"
    ],

    "pagamentos": [
        "pagamento_id",
        "fatura_id",
        "convenio_id",
        "data_pagamento",
        "numero_parcela",
        "valor_pago"
    ],

    "glosas": [
        "glosa_id",
        "fatura_id",
        "convenio_id",
        "data_glosa",
        "motivo_glosa",
        "valor_glosado",
        "status_glosa"
    ]
}

tabelas = {
    "faturamento": faturamento,
    "pagamentos": pagamentos,
    "glosas": glosas
}

erros = 0
avisos = 0


def registrar(resultado, mensagem, nivel="ERRO"):
    global erros, avisos

    if resultado:
        print(f"[OK] {mensagem}")

    else:
        print(f"[{nivel}] {mensagem}")

        if nivel == "ERRO":
            erros += 1
        elif nivel == "AVISO":
            avisos += 1


# ============================================================
# 4. VERIFICAÇÃO DA ESTRUTURA E QUANTIDADE
# ============================================================

print("\n--- 4. ESTRUTURA DAS TABELAS ---")

for nome, tabela in tabelas.items():

    faltantes = set(colunas_esperadas[nome]) - set(tabela.columns)

    registrar(
        len(faltantes) == 0,
        f"{nome}: colunas obrigatórias presentes"
    )

    print(f"Quantidade de registros em {nome}: {len(tabela)}")

registrar(
    len(faturamento) == 5000,
    "Faturamento possui exatamente 5.000 faturas"
)


# ============================================================
# 5. VERIFICAÇÃO DE IDENTIFICADORES
# ============================================================

print("\n--- 5. IDENTIFICADORES ---")

ids = {
    "faturamento": ("fatura_id", faturamento),
    "pagamentos": ("pagamento_id", pagamentos),
    "glosas": ("glosa_id", glosas)
}

for nome, (coluna, tabela) in ids.items():

    if coluna not in tabela.columns:
        continue

    registrar(
        tabela[coluna].notna().all(),
        f"{nome}: identificadores sem valores nulos"
    )

    registrar(
        not tabela[coluna].duplicated().any(),
        f"{nome}: identificadores únicos"
    )


# ============================================================
# 6. VERIFICAÇÃO DE VALORES
# ============================================================

print("\n--- 6. VALORES FINANCEIROS ---")

valores = {
    "faturamento": ("valor_faturado", faturamento),
    "pagamentos": ("valor_pago", pagamentos),
    "glosas": ("valor_glosado", glosas)
}

for nome, (coluna, tabela) in valores.items():

    if coluna not in tabela.columns:
        continue

    serie = pd.to_numeric(tabela[coluna], errors="coerce")

    registrar(
        serie.notna().all(),
        f"{nome}: valores financeiros numéricos e não nulos"
    )

    registrar(
        (serie > 0).all(),
        f"{nome}: valores financeiros positivos"
    )


# ============================================================
# 7. VERIFICAÇÃO DOS RELACIONAMENTOS
# ============================================================

print("\n--- 7. RELACIONAMENTOS ENTRE TABELAS ---")

# Identificadores válidos de faturas
faturas_validas = set(faturamento["fatura_id"])

# Pagamentos e glosas precisam pertencer a faturas existentes
pagamentos_validos = pagamentos["fatura_id"].isin(faturas_validas)

glosas_validas = glosas["fatura_id"].isin(faturas_validas)

registrar(
    pagamentos_validos.all(),
    "Todos os pagamentos pertencem a faturas existentes"
)

registrar(
    glosas_validas.all(),
    "Todas as glosas pertencem a faturas existentes"
)

# Verifica se o convênio informado corresponde ao convênio da fatura
convenios_faturas = faturamento.set_index("fatura_id")["convenio_id"]

pagamentos_convenio = pagamentos["fatura_id"].map(convenios_faturas)
glosas_convenio = glosas["fatura_id"].map(convenios_faturas)

registrar(
    pagamentos_convenio.equals(pagamentos["convenio_id"]),
    "Convênios dos pagamentos correspondem às faturas"
)

registrar(
    glosas_convenio.equals(glosas["convenio_id"]),
    "Convênios das glosas correspondem às faturas"
)


# ============================================================
# 8. INTEGRIDADE FINANCEIRA
# ============================================================

print("\n--- 8. INTEGRIDADE FINANCEIRA ---")

# Soma dos pagamentos por fatura
total_pago = (
    pagamentos.groupby("fatura_id")["valor_pago"]
    .sum()
)

# Soma das glosas por fatura
total_glosado = (
    glosas.groupby("fatura_id")["valor_glosado"]
    .sum()
)

# Monta uma tabela consolidada por fatura
resumo = faturamento[
    ["fatura_id", "valor_faturado"]
].copy()

resumo["total_pago"] = (
    resumo["fatura_id"].map(total_pago).fillna(0)
)

resumo["total_glosado"] = (
    resumo["fatura_id"].map(total_glosado).fillna(0)
)

resumo["total_comprometido"] = (
    resumo["total_pago"] + resumo["total_glosado"]
)

resumo["saldo_restante"] = (
    resumo["valor_faturado"] - resumo["total_comprometido"]
)

# Verifica se pagamentos não ultrapassam o faturamento
pagamento_excedente = (
    resumo["total_pago"] > resumo["valor_faturado"] + 0.01
)

registrar(
    not pagamento_excedente.any(),
    "Pagamentos não ultrapassam o valor faturado"
)

# Verifica se glosas não ultrapassam o saldo após pagamentos
glosa_excedente = (
    resumo["total_comprometido"] > resumo["valor_faturado"] + 0.01
)

registrar(
    not glosa_excedente.any(),
    "Pagamentos + glosas não ultrapassam o faturamento"
)

print(
    f"Valor total faturado: R$ "
    f"{resumo['valor_faturado'].sum():,.2f}"
)

print(
    f"Valor total pago: R$ "
    f"{resumo['total_pago'].sum():,.2f}"
)

print(
    f"Valor total glosado: R$ "
    f"{resumo['total_glosado'].sum():,.2f}"
)

print(
    f"Saldo restante simulado: R$ "
    f"{resumo['saldo_restante'].sum():,.2f}"
)


# ============================================================
# 9. VERIFICAÇÃO DAS DATAS
# ============================================================

print("\n--- 9. CONSISTÊNCIA DAS DATAS ---")

# Emissão não pode ocorrer depois do vencimento
registrar(
    (faturamento["data_emissao"] <=
     faturamento["data_vencimento"]).all(),
    "Data de emissão não é posterior ao vencimento"
)

# Verifica datas inválidas
for nome, tabela, coluna in [
    ("pagamentos", pagamentos, "data_pagamento"),
    ("glosas", glosas, "data_glosa")
]:

    registrar(
        tabela[coluna].notna().all(),
        f"{nome}: datas válidas e preenchidas"
    )

# Uma movimentação não pode ocorrer antes da emissão da fatura
data_emissao = faturamento.set_index("fatura_id")["data_emissao"]

data_pagamento_emissao = pagamentos["fatura_id"].map(data_emissao)
data_glosa_emissao = glosas["fatura_id"].map(data_emissao)

registrar(
    (pagamentos["data_pagamento"] >=
     data_pagamento_emissao).all(),
    "Pagamentos não ocorrem antes da emissão"
)

registrar(
    (glosas["data_glosa"] >=
     data_glosa_emissao).all(),
    "Glosas não ocorrem antes da emissão"
)


# ============================================================
# 10. AUDITORIA DOS CADASTROS AUXILIARES
# ============================================================

print("\n--- 10. AUDITORIA DOS CADASTROS ---")

# Verifica se as colunas essenciais existem
registrar(
    "convenio_id" in convenios.columns,
    "Cadastro de convenios possui convenio_id"
)

registrar(
    "unidade_id" in unidades.columns,
    "Cadastro de unidades possui unidade_id"
)

# Continua somente se as colunas necessárias existirem
if (
    "convenio_id" in convenios.columns
    and "unidade_id" in unidades.columns
):

    # Verifica identificadores nulos
    registrar(
        convenios["convenio_id"].notna().all(),
        "Cadastro de convenios sem IDs nulos"
    )

    registrar(
        unidades["unidade_id"].notna().all(),
        "Cadastro de unidades sem IDs nulos"
    )

    # Verifica identificadores duplicados
    registrar(
        not convenios["convenio_id"].duplicated().any(),
        "IDs de convenios unicos"
    )

    registrar(
        not unidades["unidade_id"].duplicated().any(),
        "IDs de unidades unicos"
    )

    # Verifica relacionamentos com o faturamento
    convenios_validos = set(convenios["convenio_id"])
    unidades_validas = set(unidades["unidade_id"])

    registrar(
        faturamento["convenio_id"].isin(convenios_validos).all(),
        "Todas as faturas possuem convenios cadastrados"
    )

    registrar(
        faturamento["unidade_id"].isin(unidades_validas).all(),
        "Todas as faturas possuem unidades cadastradas"
    )


# ============================================================
# 11. VALIDAÇÃO DAS REGRAS DOS CONVÊNIOS
# ============================================================

print("\n--- 11. REGRAS DOS CONVENIOS ---")

colunas_convenios = [
    "prazo_contratual_dias",
    "probabilidade_glosa",
    "perfil_pagamento"
]

for coluna in colunas_convenios:

    registrar(
        coluna in convenios.columns,
        f"Coluna {coluna} presente no cadastro"
    )

# Testes dos campos, se estiverem disponíveis
if "prazo_contratual_dias" in convenios.columns:

    prazo = pd.to_numeric(
        convenios["prazo_contratual_dias"],
        errors="coerce"
    )

    registrar(
        prazo.notna().all(),
        "Prazos contratuais preenchidos e numericos"
    )

    registrar(
        (prazo > 0).all(),
        "Prazos contratuais positivos"
    )


if "probabilidade_glosa" in convenios.columns:

    probabilidade = pd.to_numeric(
        convenios["probabilidade_glosa"],
        errors="coerce"
    )

    registrar(
        probabilidade.notna().all(),
        "Probabilidades de glosa preenchidas e numericas"
    )

    registrar(
        probabilidade.between(0, 1).all(),
        "Probabilidades de glosa entre 0 e 1"
    )


if "perfil_pagamento" in convenios.columns:

    perfis_validos = [
        "Pontual",
        "Regular",
        "Atrasado"
    ]

    registrar(
        convenios["perfil_pagamento"].isin(perfis_validos).all(),
        "Perfis de pagamento dentro das categorias esperadas"
    )


# ============================================================
# 11. RESUMO FINAL DA AUDITORIA
# ============================================================

print("\n" + "=" * 60)
print("RESULTADO FINAL DA AUDITORIA")
print("=" * 60)

print(f"Erros encontrados: {erros}")
print(f"Avisos encontrados: {avisos}")

if erros == 0:
    print("\nBASE APROVADA NAS VERIFICAÇÕES EXECUTADAS!")
else:
    print("\nBASE PRECISA DE INVESTIGAÇÃO.")

print("=" * 60)
