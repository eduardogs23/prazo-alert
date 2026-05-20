"""
registros.py — Operações de CRUD para os registros
"""

from datetime import date, timedelta
from database import get_conn


PRAZO_DIAS = 5


def adicionar_registro(numero: str, data_entrada: date):
    """Insere um novo registro calculando a data de vencimento."""
    data_vencimento = data_entrada + timedelta(days=PRAZO_DIAS)
    try:
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO registros (numero, data_entrada, data_vencimento, status, alerta_enviado)
                VALUES (?, ?, ?, 'Pendente', 0)
                """,
                (numero, data_entrada.isoformat(), data_vencimento.isoformat())
            )
            conn.commit()
        print(f"\n  ✅ Registro {numero} adicionado.")
        print(f"     Entrada  : {data_entrada.strftime('%d/%m/%Y')}")
        print(f"     Vencimento: {data_vencimento.strftime('%d/%m/%Y')}")
    except Exception as e:
        if "UNIQUE constraint failed" in str(e):
            print(f"\n  ❌ Já existe um registro com o número '{numero}'.")
        else:
            print(f"\n  ❌ Erro ao adicionar: {e}")


def listar_registros():
    """Lista todos os registros formatados no terminal."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT numero, data_entrada, data_vencimento, status, alerta_enviado FROM registros ORDER BY data_vencimento"
        ).fetchall()

    if not rows:
        print("\n  (nenhum registro cadastrado)")
        return

    hoje = date.today()
    print("\n" + "-"*75)
    print(f"  {'Nº CADASTRO':<15} {'ENTRADA':<12} {'VENCIMENTO':<12} {'STATUS':<10} {'ALERTA':<8} RESTANTE")
    print("-"*75)

    for r in rows:
        numero, entrada, vencimento, status, alerta = r
        venc_date = date.fromisoformat(vencimento)
        restante = (venc_date - hoje).days

        if restante < 0:
            restante_str = f"VENCIDO ({abs(restante)}d)"
        elif restante == 0:
            restante_str = "VENCE HOJE"
        else:
            restante_str = f"{restante} dia(s)"

        alerta_str = "✅ Sim" if alerta else "—"
        entrada_fmt = date.fromisoformat(entrada).strftime("%d/%m/%Y")
        venc_fmt = venc_date.strftime("%d/%m/%Y")

        print(f"  {numero:<15} {entrada_fmt:<12} {venc_fmt:<12} {status:<10} {alerta_str:<8} {restante_str}")

    print("-"*75)
    print(f"  Total: {len(rows)} registro(s)\n")


def marcar_enviado(numero: str):
    """Atualiza o status de um registro para 'Enviado'."""
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE registros SET status = 'Enviado' WHERE numero = ?",
            (numero,)
        )
        conn.commit()

    if cur.rowcount:
        print(f"\n  ✅ Registro {numero} marcado como 'Enviado'.")
    else:
        print(f"\n  ❌ Registro '{numero}' não encontrado.")


def get_pendentes_proximos_vencimento():
    """
    Retorna registros Pendentes com vencimento em ≤ 1 dia
    e que ainda não receberam alerta.
    """
    hoje = date.today()
    limite = hoje + timedelta(days=1)

    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, numero, data_entrada, data_vencimento
            FROM registros
            WHERE status = 'Pendente'
              AND alerta_enviado = 0
              AND date(data_vencimento) <= ?
            """,
            (limite.isoformat(),)
        ).fetchall()
    return rows


def marcar_alerta_enviado(registro_id: int):
    """Seta a flag alerta_enviado = 1 para evitar duplicatas."""
    with get_conn() as conn:
        conn.execute(
            "UPDATE registros SET alerta_enviado = 1 WHERE id = ?",
            (registro_id,)
        )
        conn.commit()
