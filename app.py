"""
app.py — Backend Flask para o Sistema de Controle de Prazos
"""

from flask import Flask, render_template, request, jsonify
from datetime import date, datetime, timedelta
import sqlite3
import os
import threading
import time
import schedule
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

DB_PATH = os.path.join(os.path.dirname(__file__), "prazos.db")
PRAZO_DIAS = 5

EMAIL_REMETENTE    = os.getenv("EMAIL_REMETENTE", "")
EMAIL_SENHA        = os.getenv("EMAIL_SENHA", "")
EMAIL_DESTINATARIO = os.getenv("EMAIL_DESTINATARIO", "")
SMTP_HOST          = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT          = int(os.getenv("SMTP_PORT", "587"))


# ── Banco de dados ────────────────────────────────────────────────────────────

def get_conn():
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS registros (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                numero          TEXT    NOT NULL UNIQUE,
                data_entrada    TEXT    NOT NULL,
                data_vencimento TEXT    NOT NULL,
                status          TEXT    NOT NULL DEFAULT 'Pendente',
                alerta_enviado  INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.commit()


# ── Lógica de negócio ─────────────────────────────────────────────────────────

def calcular_restante(vencimento_str):
    venc  = date.fromisoformat(vencimento_str)
    hoje  = date.today()
    delta = (venc - hoje).days
    if delta < 0:
        return f"VENCIDO há {abs(delta)}d", "vencido"
    elif delta == 0:
        return "VENCE HOJE", "hoje"
    elif delta <= 1:
        return f"{delta} dia", "urgente"
    else:
        return f"{delta} dias", "ok"

def get_todos_registros():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, numero, data_entrada, data_vencimento, status, alerta_enviado FROM registros ORDER BY data_vencimento"
        ).fetchall()
    result = []
    for r in rows:
        rid, numero, entrada, vencimento, status, alerta = r
        restante_str, urgencia = calcular_restante(vencimento)
        result.append({
            "id": rid,
            "numero": numero,
            "data_entrada": date.fromisoformat(entrada).strftime("%d/%m/%Y"),
            "data_vencimento": date.fromisoformat(vencimento).strftime("%d/%m/%Y"),
            "status": status,
            "alerta_enviado": bool(alerta),
            "restante": restante_str,
            "urgencia": urgencia,
        })
    return result

def get_stats():
    registros = get_todos_registros()
    total     = len(registros)
    pendentes = sum(1 for r in registros if r["status"] == "Pendente")
    enviados  = sum(1 for r in registros if r["status"] == "Enviado")
    vencendo  = sum(1 for r in registros if r["urgencia"] in ("urgente", "hoje", "vencido") and r["status"] == "Pendente")
    return {"total": total, "pendentes": pendentes, "enviados": enviados, "vencendo": vencendo}


# ── E-mail ────────────────────────────────────────────────────────────────────

def enviar_email(numero, data_entrada, data_vencimento):
    if not EMAIL_REMETENTE or not EMAIL_SENHA or not EMAIL_DESTINATARIO:
        return False, "Credenciais não configuradas no .env"
    try:
        entrada_fmt  = date.fromisoformat(data_entrada).strftime("%d/%m/%Y")
        venc_fmt     = date.fromisoformat(data_vencimento).strftime("%d/%m/%Y")
        restante_str, _ = calcular_restante(data_vencimento)
        agora        = datetime.now().strftime("%d/%m/%Y %H:%M")

        corpo_html = f"""
        <html><body style="font-family:Arial,sans-serif;color:#333;">
          <div style="border-left:5px solid #e53935;padding:16px 20px;background:#fff3f3;">
            <h2 style="color:#e53935;margin:0 0 8px;">⚠️ ALERTA DE PRAZO</h2>
            <p style="margin:0;font-size:14px;">Verificação em {agora}</p>
          </div>
          <table style="border-collapse:collapse;width:100%;max-width:480px;margin-top:16px;">
            <tr style="background:#f5f5f5;">
              <td style="padding:10px 14px;font-weight:bold;border:1px solid #ddd;">Número do Cadastro</td>
              <td style="padding:10px 14px;border:1px solid #ddd;"><strong>{numero}</strong></td>
            </tr>
            <tr>
              <td style="padding:10px 14px;font-weight:bold;border:1px solid #ddd;">Data de Entrada</td>
              <td style="padding:10px 14px;border:1px solid #ddd;">{entrada_fmt}</td>
            </tr>
            <tr style="background:#f5f5f5;">
              <td style="padding:10px 14px;font-weight:bold;border:1px solid #ddd;">Data de Vencimento</td>
              <td style="padding:10px 14px;border:1px solid #ddd;">{venc_fmt}</td>
            </tr>
            <tr>
              <td style="padding:10px 14px;font-weight:bold;border:1px solid #ddd;color:#e53935;">Tempo Restante</td>
              <td style="padding:10px 14px;border:1px solid #ddd;color:#e53935;"><strong>{restante_str}</strong></td>
            </tr>
          </table>
        </body></html>"""

        msg = MIMEMultipart("alternative")
        msg["Subject"] = "ALERTA - Prazo próximo de vencimento"
        msg["From"]    = EMAIL_REMETENTE
        msg["To"]      = EMAIL_DESTINATARIO
        msg.attach(MIMEText(corpo_html, "html"))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo(); server.starttls()
            server.login(EMAIL_REMETENTE, EMAIL_SENHA)
            server.sendmail(EMAIL_REMETENTE, EMAIL_DESTINATARIO, msg.as_string())
        return True, "E-mail enviado com sucesso"
    except Exception as e:
        return False, str(e)

def verificar_e_alertar():
    hoje   = date.today()
    limite = hoje + timedelta(days=1)
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT id, numero, data_entrada, data_vencimento FROM registros
            WHERE status = 'Pendente' AND alerta_enviado = 0
              AND date(data_vencimento) <= ?
        """, (limite.isoformat(),)).fetchall()
        for rid, numero, entrada, venc in rows:
            ok, _ = enviar_email(numero, entrada, venc)
            if ok:
                conn.execute("UPDATE registros SET alerta_enviado = 1 WHERE id = ?", (rid,))
        conn.commit()


# ── Rotas Flask ───────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/registros")
def api_registros():
    return jsonify(get_todos_registros())

@app.route("/api/stats")
def api_stats():
    return jsonify(get_stats())

@app.route("/api/adicionar", methods=["POST"])
def api_adicionar():
    data   = request.json
    numero = data.get("numero", "").strip()
    data_entrada_str = data.get("data_entrada", "").strip()

    if not numero:
        return jsonify({"ok": False, "msg": "Número do cadastro é obrigatório."})

    if data_entrada_str:
        try:
            data_entrada = datetime.strptime(data_entrada_str, "%Y-%m-%d").date()
        except ValueError:
            return jsonify({"ok": False, "msg": "Formato de data inválido."})
    else:
        data_entrada = date.today()

    data_vencimento = data_entrada + timedelta(days=PRAZO_DIAS)

    try:
        with get_conn() as conn:
            conn.execute(
                "INSERT INTO registros (numero, data_entrada, data_vencimento, status, alerta_enviado) VALUES (?, ?, ?, 'Pendente', 0)",
                (numero, data_entrada.isoformat(), data_vencimento.isoformat())
            )
            conn.commit()
        return jsonify({"ok": True, "msg": f"Registro {numero} adicionado com sucesso!"})
    except Exception as e:
        if "UNIQUE" in str(e):
            return jsonify({"ok": False, "msg": f"Já existe um registro com o número '{numero}'."})
        return jsonify({"ok": False, "msg": str(e)})

@app.route("/api/marcar_enviado", methods=["POST"])
def api_marcar_enviado():
    data   = request.json
    reg_id = data.get("id")
    with get_conn() as conn:
        cur = conn.execute("UPDATE registros SET status = 'Enviado' WHERE id = ?", (reg_id,))
        conn.commit()
    if cur.rowcount:
        return jsonify({"ok": True, "msg": "Registro marcado como Enviado."})
    return jsonify({"ok": False, "msg": "Registro não encontrado."})

@app.route("/api/deletar", methods=["POST"])
def api_deletar():
    data   = request.json
    reg_id = data.get("id")
    with get_conn() as conn:
        conn.execute("DELETE FROM registros WHERE id = ?", (reg_id,))
        conn.commit()
    return jsonify({"ok": True, "msg": "Registro excluído."})

@app.route("/api/verificar_alertas", methods=["POST"])
def api_verificar_alertas():
    verificar_e_alertar()
    return jsonify({"ok": True, "msg": "Verificação de alertas concluída."})


# ── Agendador em background ───────────────────────────────────────────────────

def loop_agendador():
    schedule.every(1).hours.do(verificar_e_alertar)
    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    init_db()
    t = threading.Thread(target=loop_agendador, daemon=True)
    t.start()
    verificar_e_alertar()
    app.run(debug=True, port=5000)
