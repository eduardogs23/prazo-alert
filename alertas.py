"""
alertas.py — Verificação de prazos e envio de e-mail via SMTP
"""

import smtplib
import os
from datetime import date, datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv
from registros import get_pendentes_proximos_vencimento, marcar_alerta_enviado

load_dotenv()

EMAIL_REMETENTE  = os.getenv("EMAIL_REMETENTE", "")
EMAIL_SENHA      = os.getenv("EMAIL_SENHA", "")
EMAIL_DESTINATARIO = os.getenv("EMAIL_DESTINATARIO", "")
SMTP_HOST        = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT        = int(os.getenv("SMTP_PORT", "587"))


def _calcular_restante(vencimento_str: str) -> str:
    """Retorna string legível com o tempo restante."""
    venc = date.fromisoformat(vencimento_str)
    hoje = date.today()
    delta = (venc - hoje).days

    if delta < 0:
        return f"VENCIDO há {abs(delta)} dia(s)"
    elif delta == 0:
        return "vence HOJE"
    else:
        return f"{delta} dia(s)"


def _montar_email(numero: str, data_entrada: str, data_vencimento: str) -> MIMEMultipart:
    """Monta a mensagem de e-mail formatada."""
    entrada_fmt   = date.fromisoformat(data_entrada).strftime("%d/%m/%Y")
    venc_fmt      = date.fromisoformat(data_vencimento).strftime("%d/%m/%Y")
    restante      = _calcular_restante(data_vencimento)
    agora         = datetime.now().strftime("%d/%m/%Y %H:%M")

    assunto = "ALERTA - Prazo próximo de vencimento"

    corpo_html = f"""
    <html><body style="font-family: Arial, sans-serif; color: #333;">
      <div style="border-left: 5px solid #e53935; padding: 16px 20px; background:#fff3f3; margin-bottom:16px;">
        <h2 style="color:#e53935; margin:0 0 8px;">⚠️ ALERTA DE PRAZO</h2>
        <p style="margin:0; font-size:14px;">Verificação automática em {agora}</p>
      </div>

      <table style="border-collapse:collapse; width:100%; max-width:480px;">
        <tr style="background:#f5f5f5;">
          <td style="padding:10px 14px; font-weight:bold; border:1px solid #ddd; width:50%;">Número do Cadastro</td>
          <td style="padding:10px 14px; border:1px solid #ddd;"><strong>{numero}</strong></td>
        </tr>
        <tr>
          <td style="padding:10px 14px; font-weight:bold; border:1px solid #ddd;">Data de Entrada</td>
          <td style="padding:10px 14px; border:1px solid #ddd;">{entrada_fmt}</td>
        </tr>
        <tr style="background:#f5f5f5;">
          <td style="padding:10px 14px; font-weight:bold; border:1px solid #ddd;">Data de Vencimento</td>
          <td style="padding:10px 14px; border:1px solid #ddd;">{venc_fmt}</td>
        </tr>
        <tr>
          <td style="padding:10px 14px; font-weight:bold; border:1px solid #ddd; color:#e53935;">Tempo Restante</td>
          <td style="padding:10px 14px; border:1px solid #ddd; color:#e53935;"><strong>{restante}</strong></td>
        </tr>
      </table>

      <p style="margin-top:20px; font-size:13px; color:#777;">
        Por favor, providencie o envio da ficha à reguladora o quanto antes.<br>
        Este é um aviso automático — não responda a este e-mail.
      </p>
    </body></html>
    """

    corpo_texto = (
        f"ALERTA DE PRAZO\n"
        f"Verificação em: {agora}\n\n"
        f"Número do Cadastro : {numero}\n"
        f"Data de Entrada    : {entrada_fmt}\n"
        f"Data de Vencimento : {venc_fmt}\n"
        f"Tempo Restante     : {restante}\n\n"
        "Providencie o envio da ficha à reguladora.\n"
    )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = assunto
    msg["From"]    = EMAIL_REMETENTE
    msg["To"]      = EMAIL_DESTINATARIO
    msg.attach(MIMEText(corpo_texto, "plain"))
    msg.attach(MIMEText(corpo_html,  "html"))
    return msg


def _enviar_email(msg: MIMEMultipart) -> bool:
    """Conecta ao SMTP e envia o e-mail. Retorna True se bem-sucedido."""
    if not EMAIL_REMETENTE or not EMAIL_SENHA or not EMAIL_DESTINATARIO:
        print("[EMAIL] ⚠️  Credenciais não configuradas no .env — e-mail NÃO enviado.")
        return False

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(EMAIL_REMETENTE, EMAIL_SENHA)
            server.sendmail(EMAIL_REMETENTE, EMAIL_DESTINATARIO, msg.as_string())
        return True
    except smtplib.SMTPAuthenticationError:
        print("[EMAIL] ❌ Falha de autenticação. Verifique e-mail/senha no .env")
    except smtplib.SMTPException as e:
        print(f"[EMAIL] ❌ Erro SMTP: {e}")
    except Exception as e:
        print(f"[EMAIL] ❌ Erro inesperado: {e}")
    return False


def verificar_e_alertar():
    """
    Ponto de entrada principal.
    Verifica registros próximos do vencimento e dispara alertas.
    """
    agora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    print(f"\n[ALERTA] Verificando prazos em {agora}...")

    pendentes = get_pendentes_proximos_vencimento()

    if not pendentes:
        print("[ALERTA] Nenhum registro requer alerta no momento.")
        return

    print(f"[ALERTA] {len(pendentes)} registro(s) próximo(s) do vencimento.")

    for reg_id, numero, data_entrada, data_vencimento in pendentes:
        print(f"[ALERTA] → Processando cadastro #{numero} (vence {data_vencimento})...")
        msg = _montar_email(numero, data_entrada, data_vencimento)
        ok  = _enviar_email(msg)
        if ok:
            marcar_alerta_enviado(reg_id)
            print(f"[ALERTA] ✅ E-mail enviado para {EMAIL_DESTINATARIO}")
        else:
            print(f"[ALERTA] ⚠️  Alerta NÃO foi marcado como enviado (falha no e-mail).")
