"""Envio de teste: somente Marisa, Samaia, Karine e José do Carmo."""
import getpass
import smtplib
import ssl
import time
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path

SMTP_HOST = "email-ssl.com.br"
SMTP_PORT = 465
USUARIO = "rodrigomendes@asseit.com.br"
PASTA = Path(__file__).resolve().parent / "anexos" / "ASSEIT"

# (nome no e-mail, prefixo dos arquivos, destinatário)
LISTA = [
    ("Marisa", "MARISA", "marisatomasia@asseit.com.br"),
    ("Samaia", "SAMAIA", "samaianicolau@asseit.com.br"),
    ("Karine", "KARINE", "karinepacheco@asseit.com.br"),
    ("José do Carmo", "JOSE DO CARMO", "josedocarmo@asseit.com.br"),
]


def montar(nome, prefixo, email):
    msg = EmailMessage()
    msg["From"] = USUARIO
    msg["To"] = email
    msg["Subject"] = f"TESTE - Relatórios e boletos - {nome}"
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="asseit.com.br")
    msg.set_content(
        f"Olá, {nome}!\n\n"
        "Este é um e-mail de teste. Seguem em anexo o boleto e o detalhamento.\n\n"
        "Atenciosamente,\nRodrigo"
    )
    for tipo in ("boleto", "detalhamento"):
        arquivo = PASTA / f"{prefixo}_{tipo}.pdf"
        msg.add_attachment(arquivo.read_bytes(), maintype="application",
                           subtype="pdf", filename=arquivo.name)
    return msg


def main():
    # monta tudo antes: se faltar algum PDF, nada é enviado
    mensagens = [montar(*linha) for linha in LISTA]

    print(f"Remetente: {USUARIO}\n")
    for msg in mensagens:
        anexos = ", ".join(a.get_filename() for a in msg.iter_attachments())
        print(f"{msg['To']} <- {anexos}")

    if input("\nDigite ENVIAR para enviar de verdade: ").strip().upper() != "ENVIAR":
        print("Nada foi enviado.")
        return

    senha = getpass.getpass("Senha do e-mail (não aparece ao digitar): ")

    try:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=60,
                              context=ssl.create_default_context()) as servidor:
            servidor.login(USUARIO, senha)
            for msg in mensagens:
                try:
                    servidor.send_message(msg)
                    print(f"OK    {msg['To']}")
                except Exception as erro:
                    print(f"ERRO  {msg['To']}: {erro}")
                time.sleep(5)
    except (smtplib.SMTPException, OSError) as erro:
        print(f"\nFalha na conexão ou no login: {erro}")


if __name__ == "__main__":
    main()
