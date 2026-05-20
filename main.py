"""
Sistema de Controle de Prazos com Alerta por E-mail
====================================================
Controla registros com prazo de 5 dias e envia alertas
automáticos quando o vencimento está próximo (≤ 1 dia).
"""

import sys
import time
import schedule
import threading
from datetime import datetime

from database import init_db
from registros import adicionar_registro, listar_registros, marcar_enviado
from alertas import verificar_e_alertar


def menu():
    print("\n" + "="*50)
    print("   CONTROLE DE PRAZOS - REGULADORA")
    print("="*50)
    print("  1. Adicionar novo registro")
    print("  2. Listar registros")
    print("  3. Marcar registro como 'Enviado'")
    print("  4. Verificar alertas agora (manual)")
    print("  0. Sair")
    print("="*50)
    return input("  Escolha uma opção: ").strip()


def loop_agendador():
    """Roda em background, verifica alertas a cada 1 hora."""
    schedule.every(1).hours.do(verificar_e_alertar)
    print("[AGENDADOR] Verificação automática ativada (a cada 1h)")
    while True:
        schedule.run_pending()
        time.sleep(60)


def main():
    init_db()

    # Inicia o agendador em background
    t = threading.Thread(target=loop_agendador, daemon=True)
    t.start()

    # Verifica alertas na inicialização
    verificar_e_alertar()

    while True:
        opcao = menu()

        if opcao == "1":
            numero = input("\n  Número do cadastro: ").strip()
            data_str = input("  Data de entrada (DD/MM/AAAA) [Enter = hoje]: ").strip()
            if not data_str:
                data_entrada = datetime.today().date()
            else:
                try:
                    data_entrada = datetime.strptime(data_str, "%d/%m/%Y").date()
                except ValueError:
                    print("  ❌ Formato de data inválido.")
                    continue
            adicionar_registro(numero, data_entrada)

        elif opcao == "2":
            listar_registros()

        elif opcao == "3":
            numero = input("\n  Número do cadastro a marcar como Enviado: ").strip()
            marcar_enviado(numero)

        elif opcao == "4":
            verificar_e_alertar()

        elif opcao == "0":
            print("\n  Encerrando sistema. Até logo!\n")
            sys.exit(0)

        else:
            print("  ⚠️  Opção inválida.")


if __name__ == "__main__":
    main()
