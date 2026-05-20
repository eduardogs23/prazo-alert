# 📋 Sistema de Controle de Prazos com Alerta por E-mail

Controla registros com prazo de **5 dias** para envio de ficha à reguladora  
e dispara alertas automáticos por e-mail quando o vencimento está próximo (≤ 1 dia).

---

## 📁 Estrutura dos arquivos

```
prazo_alert/
├── main.py            # Menu interativo + agendador em background
├── database.py        # Inicialização e conexão SQLite
├── registros.py       # CRUD (adicionar, listar, marcar enviado)
├── alertas.py         # Verificação de prazos + envio de e-mail
├── requirements.txt   # Dependências Python
├── .env.example       # Template de configuração (renomeie para .env)
└── prazos.db          # Banco SQLite (criado automaticamente)
```

---

## ⚙️ Instalação

```bash
# 1. Clone ou copie os arquivos para uma pasta local
cd prazo_alert

# 2. Crie e ative um ambiente virtual (recomendado)
python -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Configure o e-mail
cp .env.example .env
# Edite o .env com seu editor favorito e preencha as credenciais
```

---

## 🔑 Configurando o Gmail (App Password)

O Gmail exige **App Password** quando a autenticação em 2 fatores está ativa:

1. Acesse: https://myaccount.google.com/apppasswords  
2. Selecione **"Outro (nome personalizado)"** → dê um nome (ex: "Prazo Alert")  
3. Copie a senha de 16 caracteres gerada  
4. Cole em `EMAIL_SENHA` no arquivo `.env`

---

## ▶️ Execução

```bash
python main.py
```

O sistema:
- Inicializa o banco SQLite (`prazos.db`)
- Verifica alertas imediatamente ao iniciar
- Agenda verificação automática **a cada 1 hora** em background
- Exibe o menu interativo

---

## 💻 Exemplo de uso no terminal

```
==================================================
   CONTROLE DE PRAZOS - REGULADORA
==================================================
  1. Adicionar novo registro
  2. Listar registros
  3. Marcar registro como 'Enviado'
  4. Verificar alertas agora (manual)
  0. Sair
==================================================
  Escolha uma opção: 1

  Número do cadastro: 2024-001
  Data de entrada (DD/MM/AAAA) [Enter = hoje]: 

  ✅ Registro 2024-001 adicionado.
     Entrada  : 06/05/2026
     Vencimento: 11/05/2026
```

```
  Escolha uma opção: 2

---------------------------------------------------------------------------
  Nº CADASTRO     ENTRADA      VENCIMENTO   STATUS     ALERTA   RESTANTE
---------------------------------------------------------------------------
  2024-001        06/05/2026   11/05/2026   Pendente   —        5 dia(s)
  2024-002        05/05/2026   10/05/2026   Pendente   ✅ Sim   4 dia(s)
  2024-003        02/05/2026   07/05/2026   Pendente   —        VENCE HOJE
---------------------------------------------------------------------------
  Total: 3 registro(s)
```

```
[ALERTA] Verificando prazos em 06/05/2026 14:00:00...
[ALERTA] 1 registro(s) próximo(s) do vencimento.
[ALERTA] → Processando cadastro #2024-003 (vence 2026-05-07)...
[ALERTA] ✅ E-mail enviado para destinatario@exemplo.com
```

---

## 📧 Modelo do e-mail enviado

**Assunto:** `ALERTA - Prazo próximo de vencimento`

| Campo             | Valor              |
|-------------------|--------------------|
| Número do Cadastro | 2024-003          |
| Data de Entrada   | 02/05/2026         |
| Data de Vencimento| 07/05/2026         |
| Tempo Restante    | **VENCE HOJE**     |

---

## 🔄 Regras de negócio

| Regra | Comportamento |
|-------|---------------|
| Prazo padrão | Data de entrada + 5 dias |
| Disparo de alerta | Vencimento ≤ 1 dia E status = Pendente |
| Anti-duplicata | Flag `alerta_enviado` — não reenvia para o mesmo registro |
| Registros Enviados | Completamente ignorados pelo verificador |
| Frequência | A cada 1 hora (automático) + manual pelo menu |

---

## 🛠️ Tecnologias utilizadas

- **Python 3.9+**
- **SQLite** — banco de dados local (zero configuração)
- **smtplib** — envio de e-mail (biblioteca padrão Python)
- **schedule** — agendador de tarefas leve
- **python-dotenv** — gerenciamento de variáveis de ambiente
- **threading** — agendador em background sem bloquear o menu
