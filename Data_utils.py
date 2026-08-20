"""
Funções de carga e limpeza dos dados de Ocorrências.
"""
import re
import pandas as pd
import streamlit as st

COLUNAS_ESPERADAS = [
    "DATA", "NOME DO ENTREGADOR", "PLACA", "CARREGAMENTO", "NOTA FISCAL",
    "CODIGO", "PRODUTO", "EMBALAGEM", "UNID", "MOTIVO",
    "RESPONSAVEL PELO REGISTRO", "CUSTO UN", "VALOR FINANCEIRO",
    "RESPONSAVEL / PCE", "NOME DO SEPARADOR", "CONFERENTE",
]

# Categorias de MOTIVO -> agrupamos as variações de digitação encontradas na planilha
CATEGORIAS_MOTIVO = [
    ("Falta de Produto", [r"FALTA", r"FALTOU"]),
    ("Mercadoria Não Embarcada", [r"NAO EMBARC", r"N[ÃA]O EMBARC", r"EMBARACAD"]),
    ("Avaria / Defeito", [r"AVARI", r"DEFEITO", r"VIOLAD"]),
    ("Produto Trocado", [r"TROCAD"]),
    ("Validade", [r"VALIDADE", r"VENCID", r"DATA CURTA", r"PROXIMO"]),
    ("Sobra", [r"SOBR"]),
    ("Erro de Separação/Conferência", [r"ERRO SEPARA", r"ERRO CONFERENTE", r"ERRO DO ENTREGADOR"]),
    ("Mercadoria Encontrada", [r"ENCONTRADA NO CARRO"]),
    ("Quantidade a Mais", [r"QUANTIDADE A MAIS"]),
]


def _normaliza_texto(serie: pd.Series) -> pd.Series:
    """Maiusculiza, remove espaços duplicados e tira espaços nas pontas."""
    return (
        serie.astype(str)
        .str.strip()
        .str.upper()
        .str.replace(r"\s+", " ", regex=True)
        .replace({"NAN": pd.NA, "": pd.NA})
    )


def categoriza_motivo(motivo: str) -> str:
    if pd.isna(motivo):
        return "Não informado"
    m = str(motivo).upper()
    for categoria, padroes in CATEGORIAS_MOTIVO:
        for padrao in padroes:
            if re.search(padrao, m):
                return categoria
    return "Outros"


@st.cache_data(show_spinner=False)
def carregar_dados(arquivo) -> pd.DataFrame:
    """Lê a planilha (aba 'Ocorrência 2026' se for o arquivo original, ou a
    primeira aba se já vier só com os dados) e devolve um DataFrame limpo."""
    xls = pd.ExcelFile(arquivo)
    aba = "Ocorrência 2026" if "Ocorrência 2026" in xls.sheet_names else xls.sheet_names[0]
    df = pd.read_excel(xls, sheet_name=aba)

    # a planilha original tem uma coluna sem nome antes de "DATA" (mês) — descarta se existir
    if df.columns[0] != "DATA" and "DATA" in df.columns:
        pass  # DATA já está nomeada corretamente, ok
    df = df.rename(columns={df.columns[0]: "MES"} if df.columns[0] not in COLUNAS_ESPERADAS else {})

    if "@dropdown" in df.columns:
        df = df.drop(columns=["@dropdown"])

    df["DATA"] = pd.to_datetime(df["DATA"], errors="coerce")
    df = df.dropna(subset=["DATA"]).copy()

    for col in ["PLACA", "MOTIVO", "RESPONSAVEL PELO REGISTRO", "NOME DO SEPARADOR",
                "NOME DO ENTREGADOR", "RESPONSAVEL / PCE", "CONFERENTE"]:
        if col in df.columns:
            df[col] = _normaliza_texto(df[col])

    if "NOTA FISCAL" in df.columns:
        df["NOTA FISCAL"] = pd.to_numeric(df["NOTA FISCAL"], errors="coerce")

    if "VALOR FINANCEIRO" in df.columns:
        df["VALOR FINANCEIRO"] = pd.to_numeric(df["VALOR FINANCEIRO"], errors="coerce")
    if "CUSTO UN" in df.columns:
        df["CUSTO UN"] = pd.to_numeric(df["CUSTO UN"], errors="coerce")

    df["MOTIVO_CATEGORIA"] = df["MOTIVO"].apply(categoriza_motivo)
    df["FALTA_PRODUTO"] = df["MOTIVO_CATEGORIA"] == "Falta de Produto"

    return df
