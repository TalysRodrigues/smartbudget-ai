# 🧠 SmartBudget AI

Assistente financeiro conversacional que ajuda a planejar compras de forma consciente. Em vez de só registrar gastos como um app tradicional, ele atua *antes* da compra: você conversa contando o que quer comprar e quanto tem disponível, e ele monta a lista, estima custos, prioriza o essencial quando o orçamento aperta e sugere formas de economizar — tudo em tempo real, num painel financeiro ao lado do chat.

## ⚠️ Como acessar (leia antes de tudo)

> ### 👉 **[Abrir o SmartBudget AI](https://smartbudget-ai-ezoup8aconycc3tingz43s.streamlit.app/)**

O app **não roda a partir deste repositório do GitHub** — aqui só fica o código-fonte. Para usar de verdade, é necessário abrir o link acima, que aponta para o deploy ativo no **Streamlit Community Cloud**.

Essa decisão de arquitetura foi intencional: o app precisa ficar **disponível 24/7**, sem depender do meu computador ligado ou de uma sessão de notebook (como seria o caso rodando localmente ou via Google Colab). Hospedar no Streamlit Cloud garante que qualquer avaliador consiga abrir e testar a qualquer momento, de qualquer lugar, sem precisar instalar nada.

## 💬 Como usar

1. Abra o [link do app](https://smartbudget-ai-ezoup8aconycc3tingz43s.streamlit.app/)
2. No chat, descreva o que você quer comprar (ex: *"quero planejar a compra do mercado do mês, tenho uns R$400"*)
3. Responda às perguntas do assistente (orçamento, itens, prioridades)
4. Acompanhe o painel financeiro do lado direito, atualizado em tempo real
5. Clique em **"💾 Salvar planejamento"** para guardar o resultado

## 🛠️ Stack

| Camada | Tecnologia |
|---|---|
| Interface | [Streamlit](https://streamlit.io) |
| IA / LLM | [Google Gemini API](https://ai.google.dev) |
| Persistência | SQLite |
| Hospedagem | Streamlit Community Cloud |
| Linguagem | Python |

## 📁 Estrutura do repositório

```
├── streamlit_app.py     # aplicação principal (interface + lógica do agente)
├── requirements.txt      # dependências do projeto
└── README.md
```

## 🎯 Sobre o projeto

Projeto desenvolvido como parte de um bootcamp da [DIO](https://www.dio.me/), com foco em planejamento inteligente de compras e educação financeira usando IA Generativa.
