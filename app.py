import os
import pandas as pd
import plotly.express as px
import streamlit as st

from data_utils import carregar_dados

st.set_page_config(
    page_title="Validação de Ocorrências",
    page_icon="📦",
    layout="wide",
)

DATA_PATH_PADRAO = os.path.join(os.path.dirname(__file__), "data", "ocorrencias.xlsx")

# ---------------------------------------------------------------------------
# Sidebar: fonte de dados + filtros
# ---------------------------------------------------------------------------
st.sidebar.title("📦 Ocorrências")

arquivo_upload = st.sidebar.file_uploader(
    "Atualizar base (opcional)", type=["xlsx"],
    help="Envie uma planilha nova para substituir a base padrão sem mexer no código.",
)

fonte = arquivo_upload if arquivo_upload is not None else DATA_PATH_PADRAO
df = carregar_dados(fonte)

st.sidebar.caption(f"{len(df):,} registros carregados".replace(",", "."))

st.sidebar.markdown("### Filtros")

data_min, data_max = df["DATA"].min().date(), df["DATA"].max().date()
periodo = st.sidebar.date_input(
    "Período", value=(data_min, data_max), min_value=data_min, max_value=data_max
)
if isinstance(periodo, tuple) and len(periodo) == 2:
    dt_ini, dt_fim = periodo
else:
    dt_ini, dt_fim = data_min, data_max

placas_sel = st.sidebar.multiselect("Veículo (placa)", sorted(df["PLACA"].dropna().unique()))
motivos_sel = st.sidebar.multiselect("Categoria do motivo", sorted(df["MOTIVO_CATEGORIA"].dropna().unique()))
separadores_sel = st.sidebar.multiselect("Separador", sorted(df["NOME DO SEPARADOR"].dropna().unique()))
responsaveis_sel = st.sidebar.multiselect(
    "Registrado por", sorted(df["RESPONSAVEL PELO REGISTRO"].dropna().unique())
)

df_f = df[(df["DATA"].dt.date >= dt_ini) & (df["DATA"].dt.date <= dt_fim)]
if placas_sel:
    df_f = df_f[df_f["PLACA"].isin(placas_sel)]
if motivos_sel:
    df_f = df_f[df_f["MOTIVO_CATEGORIA"].isin(motivos_sel)]
if separadores_sel:
    df_f = df_f[df_f["NOME DO SEPARADOR"].isin(separadores_sel)]
if responsaveis_sel:
    df_f = df_f[df_f["RESPONSAVEL PELO REGISTRO"].isin(responsaveis_sel)]

# ---------------------------------------------------------------------------
# Cabeçalho + KPIs
# ---------------------------------------------------------------------------
st.title("Validação de Ocorrências")
st.caption(f"Período selecionado: {dt_ini.strftime('%d/%m/%Y')} a {dt_fim.strftime('%d/%m/%Y')}")

if df_f.empty:
    st.warning("Nenhum registro para os filtros selecionados.")
    st.stop()

total_ocorrencias = len(df_f)
total_falta_produto = int(df_f["FALTA_PRODUTO"].sum())
pct_falta_produto = total_falta_produto / total_ocorrencias * 100
veiculos_unicos = df_f["PLACA"].nunique()
notas_unicas = df_f["NOTA FISCAL"].nunique()
valor_financeiro = df_f["VALOR FINANCEIRO"].sum() if "VALOR FINANCEIRO" in df_f.columns else 0

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Ocorrências", f"{total_ocorrencias:,}".replace(",", "."))
c2.metric("Falta de Produto", f"{total_falta_produto:,}".replace(",", "."), f"{pct_falta_produto:.1f}% do total")
c3.metric("Veículos envolvidos", veiculos_unicos)
c4.metric("Notas fiscais distintas", f"{notas_unicas:,}".replace(",", "."))
c5.metric("Valor financeiro", f"R$ {valor_financeiro:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))

st.divider()

# ---------------------------------------------------------------------------
# Linha 1: evolução no tempo + motivos
# ---------------------------------------------------------------------------
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Ocorrências ao longo do tempo")
    serie = df_f.groupby(df_f["DATA"].dt.to_period("D")).size().reset_index(name="Ocorrências")
    serie["DATA"] = serie["DATA"].dt.to_timestamp()
    fig = px.bar(serie, x="DATA", y="Ocorrências")
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=350)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("Motivo das ocorrências")
    motivo_count = df_f["MOTIVO_CATEGORIA"].value_counts().reset_index()
    motivo_count.columns = ["Categoria", "Ocorrências"]
    fig = px.pie(motivo_count, names="Categoria", values="Ocorrências", hole=0.45)
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=350, showlegend=True)
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# Linha 2: ranking por veículo
# ---------------------------------------------------------------------------
st.subheader("Por veículo (placa)")
col1, col2 = st.columns(2)

with col1:
    st.markdown("**Ocorrências por veículo**")
    por_veiculo = df_f.groupby("PLACA").size().reset_index(name="Ocorrências").sort_values(
        "Ocorrências", ascending=False
    ).head(20)
    fig = px.bar(por_veiculo, x="Ocorrências", y="PLACA", orientation="h")
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=450, yaxis=dict(categoryorder="total ascending"))
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.markdown("**Quantidade de notas fiscais por veículo**")
    notas_veiculo = df_f.groupby("PLACA")["NOTA FISCAL"].nunique().reset_index(name="Notas").sort_values(
        "Notas", ascending=False
    ).head(20)
    fig = px.bar(notas_veiculo, x="Notas", y="PLACA", orientation="h")
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=450, yaxis=dict(categoryorder="total ascending"))
    st.plotly_chart(fig, use_container_width=True)

st.markdown("**Falta de produto por veículo**")
falta_veiculo = (
    df_f[df_f["FALTA_PRODUTO"]]
    .groupby("PLACA").size().reset_index(name="Ocorrências de Falta de Produto")
    .sort_values("Ocorrências de Falta de Produto", ascending=False)
    .head(20)
)
if not falta_veiculo.empty:
    fig = px.bar(falta_veiculo, x="PLACA", y="Ocorrências de Falta de Produto")
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=350)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Nenhuma ocorrência de falta de produto no período/filtros selecionados.")

st.divider()

# ---------------------------------------------------------------------------
# Linha 3: separadores e responsáveis pelo registro
# ---------------------------------------------------------------------------
col1, col2 = st.columns(2)

with col1:
    st.subheader("Ocorrências por separador")
    por_separador = df_f.groupby("NOME DO SEPARADOR").size().reset_index(name="Ocorrências").sort_values(
        "Ocorrências", ascending=False
    ).head(15)
    fig = px.bar(por_separador, x="Ocorrências", y="NOME DO SEPARADOR", orientation="h")
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=420, yaxis=dict(categoryorder="total ascending"))
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("Quem registrou a ocorrência")
    por_responsavel = df_f.groupby("RESPONSAVEL PELO REGISTRO").size().reset_index(name="Ocorrências").sort_values(
        "Ocorrências", ascending=False
    ).head(15)
    fig = px.bar(por_responsavel, x="Ocorrências", y="RESPONSAVEL PELO REGISTRO", orientation="h")
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=420, yaxis=dict(categoryorder="total ascending"))
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# Tabela detalhada + download
# ---------------------------------------------------------------------------
st.subheader("Registros detalhados")
colunas_tabela = [
    "DATA", "PLACA", "NOME DO ENTREGADOR", "NOTA FISCAL", "PRODUTO", "MOTIVO",
    "MOTIVO_CATEGORIA", "NOME DO SEPARADOR", "RESPONSAVEL PELO REGISTRO", "VALOR FINANCEIRO",
]
colunas_tabela = [c for c in colunas_tabela if c in df_f.columns]
st.dataframe(
    df_f[colunas_tabela].sort_values("DATA", ascending=False),
    use_container_width=True,
    hide_index=True,
)

csv = df_f[colunas_tabela].to_csv(index=False).encode("utf-8-sig")
st.download_button("⬇️ Baixar dados filtrados (CSV)", csv, "ocorrencias_filtradas.csv", "text/csv")
