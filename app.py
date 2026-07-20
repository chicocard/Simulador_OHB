import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import io
from datetime import datetime

st.set_page_config(page_title="Simulador OHB", page_icon="🫁",
                   layout="wide", initial_sidebar_state="expanded")

C = dict(navy="#0F2D52", blue="#1A56DB", teal="#0E9F6E", violet="#7E3AF2",
         amber="#F59E0B", rose="#E02424", ink="#111928", slate="#6B7280",
         cloud="#F9FAFB", border="#E5E7EB", cons="#0E9F6E", mod="#1A56DB", agr="#E3A008")
SC = {"Conservador": C["cons"], "Moderado": C["mod"], "Agressivo": C["agr"]}
CHART = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F9FAFB",
             font=dict(family="Inter,system-ui,sans-serif", size=12, color=C["ink"]),
             margin=dict(l=14, r=14, t=42, b=14),
             legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                         bgcolor="rgba(255,255,255,.9)", bordercolor=C["border"],
                         borderwidth=1, font=dict(size=11)),
             hoverlabel=dict(bgcolor="white", bordercolor=C["border"],
                             font=dict(family="Inter,sans-serif", size=12)),
             hovermode="x unified")
GRID = dict(showgrid=True, gridcolor=C["border"], gridwidth=1, zeroline=False)

def sc(fig, h=380):
    fig.update_layout(**CHART, height=h)
    fig.update_xaxes(**GRID); fig.update_yaxes(**GRID)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

def bep_line(fig, lbl="Break-even"):
    fig.add_hline(y=0, line_dash="dot", line_color=C["rose"], line_width=1.5,
                  annotation_text=lbl, annotation_font=dict(color=C["rose"], size=10),
                  annotation_position="bottom right")

GLOSS = {
    "Break-even": (
        "Ponto de Equilibrio",
        "Volume minimo de sessoes em que a receita liquida cobre exatamente todos os custos "
        "(fixos + variaveis + depreciacao), resultando em lucro zero. "
        "Abaixo desse ponto ha prejuizo; acima, ha lucro.",
        "Formula: (Custo Fixo + Depreciacao) / Margem de Contribuicao por Sessao",
        "#1A56DB"
    ),
    "Payback": (
        "Prazo de Recuperacao do Investimento",
        "Tempo necessario para que o lucro acumulado iguale o investimento inicial "
        "(CAPEX + Capital de Giro). Nao considera o valor do dinheiro no tempo (metodo simples).",
        "Formula: CAPEX Total / Lucro Liquido Mensal",
        "#F59E0B"
    ),
    "EBITDA": (
        "Lucro Antes de Juros, Impostos, Depreciacao e Amortizacao",
        "Indicador de eficiencia operacional que exclui efeitos financeiros e contabeis. "
        "Mede a geracao de caixa operacional pura da atividade, independente da estrutura de capital.",
        "Formula: Receita Liquida - Custos Operacionais (sem depreciacao)",
        "#0E9F6E"
    ),
    "ROI": (
        "Retorno sobre o Investimento",
        "Mede a rentabilidade do capital investido. Um ROI de 100% significa que o investimento "
        "foi recuperado e gerou lucro equivalente ao capital aportado.",
        "Formula: (Lucro Total / CAPEX) x 100",
        "#0E9F6E"
    ),
    "Margem de Contribuicao": (
        "MC por Sessao",
        "Valor que cada sessao realizada contribui para cobrir os custos fixos apos deduzir "
        "seus custos variaveis diretos (principalmente oxigenio). "
        "Quanto maior a MC, mais rapidamente a operacao cobre seus custos fixos.",
        "Formula: (Valor/Sessao x (1 - Deducao)) - Custo Oxigenio/Sessao",
        "#7E3AF2"
    ),
    "CAPEX": (
        "Capital Expenditure - Investimento em Ativos",
        "Desembolso unico em ativos de longa duracao: camara hiperbarica, obras de "
        "adequacao, sistemas de gases medicinais e equipamentos de emergencia. "
        "Depreciado ao longo da vida util. Se a camara for arrendada (leasing), "
        "o CAPEX pode ser reduzido e substituido pelo custo mensal de arrendamento.",
        "Inclui: camara + obras + licenciamentos + equipamentos de suporte",
        "#0F2D52"
    ),
    "OPEX": (
        "Operational Expenditure - Despesas Operacionais",
        "Custos recorrentes mensais necessarios para manter a operacao. No simulador, o custo "
        "operacional fixo e detalhado em: equipe de operacao, energia eletrica, manutencao de "
        "equipamentos, manutencao de instalacoes, arrendamento de equipamentos, seguros e outros.",
        "Componentes: equipe + energia + manutencoes + arrendamento + seguros + outros + O2 (variavel)",
        "#6B7280"
    ),
    "Equipe de Operacao": (
        "Custo Mensal da Equipe de Operacao",
        "Folha de pagamento e encargos da equipe dedicada ao servico: medico hiperbarista "
        "(diretor tecnico), enfermeiros, tecnicos de enfermagem, operadores de camara e "
        "pessoal de apoio. E tipicamente o maior componente do custo fixo mensal.",
        "Referencia: R$ 35k-R$ 80k/mes para equipe minima (HOTFIG)",
        "#1A56DB"
    ),
    "Energia": (
        "Custo Mensal de Energia Eletrica",
        "Consumo de energia da operacao: compressores de ar medicinal, climatizacao da camara "
        "e das instalacoes, iluminacao e demais equipamentos eletricos. Varia com o numero de "
        "sessoes, mas e tratado como custo fixo mensal medio no modelo.",
        "Estimativa operacional: R$ 2k-R$ 25k/mes conforme porte",
        "#F59E0B"
    ),
    "Manutencao de Equipamentos": (
        "Custo Mensal de Manutencao dos Equipamentos",
        "Manutencao preventiva e corretiva da camara hiperbarica, compressores, valvulas, "
        "sistemas de gases e equipamentos de emergencia, incluindo contratos com fabricantes, "
        "pecas de reposicao e calibracoes obrigatorias.",
        "Referencia: 1%-3% do valor do equipamento ao ano (ABNT NBR 15943 / fabricantes)",
        "#0E9F6E"
    ),
    "Manutencao de Instalacoes": (
        "Custo Mensal de Manutencao das Instalacoes",
        "Conservacao predial da unidade: instalacoes eletricas e hidraulicas, pintura, "
        "climatizacao do ambiente, acessibilidade e adequacoes exigidas pela vigilancia "
        "sanitaria e pelo corpo de bombeiros.",
        "Inclui: predial + eletrica + hidraulica + climatizacao + adequacoes sanitarias",
        "#7E3AF2"
    ),
    "Arrendamento": (
        "Arrendamento de Equipamentos (Leasing)",
        "Custo mensal pago pelo uso da camara hiperbarica e equipamentos de suporte quando "
        "nao ha compra do ativo. E uma alternativa ao CAPEX: reduz o investimento inicial em "
        "troca de um custo fixo mensal. Ao usar arrendamento, reduza o CAPEX correspondente "
        "ao equipamento arrendado.",
        "Trade-off: menor CAPEX e payback mais curto vs. maior custo fixo mensal",
        "#E02424"
    ),
    "Depreciacao": (
        "Depreciacao Linear Mensal",
        "Reconhecimento contabil do desgaste do equipamento ao longo do tempo. "
        "Reduz o lucro tributavel mas NAO e uma saida de caixa mensal - "
        "o desembolso real ocorre no momento da compra. Equipamentos arrendados nao geram depreciacao.",
        "Formula: CAPEX / (Vida Util em Anos x 12 meses)",
        "#6B7280"
    ),
    "Taxa de Ocupacao": (
        "Ocupacao - Aproveitamento da Capacidade Instalada",
        "Percentual de aproveitamento da capacidade maxima de sessoes. "
        "Uma camara com capacidade para 10 sessoes/dia que realiza 7 opera a 70% de ocupacao. "
        "Considera ausencias, cancelamentos e manutencoes.",
        "Referencia de mercado: 40%-75% nos primeiros 24 meses (Senior Consultoria)",
        "#1A56DB"
    ),
    "Receita Liquida": (
        "Receita Liquida - Faturamento Efetivo",
        "Receita realmente recebida apos deducao de impostos sobre servicos "
        "(PIS, COFINS, ISS) e glosas de convenios. "
        "A deducao padrao de 18% e a media do mercado para servicos medicos.",
        "Formula: Receita Bruta x (1 - % Deducao Impostos e Glosas)",
        "#0E9F6E"
    ),
    "Glosa": (
        "Glosa - Recusa de Pagamento por Convenio",
        "Recusa parcial ou total de pagamento por parte de uma operadora de planos de saude, "
        "geralmente por inconsistencias em documentacao, codificacao ou justificativa clinica.",
        "Indice medio de glosas em OHB: 5%-15% (CFC / experiencia de mercado)",
        "#E02424"
    ),
    "Caixa Acumulado": (
        "Fluxo de Caixa Acumulado",
        "Soma de todas as entradas e saidas de caixa desde o inicio do projeto. "
        "Comeca negativo (= -CAPEX total investido) e sobe com o lucro mensal. "
        "Quando cruza zero, indica a recuperacao do investimento (payback).",
        "Inclui add-back de depreciacao (custo nao-caixa que melhora o fluxo real).",
        "#0E9F6E"
    ),
    "CBHPM": (
        "Classificacao Brasileira Hierarquizada de Procedimentos Medicos",
        "Tabela de referencia de honorarios medicos publicada pelo CFM/AMB. "
        "Para sessoes de Oxigenoterapia Hiperbarica, o codigo 2.01.04.32-5 "
        "estabelece o valor de R$ 1.515,43 por sessao como referencia nacional.",
        "Usada como base para contratos com convenios de alta complexidade.",
        "#F59E0B"
    ),
    "Tornado Chart": (
        "Grafico Tornado - Analise de Sensibilidade",
        "Mostra quais parametros tem maior impacto no resultado, ordenados por amplitude. "
        "As barras a direita indicam efeito positivo de aumentar o parametro; "
        "as barras a esquerda indicam efeito negativo. Os parametros mais impactantes aparecem no topo.",
        "Essencial para priorizar onde focar esforcos de melhoria.",
        "#1A56DB"
    ),
}

LIT = {
    "sessoes_dia":       {"v": 8,         "min": 1,       "max": 30,        "unit": "sess/dia",  "ref": "HOTFIG 2023"},
    "dias_uteis":        {"v": 22,        "min": 18,      "max": 26,        "unit": "dias/mes",  "ref": "padrao mercado"},
    "ocup_ini":          {"v": 0.40,      "min": 0.1,     "max": 1.0,       "unit": "%",         "ref": "Senior Consultoria"},
    "sessoes_protocolo": {"v": 30,        "min": 10,      "max": 60,        "unit": "sessoes",   "ref": "SBMH/HOTFIG"},
    "valor_sessao":      {"v": 1515.43,   "min": 200.0,   "max": 3000.0,    "unit": "R$/sessao", "ref": "CBHPM 2024"},
    "deducao":           {"v": 0.18,      "min": 0.0,     "max": 0.40,      "unit": "%",         "ref": "CFC / glosas medias"},
    "equipe":            {"v": 45000,     "min": 10000,   "max": 150000,    "unit": "R$/mes",    "ref": "HOTFIG equipe minima"},
    "energia":           {"v": 8000,      "min": 1000,    "max": 25000,     "unit": "R$/mes",    "ref": "estimativa operacional"},
    "manut_equip":       {"v": 6000,      "min": 500,     "max": 30000,     "unit": "R$/mes",    "ref": "ABNT NBR 15943 / fabricantes"},
    "manut_inst":        {"v": 2500,      "min": 0,       "max": 15000,     "unit": "R$/mes",    "ref": "Senior Consultoria"},
    "arrendamento":      {"v": 0,         "min": 0,       "max": 150000,    "unit": "R$/mes",    "ref": "mercado de leasing medico"},
    "seguros":           {"v": 3000,      "min": 500,     "max": 15000,     "unit": "R$/mes",    "ref": "CFM / ANVISA"},
    "outros_fx":         {"v": 4500,      "min": 0,       "max": 30000,     "unit": "R$/mes",    "ref": "-"},
    "custo_o2":          {"v": 25.0,      "min": 5.0,     "max": 100.0,     "unit": "R$/sessao", "ref": "White Martins"},
    "capex":             {"v": 3_500_000, "min": 0,       "max": 15_000_000,"unit": "R$",        "ref": "Senior Consultoria"},
    "vida_util":         {"v": 15,        "min": 5,       "max": 25,        "unit": "anos",      "ref": "ABNT NBR 15943"},
    "capital_giro":      {"v": 300_000,   "min": 0,       "max": 2_000_000, "unit": "R$",        "ref": "6 meses operacionais"},
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html,body,[class*="css"]{font-family:'Inter',system-ui,sans-serif;}

[data-testid="stSidebar"]{background:linear-gradient(180deg,#0F2D52 0%,#081729 100%);border-right:1px solid rgba(255,255,255,.05);height:100vh;}
[data-testid="stSidebar"] *{color:#CBD5E1 !important;}
/* Rolagem garantida com scrollbar destacada e sempre visivel */
[data-testid="stSidebar"] > div:first-child{height:100vh;overflow-y:scroll !important;padding-bottom:2rem;
    scrollbar-width:auto;scrollbar-color:#5B8DEF #0B1F3A;}
[data-testid="stSidebar"] > div:first-child::-webkit-scrollbar{width:11px;}
[data-testid="stSidebar"] > div:first-child::-webkit-scrollbar-thumb{
    background:#5B8DEF;border-radius:99px;border:2px solid #0B1F3A;min-height:48px;}
[data-testid="stSidebar"] > div:first-child::-webkit-scrollbar-thumb:hover{background:#7EA6F4;}
[data-testid="stSidebar"] > div:first-child::-webkit-scrollbar-track{background:#0B1F3A;border-radius:99px;}
/* Espacamento compacto entre widgets da sidebar */
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.35rem !important;}
[data-testid="stSidebar"] [data-testid="stElementContainer"]{margin-bottom:0 !important;}
[data-testid="stSidebar"] .stSlider{padding-bottom:0 !important;margin-bottom:-4px;}
[data-testid="stSidebar"] .stSlider [data-testid="stTickBarMin"],
[data-testid="stSidebar"] .stSlider [data-testid="stTickBarMax"]{font-size:.62rem;}
[data-testid="stSidebar"] .stNumberInput{margin-bottom:-2px;}
[data-testid="stSidebar"] .stNumberInput input{padding:4px 8px;font-size:.85rem;}
[data-testid="stSidebar"] label{font-size:.78rem !important;margin-bottom:0 !important;}
[data-testid="stSidebar"] hr{margin:8px 0 !important;}
[data-testid="stSidebar"] [data-testid="stExpander"] details{border:1px solid rgba(255,255,255,.12) !important;background:rgba(255,255,255,.03);}
[data-testid="stSidebar"] .stRadio label{padding:4px 12px;border-radius:8px;transition:background .15s;font-size:.88rem;}
[data-testid="stSidebar"] .stRadio label:hover{background:rgba(255,255,255,.08);}

.kpi{background:white;border-radius:14px;padding:16px 18px 12px;border:1px solid #E5E7EB;
     box-shadow:0 1px 4px rgba(0,0,0,.05),0 4px 16px rgba(0,0,0,.03);
     margin-bottom:4px;position:relative;overflow:visible;transition:box-shadow .2s;}
.kpi:hover{box-shadow:0 4px 20px rgba(0,0,0,.1);}
.kpi::before{content:'';position:absolute;top:0;left:0;width:4px;height:100%;
             background:#1A56DB;border-radius:4px 0 0 4px;}
.kpi.green::before{background:#0E9F6E;} .kpi.danger::before{background:#E02424;}
.kpi.warn::before{background:#F59E0B;}  .kpi.violet::before{background:#7E3AF2;}
.kpi .lbl{font-size:.67rem;font-weight:700;letter-spacing:.07em;text-transform:uppercase;
          color:#6B7280;margin-bottom:4px;display:flex;align-items:center;gap:5px;}
.kpi .val{font-size:1.5rem;font-weight:700;color:#111928;line-height:1.2;margin-bottom:3px;}
.kpi .sub{font-size:.67rem;color:#6B7280;}

/* Tooltip wrapper */
.tt-wrap{position:relative;display:inline-block;cursor:help;}
.tt-icon{display:inline-flex;align-items:center;justify-content:center;
         width:15px;height:15px;background:#E5E7EB;border-radius:50%;
         font-size:.6rem;font-weight:800;color:#6B7280;
         transition:background .15s,color .15s;vertical-align:middle;margin-left:3px;flex-shrink:0;}
.tt-icon:hover{background:#1A56DB;color:white;}
.tt-box{visibility:hidden;opacity:0;pointer-events:none;
        position:absolute;bottom:calc(100% + 10px);left:50%;transform:translateX(-50%);
        width:300px;background:#0F2D52;border-radius:12px;padding:14px 16px;
        box-shadow:0 12px 40px rgba(0,0,0,.4);z-index:99999;
        transition:opacity .18s ease,visibility .18s ease;
        border:1px solid rgba(255,255,255,.1);}
.tt-wrap:hover .tt-box,.tt-wrap:focus-within .tt-box{visibility:visible;opacity:1;pointer-events:auto;}
.tt-box::after{content:'';position:absolute;top:100%;left:50%;transform:translateX(-50%);
               border:7px solid transparent;border-top-color:#0F2D52;}
.tt-box.below{bottom:auto;top:calc(100% + 10px);}
.tt-box.below::after{top:auto;bottom:100%;border-top-color:transparent;border-bottom-color:#0F2D52;}
.tt-title{font-size:.8rem;font-weight:700;color:white;margin-bottom:7px;padding-bottom:6px;
          border-bottom:1px solid rgba(255,255,255,.12);}
.tt-body{font-size:.75rem;color:#CBD5E1;line-height:1.65;margin-bottom:8px;}
.tt-formula{font-size:.7rem;font-family:'Courier New',monospace;background:rgba(255,255,255,.08);
            color:#93C5FD;padding:6px 10px;border-radius:6px;
            border-left:3px solid #3B82F6;line-height:1.5;}

/* Inline glossary trigger */
.gloss-trigger{display:inline-flex;align-items:center;gap:4px;
               border-bottom:1.5px dashed #1A56DB;cursor:help;padding-bottom:1px;
               font-weight:600;color:#111928;}

/* Section header */
.sec-hdr{display:flex;align-items:center;gap:8px;margin:20px 0 12px;
         padding-bottom:8px;border-bottom:1px solid #E5E7EB;}
.sec-hdr h3{margin:0 !important;border:none !important;padding:0 !important;
            font-size:1rem !important;color:#0F2D52 !important;}

/* Info boxes */
.info-box{background:#FFFBEB;border:1px solid #FDE68A;border-radius:10px;
          padding:12px 16px;font-size:.82rem;color:#92400E;margin:10px 0;}
.success-box{background:#F0FDF4;border:1px solid #BBF7D0;border-radius:10px;
             padding:12px 16px;font-size:.82rem;color:#065F46;margin:10px 0;}

/* Tabs */
[data-testid="stTabs"] [role="tablist"]{border-bottom:2px solid #E5E7EB;gap:2px;}
[data-testid="stTabs"] [role="tab"]{border-radius:8px 8px 0 0;padding:8px 20px;
    font-size:.82rem;font-weight:600;color:#6B7280 !important;
    background:transparent;border:none !important;transition:all .15s;}
[data-testid="stTabs"] [role="tab"]:hover{background:#F9FAFB;color:#111928 !important;}
[data-testid="stTabs"] [aria-selected="true"]{background:white !important;
    color:#1A56DB !important;border-bottom:2px solid #1A56DB !important;
    box-shadow:0 -2px 8px rgba(26,86,219,.08);}

h1{color:#0F2D52 !important;font-weight:700 !important;letter-spacing:-.02em;font-size:1.75rem !important;}
h2{color:#0F2D52 !important;font-weight:600 !important;border-bottom:1px solid #E5E7EB;
   padding-bottom:6px;margin-top:22px !important;font-size:1.15rem !important;}
h3{color:#1A56DB !important;font-weight:600 !important;font-size:1rem !important;}
hr{border-color:#E5E7EB !important;margin:18px 0 !important;}
[data-testid="stExpander"]{border:1px solid #E5E7EB !important;border-radius:12px !important;
    box-shadow:none !important;margin-bottom:10px;}
</style>
"""

# ---- HELPERS ----------------------------------------------------------------
def fmt(v):
    s = f"R$ {abs(v):,.2f}".replace(",","X").replace(".",",").replace("X",".")
    return f"-{s}" if v < 0 else s

def fmtk(v):
    if abs(v) >= 1_000_000: return f"R$ {v/1_000_000:.2f}M".replace(".",",")
    if abs(v) >= 1_000:     return f"R$ {v/1_000:.1f}k".replace(".",",")
    return fmt(v)

def tt_html(term, pos=""):
    if term not in GLOSS: return ""
    titulo, corpo, formula, cor = GLOSS[term]
    pc = f" {pos}" if pos else ""
    return (f'<div class="tt-box{pc}">'
            f'<div class="tt-title"><span style="color:{cor};margin-right:5px">&#9679;</span> {titulo}</div>'
            f'<div class="tt-body">{corpo}</div>'
            f'<div class="tt-formula">{formula}</div>'
            f'</div>')

def kpi(lbl, val, sub="", kind="", term=None):
    tt = ""
    if term and term in GLOSS:
        tt = f'<span class="tt-wrap"><span class="tt-icon" tabindex="0">?</span>{tt_html(term, "below")}</span>'
    st.markdown(
        f'<div class="kpi {kind}">'
        f'  <div class="lbl">{lbl}{tt}</div>'
        f'  <div class="val">{val}</div>'
        f'  <div class="sub">{sub}</div>'
        f'</div>', unsafe_allow_html=True)

def sec(text, term=None):
    tt = ""
    if term and term in GLOSS:
        tt = f'<span class="tt-wrap"><span class="tt-icon" tabindex="0">?</span>{tt_html(term)}</span>'
    st.markdown(f'<div class="sec-hdr"><h3>{text}{tt}</h3></div>', unsafe_allow_html=True)

# ---- SIDEBAR ----------------------------------------------------------------
st.markdown(CSS, unsafe_allow_html=True)
st.sidebar.markdown(
    '<div style="padding:14px 0 6px">'
    '  <div style="font-size:1.3rem;font-weight:800;color:white;letter-spacing:-.02em">🫁 Simulador OHB</div>'
    '  <div style="font-size:.65rem;color:#475569;font-weight:600;letter-spacing:.1em;text-transform:uppercase;margin-top:3px">'
    '    Analise Financeira &middot; Oxigenoterapia Hiperbarica</div></div>', unsafe_allow_html=True)
st.sidebar.markdown("---")
page = st.sidebar.radio("Navegacao", [
    "📊  Dashboard Analitico",
    "🧮  Simulador Financeiro",
    "📉  Analise de Sensibilidade",
    "💹  ROI & Projecao 5 Anos",
    "📖  Parametros da Literatura",
    "📚  Glossario de Termos",
], label_visibility="collapsed")
st.sidebar.markdown("---")

with st.sidebar.expander("Receita e Operacao", expanded=False):
    st.caption("Capacidade, precificacao e deducoes.")
    s_dia  = st.slider("Sessoes/dia", LIT["sessoes_dia"]["min"], LIT["sessoes_dia"]["max"], LIT["sessoes_dia"]["v"])
    dias   = st.slider("Dias uteis/mes", 18, 26, LIT["dias_uteis"]["v"])
    ocup   = st.slider("Ocupacao ini. (%)", 10, 100, int(LIT["ocup_ini"]["v"]*100)) / 100
    v_sess = st.number_input("Valor/sessao (R$)", 200.0, 3000.0, LIT["valor_sessao"]["v"], 50.0)
    ded    = st.slider("Deducao imp.+glosas (%)", 0, 40, int(LIT["deducao"]["v"]*100)) / 100
    prot   = st.slider("Sessoes/protocolo", 10, 60, LIT["sessoes_protocolo"]["v"])

with st.sidebar.expander("Custo Operacional (R$/mes)", expanded=False):
    st.caption("Componentes detalhados do custo fixo mensal.")
    c_equipe = st.number_input("Equipe de operacao", 0.0, 300_000.0, float(LIT["equipe"]["v"]), 1_000.0,
                               help="Folha + encargos: medico hiperbarista, enfermagem, tecnicos e operadores")
    c_energia = st.number_input("Energia eletrica", 0.0, 60_000.0, float(LIT["energia"]["v"]), 500.0,
                                help="Compressores, climatizacao, iluminacao e demais equipamentos")
    c_manut_eq = st.number_input("Manutencao de equipamentos", 0.0, 60_000.0, float(LIT["manut_equip"]["v"]), 500.0,
                                 help="Preventiva e corretiva da camara, compressores e sistemas de gases")
    c_manut_inst = st.number_input("Manutencao de instalacoes", 0.0, 40_000.0, float(LIT["manut_inst"]["v"]), 500.0,
                                   help="Conservacao predial, eletrica, hidraulica e adequacoes sanitarias")
    c_arrend = st.number_input("Arrendamento de equipamentos", 0.0, 300_000.0, float(LIT["arrendamento"]["v"]), 1_000.0,
                               help="Leasing da camara e equipamentos. Se usar arrendamento, reduza o CAPEX")
    c_seguros = st.number_input("Seguros", 0.0, 40_000.0, float(LIT["seguros"]["v"]), 500.0,
                                help="Responsabilidade civil, equipamentos e predial")
    c_outros = st.number_input("Outros custos fixos", 0.0, 60_000.0, float(LIT["outros_fx"]["v"]), 500.0,
                               help="Aluguel do imovel, TI, contabilidade, marketing base etc.")
    o2 = st.number_input("Custo O2/sessao (R$)", 5.0, 100.0, LIT["custo_o2"]["v"], 1.0,
                         help="Custo variavel de oxigenio medicinal por sessao")

with st.sidebar.expander("Investimento", expanded=False):
    st.caption("CAPEX, vida util e capital de giro.")
    capex  = st.number_input("CAPEX (R$)", 0.0, 15_000_000.0, float(LIT["capex"]["v"]), 100_000.0,
                             help="Camara + obras + licenciamento. Pode ser reduzido se houver arrendamento")
    vu     = st.slider("Vida util (anos)", 5, 25, LIT["vida_util"]["v"])
    cg     = st.number_input("Capital de Giro (R$)", 0.0, 2_000_000.0, float(LIT["capital_giro"]["v"]), 50_000.0)

st.sidebar.caption("Simulador OHB v4.0 · 2026\nHOTFIG · SBMH · MSAC · CBHPM")

# ---- DERIVED GLOBALS -------------------------------------------------------
cf_tot      = c_equipe + c_energia + c_manut_eq + c_manut_inst + c_arrend + c_seguros + c_outros
deprec      = capex / (vu * 12) if vu > 0 else 0.0
capex_total = capex + cg
sess_mes    = s_dia * dias * ocup
mc_sess     = v_sess * (1 - ded) - o2
cf_dep      = cf_tot + deprec
rec_liq_mes = sess_mes * v_sess * (1 - ded)
cv_mes      = sess_mes * o2
ct_mes      = cf_tot + cv_mes + deprec
lucro_mes   = rec_liq_mes - ct_mes
margem_mes  = lucro_mes / rec_liq_mes * 100 if rec_liq_mes > 0 else 0
bep_sess    = cf_dep / mc_sess if mc_sess > 0 else float("inf")
pb_m        = capex_total / lucro_mes if lucro_mes > 0 else float("inf")
roi_1a      = (lucro_mes * 12 - capex_total) / capex_total * 100 if capex_total > 0 else 0

CUSTO_LABELS = ["Equipe de Operacao","Energia","Manut. Equipamentos","Manut. Instalacoes",
                "Arrendamento","Seguros","Outros Fixos"]
CUSTO_VALS   = [c_equipe, c_energia, c_manut_eq, c_manut_inst, c_arrend, c_seguros, c_outros]

# ===========================================================================
# PAGE 1: DASHBOARD
# ===========================================================================
if page == "📊  Dashboard Analitico":
    st.title("Dashboard Analitico - Simulador OHB")
    st.caption("Passe o mouse sobre o ? em cada indicador para ver a definicao do termo.")
    c1,c2,c3,c4 = st.columns(4)
    with c1: kpi("Sessoes/Mes", f"{sess_mes:.0f}", f"{s_dia}/dia · {dias}d · {ocup:.0%}", term="Taxa de Ocupacao")
    with c2: kpi("Receita Liquida/Mes", fmtk(rec_liq_mes), f"Bruta: {fmtk(sess_mes*v_sess)}", term="Receita Liquida")
    with c3: kpi("Resultado Mensal", fmtk(lucro_mes), f"Margem: {margem_mes:.1f}%", "green" if lucro_mes>0 else "danger")
    with c4:
        bep_str = f"{bep_sess:.0f} sess/mes" if np.isfinite(bep_sess) else "Inviavel"
        bep_sub = f"aprox. {bep_sess/dias:.1f} sess/dia" if np.isfinite(bep_sess) else "MC por sessao <= 0"
        kpi("Break-even", bep_str, bep_sub, term="Break-even")
    c5,c6,c7,c8 = st.columns(4)
    with c5: kpi("Custo Total/Mes", fmtk(ct_mes), f"CF: {fmtk(cf_tot)} · CV: {fmtk(cv_mes)}", term="OPEX")
    with c6:
        pb_str = f"{pb_m/12:.1f} anos" if pb_m < 600 else "Inviavel"
        kpi("Payback", pb_str, f"CAPEX: {fmtk(capex_total)}", "green" if pb_m<60 else "warn", term="Payback")
    with c7: kpi("MC/Sessao", fmt(mc_sess), "Margem de contribuicao unit.", term="Margem de Contribuicao")
    with c8: kpi("ROI Ano 1 (est.)", f"{roi_1a:.0f}%", "Lucro 12m / CAPEX", "green" if roi_1a>0 else "danger", term="ROI")
    st.markdown("---")
    ca,cb = st.columns(2)
    with ca:
        sec("Waterfall - Composicao do Resultado")
        cats = ["Receita Bruta","Impostos/Glosas","Equipe","Energia","Manutencoes",
                "Arrendamento","Seguros+Outros","Oxigenio (O2)","Depreciacao","Resultado"]
        vals = [sess_mes*v_sess, -sess_mes*v_sess*ded, -c_equipe, -c_energia,
                -(c_manut_eq+c_manut_inst), -c_arrend, -(c_seguros+c_outros), -cv_mes, -deprec, lucro_mes]
        fig = go.Figure(go.Waterfall(
            orientation="v",
            measure=["absolute"]+["relative"]*8+["total"],
            x=cats, y=vals,
            connector=dict(line=dict(color=C["border"],width=1)),
            increasing=dict(marker_color=C["teal"]),
            decreasing=dict(marker_color=C["rose"]),
            totals=dict(marker_color=C["blue"] if lucro_mes>0 else C["rose"]),
            text=[fmtk(v) for v in vals], textposition="outside", textfont=dict(size=9)))
        fig.update_layout(yaxis_tickprefix="R$ ", yaxis_tickformat=",.0f", title_text="Cascata de valor - R$/mes")
        fig.update_xaxes(tickangle=-30, tickfont=dict(size=9))
        sc(fig, 360)
    with cb:
        sec("Composicao de Custos Mensais", term="OPEX")
        labels = CUSTO_LABELS + ["Oxigenio","Depreciacao"]
        values = CUSTO_VALS + [cv_mes, deprec]
        pal = [C["blue"],C["amber"],C["teal"],C["violet"],C["rose"],"#EC4899","#94A3B8","#0EA5E9","#64748B"]
        lbl_nz = [l for l,v in zip(labels,values) if v > 0]
        val_nz = [v for v in values if v > 0]
        pal_nz = [p for p,v in zip(pal,values) if v > 0]
        fig2 = go.Figure(go.Pie(labels=lbl_nz, values=val_nz, hole=0.52,
            marker=dict(colors=pal_nz, line=dict(color="white",width=2)),
            hovertemplate="<b>%{label}</b><br>R$ %{value:,.0f} · %{percent}<extra></extra>"))
        fig2.add_annotation(text=f"<b>{fmtk(ct_mes)}</b><br>total/mes", x=0.5, y=0.5,
                            showarrow=False, font=dict(size=12))
        sc(fig2, 360)
    ca2,cb2 = st.columns(2)
    with ca2:
        sec("Break-even por Taxa de Ocupacao", term="Break-even")
        ocup_r = np.linspace(0.1,1.0,80)
        luc_r  = [s_dia*dias*o_*v_sess*(1-ded)-(cf_tot+s_dia*dias*o_*o2+deprec) for o_ in ocup_r]
        fig3 = go.Figure()
        fig3.add_scatter(x=ocup_r*100, y=[min(0,l) for l in luc_r], fill="tozeroy",
            fillcolor="rgba(224,36,36,.07)", line=dict(width=0), showlegend=False, hoverinfo="skip")
        fig3.add_scatter(x=ocup_r*100, y=[max(0,l) for l in luc_r], fill="tozeroy",
            fillcolor="rgba(14,159,110,.09)", line=dict(width=0), showlegend=False, hoverinfo="skip")
        fig3.add_scatter(x=ocup_r*100, y=luc_r, mode="lines",
            line=dict(color=C["blue"],width=2.5), name="Resultado",
            hovertemplate="Ocupacao: %{x:.0f}%<br>Resultado: R$ %{y:,.0f}<extra></extra>")
        fig3.add_vline(x=ocup*100, line_dash="dot", line_color=C["teal"],
                       annotation_text=f"Atual {ocup:.0%}", annotation_font=dict(color=C["teal"],size=10))
        bep_line(fig3)
        fig3.update_layout(xaxis_title="Taxa de Ocupacao (%)", yaxis_title="Resultado (R$/mes)")
        fig3.update_xaxes(ticksuffix="%"); fig3.update_yaxes(tickprefix="R$ ", tickformat=",.0f")
        sc(fig3, 320)
    with cb2:
        sec("Sensibilidade ao Valor por Sessao")
        v_r = np.linspace(200,3000,80)
        l_r = [sess_mes*v_*(1-ded)-(cf_tot+sess_mes*o2+deprec) for v_ in v_r]
        fig4 = go.Figure()
        fig4.add_scatter(x=v_r, y=l_r, mode="lines", line=dict(color=C["violet"],width=2.5),
            hovertemplate="R$ %{x:.0f}/sessao<br>Resultado: R$ %{y:,.0f}<extra></extra>")
        fig4.add_vline(x=v_sess, line_dash="dot", line_color=C["amber"],
                       annotation_text=f"CBHPM R${v_sess:.0f}", annotation_font=dict(color=C["amber"],size=10))
        bep_line(fig4)
        fig4.update_layout(xaxis_title="Valor por Sessao (R$)", yaxis_title="Resultado (R$/mes)")
        fig4.update_xaxes(tickprefix="R$ "); fig4.update_yaxes(tickprefix="R$ ", tickformat=",.0f")
        sc(fig4, 320)
    st.markdown("---")
    st.markdown('<div style="font-size:.75rem;color:#6B7280;">💡 <strong>Dica:</strong> Passe o mouse sobre o <strong>?</strong> em qualquer indicador para ver a definicao, a formula e a fonte de referencia.</div>', unsafe_allow_html=True)

# ===========================================================================
# PAGE 2: SIMULADOR FINANCEIRO (12 MESES)
# ===========================================================================
elif page == "🧮  Simulador Financeiro":
    st.title("Simulador Financeiro - Projecao Mensal")
    st.caption("Projecao de 12 meses com ramp-up automatico. Parametros pre-carregados da literatura.")
    c_ref,c_adj = st.columns([2,1])
    with c_ref:
        sec("Parametros da Literatura")
        rows = [{"Parametro":k.replace("_"," ").title(),"Valor Padrao":f"{v['v']:,.2f} {v['unit']}","Fonte":v["ref"]}
                for k,v in LIT.items()]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True, height=300)
    with c_adj:
        sec("Ajustes Rapidos")
        adj_ocup = st.slider("Ocupacao (%)", 10, 100, int(ocup*100), key="d_ocup") / 100
        adj_vs   = st.number_input("Valor/sessao (R$)", 200.0, 3000.0, v_sess, 50.0, key="d_vs")
        adj_cf   = st.number_input("Custos fixos/mes", 10_000.0, 500_000.0, cf_tot, 1_000.0, key="d_cf",
                                   help="Soma dos componentes detalhados na barra lateral")
    rows_p = []; caixa = -capex_total
    for m in range(1,13):
        ramp = min(m/4,1.0); ocup_m = min(adj_ocup+(m/12)*0.04,0.98)*ramp
        sm = s_dia*dias*ocup_m; rl=sm*adj_vs*(1-ded); cv_m=sm*o2; ct_m=adj_cf+cv_m+deprec
        lm = rl-ct_m; caixa += lm+deprec
        rows_p.append({"Mes":f"M{m:02d}","Sessoes":round(sm,1),"Rec.Bruta":sm*adj_vs,
                       "Rec.Liq.":rl,"Custo Total":ct_m,"EBITDA":rl-(adj_cf+cv_m),"Lucro":lm,"Caixa Acum.":caixa})
    df_p = pd.DataFrame(rows_p)
    st.markdown("---")
    c1,c2,c3,c4 = st.columns(4)
    with c1: kpi("Receita Liq. Ano 1", fmtk(df_p["Rec.Liq."].sum()), term="Receita Liquida")
    with c2: kpi("EBITDA Ano 1", fmtk(df_p["EBITDA"].sum()), kind="green" if df_p["EBITDA"].sum()>0 else "danger", term="EBITDA")
    with c3: kpi("Lucro Ano 1", fmtk(df_p["Lucro"].sum()), kind="green" if df_p["Lucro"].sum()>0 else "danger")
    pb_row = df_p[df_p["Caixa Acum."]>=0]
    with c4: kpi("BEP Operacional", pb_row.iloc[0]["Mes"] if not pb_row.empty else ">M12", "1o mes caixa >= 0", term="Caixa Acumulado")
    ca,cb = st.columns(2)
    with ca:
        sec("Receita, Custo e Lucro - Mensal")
        fig = go.Figure()
        fig.add_bar(x=df_p["Mes"], y=df_p["Rec.Liq."], name="Receita Liq.", marker_color=C["teal"], opacity=0.75)
        fig.add_bar(x=df_p["Mes"], y=df_p["Custo Total"], name="Custo Total", marker_color=C["rose"], opacity=0.75)
        fig.add_scatter(x=df_p["Mes"], y=df_p["Lucro"], mode="lines+markers", name="Lucro",
            line=dict(color=C["blue"],width=2.5), marker=dict(size=5,color="white",line=dict(color=C["blue"],width=2)))
        fig.update_layout(barmode="group"); fig.update_yaxes(tickprefix="R$ ", tickformat=",.0f")
        sc(fig, 320)
    with cb:
        sec("Caixa Acumulado - Recuperacao do Investimento", term="Caixa Acumulado")
        fig2 = go.Figure()
        fig2.add_scatter(x=df_p["Mes"], y=df_p["Caixa Acum."], mode="lines+markers", name="Caixa Acum.",
            line=dict(color=C["blue"],width=2.5), marker=dict(size=5,color="white",line=dict(color=C["blue"],width=2)),
            fill="tozeroy", fillcolor="rgba(14,159,110,.07)",
            hovertemplate="<b>%{x}</b><br>R$ %{y:,.0f}<extra></extra>")
        fig2.add_hline(y=0, line_dash="dot", line_color=C["rose"], annotation_text="Recuperacao do CAPEX")
        fig2.update_yaxes(tickprefix="R$ ", tickformat=",.0f")
        sc(fig2, 320)
    sec("Composicao do Custo Fixo Mensal")
    fig_cf = go.Figure(go.Bar(
        x=CUSTO_VALS, y=CUSTO_LABELS, orientation="h",
        marker=dict(color=[C["blue"],C["amber"],C["teal"],C["violet"],C["rose"],"#EC4899","#94A3B8"]),
        text=[fmtk(v) for v in CUSTO_VALS], textposition="outside",
        hovertemplate="<b>%{y}</b><br>R$ %{x:,.0f}/mes<extra></extra>"))
    fig_cf.update_xaxes(tickprefix="R$ ", tickformat=",.0f")
    sc(fig_cf, 300)
    sec("Tabela de Projecao Mensal")
    df_show = df_p.copy()
    df_show["Sessoes"] = df_show["Sessoes"].apply(lambda x: f"{x:,.0f}")
    for col in ["Rec.Bruta","Rec.Liq.","Custo Total","EBITDA","Lucro","Caixa Acum."]: df_show[col]=df_show[col].apply(fmt)
    st.dataframe(df_show, use_container_width=True, hide_index=True)
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter") as w:
        df_p.round(2).to_excel(w, sheet_name="Projecao 12m", index=False)
    st.download_button("Exportar Projecao (.xlsx)", data=buf.getvalue(),
        file_name=f"ohb_projecao_{datetime.now():%Y%m%d}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# ===========================================================================
# PAGE 3: ANALISE DE SENSIBILIDADE
# ===========================================================================
elif page == "📉  Analise de Sensibilidade":
    st.title("Analise de Sensibilidade")
    c1,c2 = st.columns(2)
    with c1: var_pct=st.slider("Variacao (+/- %)",5,50,20)
    with c2: metrica=st.selectbox("Metrica de saida",["Lucro Mensal","Margem (%)","Break-even (sess/mes)"])
    def calc(s_d,o_,v_s,d_,eq_,en_,mq_,mi_,ar_,o2_,cap_):
        cf_ = eq_+en_+mq_+mi_+ar_+c_seguros+c_outros
        sm=s_d*dias*o_; rl=sm*v_s*(1-d_); cv_=sm*o2_; dp=cap_/(vu*12) if vu>0 else 0.0
        ct_=cf_+cv_+dp; luc=rl-ct_
        mc_=v_s*(1-d_)-o2_; bep_=(cf_+dp)/mc_ if mc_>0 else float("inf")
        if metrica=="Lucro Mensal": return luc
        elif metrica=="Margem (%)": return luc/rl*100 if rl>0 else 0
        else: return bep_
    b0 = dict(s_d=s_dia,o_=ocup,v_s=v_sess,d_=ded,eq_=c_equipe,en_=c_energia,
              mq_=c_manut_eq,mi_=c_manut_inst,ar_=c_arrend,o2_=o2,cap_=capex)
    base = calc(**b0)
    params = {"Sessoes/dia":(s_dia,"s_d"),"Ocupacao":(ocup,"o_"),"Valor/Sessao":(v_sess,"v_s"),
              "Ded. Imp./Glosas":(ded,"d_"),"Equipe de Operacao":(c_equipe,"eq_"),
              "Energia":(c_energia,"en_"),"Manut. Equipamentos":(c_manut_eq,"mq_"),
              "Manut. Instalacoes":(c_manut_inst,"mi_"),"Arrendamento":(c_arrend,"ar_"),
              "Custo O2/Sessao":(o2,"o2_"),"CAPEX":(capex,"cap_")}
    torn=[]
    for nome,(val,key) in params.items():
        if val == 0: continue  # parametros zerados nao geram variacao
        b=b0.copy(); b[key]=val*(1-var_pct/100); vlo=calc(**b)
        b=b0.copy(); b[key]=val*(1+var_pct/100); vhi=calc(**b)
        torn.append({"Parametro":nome,"Lo":vlo-base,"Hi":vhi-base,"Amp":abs(vhi-vlo)})
    df_t=pd.DataFrame(torn).sort_values("Amp",ascending=True)
    ca,cb = st.columns(2)
    with ca:
        sec("Tornado Chart", term="Tornado Chart")
        fig=go.Figure()
        last_idx = df_t.index[-1] if len(df_t) else None
        for idx,row in df_t.iterrows():
            show_leg=bool(idx==last_idx)
            fig.add_bar(y=[row["Parametro"]],x=[row["Lo"]],orientation="h",marker_color=C["rose"],name=f"-{var_pct}%",showlegend=show_leg)
            fig.add_bar(y=[row["Parametro"]],x=[row["Hi"]],orientation="h",marker_color=C["teal"],name=f"+{var_pct}%",showlegend=show_leg)
        fig.update_layout(barmode="overlay",bargap=0.3)
        if "Lucro" in metrica: fig.update_xaxes(tickprefix="R$ ",tickformat="+,.0f")
        sc(fig,440)
    with cb:
        sec("Spider Chart - Sensibilidade Relativa")
        pcts=list(range(-var_pct,var_pct+1,max(1,var_pct//6))); fig2=go.Figure()
        pal2=[C["blue"],C["teal"],C["violet"],C["amber"],C["rose"],"#EC4899","#14B8A6","#0EA5E9","#84CC16","#F97316","#64748B"]
        for i,(nome,(val,key)) in enumerate(params.items()):
            if val == 0: continue
            y_=[]; b=b0.copy()
            for p_ in pcts: b[key]=val*(1+p_/100); y_.append(calc(**b)-base)
            fig2.add_scatter(x=pcts,y=y_,mode="lines",name=nome,line=dict(color=pal2[i%len(pal2)],width=2))
        fig2.add_vline(x=0,line_dash="solid",line_color=C["border"]); fig2.add_hline(y=0,line_dash="dot",line_color=C["rose"])
        fig2.update_xaxes(ticksuffix="%",title_text="Variacao do Parametro (%)")
        if "Lucro" in metrica: fig2.update_yaxes(tickprefix="R$ ",tickformat=",.0f")
        sc(fig2,440)
    st.markdown("---")
    ca2,cb2 = st.columns(2)
    with ca2:
        sec("Mapa de Calor - Ocupacao x Valor/Sessao")
        o_r=np.linspace(0.2,1.0,22); v_r2=np.linspace(400,3000,22)
        Z=np.array([[s_dia*dias*o_*v_*(1-ded)-(cf_tot+s_dia*dias*o_*o2+deprec) for v_ in v_r2] for o_ in o_r])
        fig3=go.Figure(go.Heatmap(x=[f"R${v:.0f}" for v in v_r2],y=[f"{o:.0%}" for o in o_r],z=Z,
            colorscale="RdYlGn",zmid=0,hovertemplate="Ocupacao: %{y}<br>Valor: %{x}<br>Lucro: R$ %{z:,.0f}<extra></extra>",
            colorbar=dict(title="R$/mes",tickformat=",.0f")))
        fig3.update_layout(xaxis_title="Valor/Sessao",yaxis_title="Ocupacao"); sc(fig3,380)
    with cb2:
        sec("Mapa de Calor - Sessoes/Dia x Custo Fixo")
        s_r=np.arange(2,22,1); cf_r=np.linspace(30_000,180_000,20)
        Z2=np.array([[s_*dias*ocup*v_sess*(1-ded)-(cf_+s_*dias*ocup*o2+deprec) for cf_ in cf_r] for s_ in s_r])
        fig4=go.Figure(go.Heatmap(x=[f"{c/1000:.0f}k" for c in cf_r],y=[f"{s}" for s in s_r],z=Z2,
            colorscale="RdYlGn",zmid=0,hovertemplate="Sessoes/dia: %{y}<br>CF: R$ %{x}<br>Lucro: R$ %{z:,.0f}<extra></extra>",
            colorbar=dict(title="R$/mes",tickformat=",.0f")))
        fig4.update_layout(xaxis_title="Custo Fixo (R$k/mes)",yaxis_title="Sessoes/Dia"); sc(fig4,380)
    sec("Sensibilidade ao Crescimento da Ocupacao - 24 Meses")
    st.caption("Cada linha projeta o lucro mensal com uma taxa anual de crescimento da ocupacao (limitada a 98%).")
    taxas=[0.0,0.10,0.20,0.35,0.50]; pal_t=[C["rose"],C["amber"],C["blue"],C["teal"],C["violet"]]
    fig5=go.Figure()
    for taxa,cor in zip(taxas,pal_t):
        y5=[]
        for m in range(24):
            ocup_m = min(ocup*(1+taxa)**(m/12), 0.98)
            sm = s_dia*dias*ocup_m
            rl_=sm*v_sess*(1-ded); ct_=cf_tot+sm*o2+deprec; y5.append(rl_-ct_)
        fig5.add_scatter(x=list(range(1,25)),y=y5,mode="lines",name=f"+{taxa:.0%}/ano",line=dict(color=cor,width=2))
    bep_line(fig5)
    fig5.update_layout(xaxis_title="Mes",yaxis_title="Lucro Mensal (R$)")
    fig5.update_yaxes(tickprefix="R$ ",tickformat=",.0f"); sc(fig5,320)

# ===========================================================================
# PAGE 4: ROI 5 ANOS
# ===========================================================================
elif page == "💹  ROI & Projecao 5 Anos":
    st.title("ROI & Projecao de 5 Anos")
    st.caption("Projecao deterministica com tres cenarios. Passe o mouse sobre ? para ver definicoes.")
    tab_c,tab_m,tab_a = st.tabs(["   Conservador","   Moderado","   Agressivo"])
    def scen(key,si,cr,oi,mk):
        c1,c2,c3,c4=st.columns(4)
        with c1: si_=st.slider("Sessoes/dia Ano 1",1,20,int(si),key=f"{key}_si")
        with c2: cr_=st.slider("Crescimento anual (%)",0,100,int(cr),key=f"{key}_cr")/100
        with c3: mk_=st.number_input("Marketing/mes (R$)",0.0,80_000.0,float(mk),500.0,key=f"{key}_mk")
        with c4: oi_=st.slider("Ocupacao inicial (%)",10,100,int(oi),key=f"{key}_oi")/100
        return si_,cr_,mk_,oi_
    with tab_c: sc_c=scen("c",3,12,40,2_000)
    with tab_m: sc_m=scen("m",6,25,60,4_000)
    with tab_a: sc_a=scen("a",10,45,75,8_000)
    def proj(si,cr,mk,oi,label):
        rows=[]; cx=-capex_total
        for ano in range(1,6):
            s_d=min(si*(1+cr)**(ano-1),30); o_=min(oi+(ano-1)*0.08,0.97)
            for m in range(1,13):
                ramp=(m/4) if (ano==1 and m<=4) else 1.0; sm=s_d*dias*o_*ramp
                rb=sm*v_sess; rl=rb*(1-ded); cv_m=sm*o2; ct_m=cf_tot+mk+deprec+cv_m
                eb=rl-(cf_tot+mk+cv_m); lm=rl-ct_m; cx+=lm+deprec
                rows.append({"Ano":ano,"M":(ano-1)*12+m,"Lbl":f"A{ano}M{m:02d}",
                             "Sess":round(sm,1),"RecLiq":rl,"EBITDA":eb,"Lucro":lm,"Caixa":cx,"Cenario":label})
        return pd.DataFrame(rows)
    df_c=proj(*sc_c,"Conservador"); df_m=proj(*sc_m,"Moderado"); df_a=proj(*sc_a,"Agressivo")
    df_all=pd.concat([df_c,df_m,df_a],ignore_index=True)
    st.markdown("---")
    sec("Resumo dos 3 Cenarios - 5 Anos")
    for df_,label,bg in [(df_c,"Conservador","#D1FAE5"),(df_m,"Moderado","#DBEAFE"),(df_a,"Agressivo","#FEF3C7")]:
        st.markdown(f'<span style="background:{bg};padding:4px 14px;border-radius:99px;font-size:.75rem;font-weight:700">{label}</span>', unsafe_allow_html=True)
        luc5=df_["Lucro"].sum(); cx5=df_["Caixa"].iloc[-1]; roi5=luc5/capex_total*100 if capex_total>0 else 0
        pb_=df_[df_["Caixa"]>=0]; pb_s=(f"{int(pb_.iloc[0]['M']//12)}a {int(pb_.iloc[0]['M']%12)}m" if not pb_.empty else "Nao atingido")
        c1,c2,c3,c4,c5=st.columns(5)
        with c1: kpi("Rec.Liq. 5a",fmtk(df_["RecLiq"].sum()),term="Receita Liquida")
        with c2: kpi("EBITDA 5a",fmtk(df_["EBITDA"].sum()),kind="green" if df_["EBITDA"].sum()>0 else "danger",term="EBITDA")
        with c3: kpi("ROI Total",f"{roi5:.0f}%",kind="green" if roi5>0 else "danger",term="ROI")
        with c4: kpi("Caixa Ano 5",fmtk(cx5),kind="green" if cx5>0 else "danger",term="Caixa Acumulado")
        with c5: kpi("Payback",pb_s,kind="green" if "Nao" not in pb_s else "danger",term="Payback")
        st.markdown("")
    sec("Fluxo de Caixa Acumulado - 60 Meses", term="Caixa Acumulado")
    fig1=go.Figure()
    fig1.add_hrect(y0=-capex_total,y1=0,fillcolor="rgba(224,36,36,.04)",line_width=0)
    for df_,nome in [(df_c,"Conservador"),(df_m,"Moderado"),(df_a,"Agressivo")]:
        fig1.add_scatter(x=df_["Lbl"],y=df_["Caixa"],mode="lines",name=nome,line=dict(color=SC[nome],width=2.5))
    bep_line(fig1,"Break-even do investimento")
    for a in range(2,6): fig1.add_vline(x=f"A{a}M01",line_dash="dot",line_color=C["border"],line_width=1)
    fig1.update_yaxes(tickprefix="R$ ",tickformat=",.0f"); fig1.update_xaxes(tickangle=-45,tickfont=dict(size=8)); sc(fig1,400)
    ca,cb=st.columns(2)
    with ca:
        sec("EBITDA Anual", term="EBITDA")
        df_eb=df_all.groupby(["Ano","Cenario"])["EBITDA"].sum().reset_index(); fig2=go.Figure()
        for nome in ["Conservador","Moderado","Agressivo"]:
            d=df_eb[df_eb["Cenario"]==nome]; fig2.add_bar(x=d["Ano"],y=d["EBITDA"],name=nome,marker_color=SC[nome],marker_line_width=0)
        bep_line(fig2,"EBITDA=0"); fig2.update_layout(barmode="group",xaxis_title="Ano"); fig2.update_yaxes(tickprefix="R$ ",tickformat=",.0f"); sc(fig2,320)
    with cb:
        sec("Margem Liquida Mensal (%)")
        fig3=go.Figure()
        fig3.add_hrect(y0=30,y1=60,fillcolor="rgba(14,159,110,.06)",line_width=0)
        for df_,nome in [(df_c,"Conservador"),(df_m,"Moderado"),(df_a,"Agressivo")]:
            mg=df_["Lucro"]/df_["RecLiq"].replace(0,float("nan"))*100
            fig3.add_scatter(x=df_["Lbl"],y=mg,mode="lines",name=nome,line=dict(color=SC[nome],width=2))
        bep_line(fig3); fig3.update_xaxes(tickangle=-45,tickfont=dict(size=8)); fig3.update_yaxes(ticksuffix="%"); sc(fig3,320)
    tc,tm,ta=st.tabs(["   Conservador","   Moderado","   Agressivo"])
    def tbl(df):
        g=df.groupby("Ano").agg(Sessoes=("Sess","sum"),**{"Rec.Liq.":("RecLiq","sum"),"EBITDA":("EBITDA","sum"),"Lucro":("Lucro","sum"),"Caixa Fim":("Caixa","last")}).reset_index()
        g["Margem"]=(g["Lucro"]/g["Rec.Liq."]*100).map("{:.1f}%".format); g["Status"]=g["Lucro"].apply(lambda x:"OK" if x>0 else "X")
        g["Sessoes"]=g["Sessoes"].map("{:,.0f}".format)
        for col in ["Rec.Liq.","EBITDA","Lucro","Caixa Fim"]: g[col]=g[col].apply(fmt)
        return g
    with tc: st.dataframe(tbl(df_c),use_container_width=True,hide_index=True)
    with tm: st.dataframe(tbl(df_m),use_container_width=True,hide_index=True)
    with ta: st.dataframe(tbl(df_a),use_container_width=True,hide_index=True)
    buf=io.BytesIO()
    with pd.ExcelWriter(buf,engine="xlsxwriter") as w:
        for df_,nome in [(df_c,"Conservador"),(df_m,"Moderado"),(df_a,"Agressivo")]: df_.round(2).to_excel(w,sheet_name=nome,index=False)
    st.download_button("Exportar ROI 5 Anos (.xlsx)",data=buf.getvalue(),file_name=f"ohb_roi_{datetime.now():%Y%m%d}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# ===========================================================================
# PAGE 5: PARAMETROS DA LITERATURA
# ===========================================================================
elif page == "📖  Parametros da Literatura":
    st.title("Parametros da Literatura")
    st.caption("Todos os valores padrao do simulador sao baseados nas fontes abaixo.")
    sec("Tabela de Parametros")
    rows=[{"Parametro":k.replace("_"," ").title(),"Valor Padrao":f"{v['v']:,.2f}","Unidade":v["unit"],"Fonte":v["ref"]} for k,v in LIT.items()]
    st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    st.markdown("---")
    c1,c2=st.columns(2)
    with c1:
        st.subheader("Fontes Clinicas")
        st.markdown("**HOTFIG 2023** - Padroes internacionais de seguranca e capacidade operacional\n\n**SBMH** - Indicacoes clinicas e media de sessoes por protocolo (10-60)\n\n**CFM** - Requisitos do medico diretor e regulamentacao\n\n**MSAC (Australia, 2014)** - Cost-avoidance em pe diabetico: -75% amputacoes\n\n**CBHPM 2024** - R$ 1.515,43/sessao - codigo 2.01.04.32-5")
    with c2:
        st.subheader("Fontes Financeiras")
        st.markdown("**Senior Consultoria** - CAPEX camaras monoplace (R$ 800k-R$ 2,5M) e multiplace (R$ 3M-R$ 12M)\n\n**White Martins** - Custo oxigenio medicinal (R$ 15-R$ 40/sessao)\n\n**CFC** - Aliquotas de deducao fiscal para servicos medicos\n\n**ABNT NBR 15943** - Vida util de equipamentos de pressao: 10-25 anos\n\n**NFPA-99 (2021)** - Norma para sistemas de gases medicinais")
    sec("Benchmarks de Mercado")
    st.dataframe(pd.DataFrame({
        "Indicador":["Sessoes/dia (pequeno porte)","Sessoes/dia (medio porte)","Ocupacao media","Break-even tipico","Payback tipico","Margem op. madura","Custo O2/sessao","Equipe de operacao minima","Arrendamento camara monoplace"],
        "Faixa":["2-6","8-16","45%-75%","3-6 sess/dia","3-9 anos","40%-65%","R$ 15-R$ 40","R$ 35k-R$ 80k/mes","R$ 25k-R$ 60k/mes"],
        "Fonte":["HOTFIG","HOTFIG","Senior Consultoria","Modelo financeiro","Modelo financeiro","Senior Consultoria","White Martins","HOTFIG","mercado de leasing medico"],
    }),use_container_width=True,hide_index=True)

# ===========================================================================
# PAGE 6: GLOSSARIO
# ===========================================================================
elif page == "📚  Glossario de Termos":
    st.title("Glossario de Termos Financeiros e Clinicos")
    st.caption("Definicoes completas de todos os termos. Os mesmos tooltips aparecem ao passar o mouse sobre ? nos indicadores.")
    busca = st.text_input("Buscar termo", placeholder="ex: break-even, EBITDA, arrendamento...")
    for term,(titulo,corpo,formula,cor) in GLOSS.items():
        if busca and busca.lower() not in term.lower() and busca.lower() not in titulo.lower(): continue
        with st.expander(f"**{term}** - {titulo}"):
            st.markdown(f'<div style="border-left:4px solid {cor};padding:0 0 0 14px;margin-bottom:10px">'
                        f'<p style="color:#374151;font-size:.92rem;line-height:1.7;margin-bottom:10px">{corpo}</p>'
                        f'<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:8px;'
                        f'padding:10px 14px;font-family:courier;font-size:.8rem;color:#1E40AF;border-left:3px solid #3B82F6">'
                        f'{formula}</div></div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div class="info-box">Passe o mouse sobre o <strong>?</strong> em qualquer card de indicador para ver a definicao, a formula e a fonte de referencia.</div>', unsafe_allow_html=True)
