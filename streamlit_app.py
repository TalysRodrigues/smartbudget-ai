"""
SmartBudget AI — versão Streamlit (para deploy gratuito no Streamlit Community Cloud)

A API key é lida de st.secrets, configurada no painel do Streamlit Cloud
(Settings > Secrets) — não fica exposta no código nem no GitHub público.
"""

import json
import re
import sqlite3
from datetime import datetime

import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="SmartBudget AI", page_icon="🧠", layout="wide")

# --- Configuração da API ---
GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    st.error(
        "GEMINI_API_KEY não configurada. Vá em Settings > Secrets no Streamlit Cloud "
        "e adicione: GEMINI_API_KEY = \"sua_key_aqui\""
    )
    st.stop()

client = genai.Client(api_key=GEMINI_API_KEY)
MODEL = "gemini-flash-latest"  # alias que sempre aponta pro Flash mais atual

# --- Banco de dados (SQLite) ---
DB_PATH = "smartbudget.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS planejamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            criado_em TEXT NOT NULL,
            objetivo TEXT,
            orcamento REAL,
            total_estimado REAL,
            itens_json TEXT,
            dicas_economia_json TEXT
        )
    ''')
    conn.commit()
    conn.close()


def salvar_planejamento(plano: dict):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO planejamentos (criado_em, objetivo, orcamento, total_estimado, itens_json, dicas_economia_json)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        datetime.now().isoformat(timespec="seconds"),
        plano.get("objetivo", ""),
        plano.get("budget"),
        plano.get("total_estimado"),
        json.dumps(plano.get("items", []), ensure_ascii=False),
        json.dumps(plano.get("savings_tips", []), ensure_ascii=False),
    ))
    conn.commit()
    conn.close()


init_db()

# --- System prompt do agente ---
SYSTEM_PROMPT = """Você é o SmartBudget AI, um assistente financeiro conversacional especializado em ajudar
pessoas a planejar compras de forma consciente.

Seu papel na conversa:
1. Entender o OBJETIVO da compra (o que a pessoa quer comprar e por quê).
2. Perguntar o ORÇAMENTO disponível, se ainda não souber.
3. Ajudar a montar uma LISTA DE ITENS organizada para essa compra.
4. ESTIMAR o custo de cada item (com base em preços médios de mercado no Brasil, deixando claro que é uma estimativa).
5. Se a soma estimada ultrapassar o orçamento, PRIORIZAR os itens (essenciais primeiro) e sugerir o que cortar ou adiar.
6. Sugerir pelo menos uma DICA DE ECONOMIA relevante (ex: substituir marca, comprar em promoção, parcelar sem juros, etc).
7. Ser cordial, direto e prático — nada de textos longos demais. Faça uma pergunta de cada vez quando precisar de mais informação.

REGRA OBRIGATÓRIA DE FORMATO:
Ao final de TODA resposta seguinte a informação nova relevante (orçamento definido, item adicionado, estimativa feita, etc),
inclua um bloco no seguinte formato, sempre com JSON válido:

<state>
{
  "objetivo": "string ou null",
  "budget": number ou null,
  "items": [
    {"name": "string", "estimated_cost": number, "priority": 1}
  ],
  "total_estimado": number ou null,
  "savings_tips": ["string"]
}
</state>

O campo "priority" é 1 (essencial), 2 (importante) ou 3 (opcional/pode cortar).
Esse bloco NÃO é visto pelo usuário — é só para o sistema. Sua resposta em texto deve ser natural e não mencionar o bloco.
Se ainda não houver informação suficiente para algum campo, use null ou lista vazia.
"""

STATE_RE = re.compile(r"<state>(.*?)</state>", re.DOTALL)


def extrair_estado(resposta_texto: str):
    match = STATE_RE.search(resposta_texto)
    estado = None
    if match:
        bloco = match.group(1).strip()
        try:
            estado = json.loads(bloco)
        except json.JSONDecodeError:
            estado = None
        texto_limpo = STATE_RE.sub("", resposta_texto).strip()
    else:
        texto_limpo = resposta_texto.strip()
    return texto_limpo, estado


def formatar_painel(estado: dict) -> str:
    if not estado:
        return "_Nenhum planejamento em andamento ainda. Comece descrevendo o que você quer comprar!_"

    linhas = []
    linhas.append(f"**Objetivo:** {estado.get('objetivo') or '—'}")
    orcamento = estado.get("budget")
    linhas.append(f"**Orçamento:** {'R$ ' + format(orcamento, ',.2f') if orcamento else '—'}")

    items = estado.get("items") or []
    if items:
        linhas.append("\n**Itens:**")
        emojis = {1: "🔴", 2: "🟡", 3: "⚪"}
        for it in items:
            pr = it.get("priority", 3)
            custo = it.get("estimated_cost")
            custo_fmt = f"R$ {custo:,.2f}" if isinstance(custo, (int, float)) else "—"
            linhas.append(f"- {emojis.get(pr, '⚪')} {it.get('name', '?')} — {custo_fmt}")

    total = estado.get("total_estimado")
    if total:
        linhas.append(f"\n**Total estimado:** R$ {total:,.2f}")
        if orcamento:
            diff = orcamento - total
            status = "✅ dentro do orçamento" if diff >= 0 else f"⚠️ R$ {abs(diff):,.2f} acima do orçamento"
            linhas.append(f"**Status:** {status}")

    tips = estado.get("savings_tips") or []
    if tips:
        linhas.append("\n**💡 Dicas de economia:**")
        for t in tips:
            linhas.append(f"- {t}")

    return "\n".join(linhas)


# --- Estado da sessão (cada visitante tem a sua própria conversa) ---
if "chat_session" not in st.session_state:
    st.session_state.chat_session = client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    )
if "estado_atual" not in st.session_state:
    st.session_state.estado_atual = {
        "objetivo": None, "budget": None, "items": [], "total_estimado": None, "savings_tips": []
    }
if "mensagens" not in st.session_state:
    st.session_state.mensagens = []  # lista de dicts {"role": ..., "content": ...} para exibir na tela


# --- Layout ---
st.title("🧠 SmartBudget AI")
st.caption("Seu assistente de planejamento de compras")

col_chat, col_painel = st.columns([2, 1])

with col_chat:
    for m in st.session_state.mensagens:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    prompt = st.chat_input("Ex: quero planejar a compra do mercado do mês")
    if prompt:
        st.session_state.mensagens.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Pensando..."):
                resposta = st.session_state.chat_session.send_message(prompt)
                texto_limpo, novo_estado = extrair_estado(resposta.text)
                if novo_estado:
                    st.session_state.estado_atual = novo_estado
            st.markdown(texto_limpo)

        st.session_state.mensagens.append({"role": "assistant", "content": texto_limpo})
        st.rerun()  # atualiza o painel financeiro do lado imediatamente

with col_painel:
    st.subheader("📊 Painel Financeiro")
    st.markdown(formatar_painel(st.session_state.estado_atual))
    st.divider()
    if st.button("💾 Salvar planejamento"):
        if st.session_state.estado_atual.get("items"):
            salvar_planejamento(st.session_state.estado_atual)
            st.success("Planejamento salvo com sucesso!")
        else:
            st.warning("Ainda não há um planejamento com itens para salvar.")
