import csv
import getpass
import os
import re
import smtplib
import ssl
import time
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

# ==================== CONFIGURAÇÃO ====================
SMTP_HOST = "smtp.locaweb.com.br"
SMTP_PORT = 587                      # 587 = STARTTLS | 465 = SSL direto
SMTP_USER = os.environ.get("SMTP_USER") or input("Seu e-mail Locaweb: ").strip()
SMTP_PASS = os.environ.get("SMTP_PASS", "")  # se vazia, é pedida na hora de enviar

REMETENTE = SMTP_USER
ASSUNTO = "Relatórios e boletos - {empresa}"
CORPO = """Olá, {empresa}!

Seguem em anexo os relatórios e boletos da sua empresa.

Qualquer dúvida, é só responder este e-mail.

Atenciosamente,
Seu Nome
Sua Empresa"""

BASE = Path(__file__).resolve().parent
ARQUIVO_LISTA = BASE / "destinatarios.csv"
PASTA_ANEXOS = BASE / "anexos"
ARQUIVO_LOG = BASE / f"log_envios_{datetime.now():%Y%m%d_%H%M%S}.csv"
PAUSA_ENTRE_ENVIOS = 5       # segundos; ajuda a evitar bloqueio por volume
# ======================================================


def ler_destinatarios():
    try:
        texto = ARQUIVO_LISTA.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:       # CSV salvo pelo Excel no Windows
        texto = ARQUIVO_LISTA.read_text(encoding="cp1252")
    separador = ";" if ";" in texto.splitlines()[0] else ","
    leitor = csv.DictReader(texto.splitlines(), delimiter=separador)
    if not {"empresa", "email"} <= set(leitor.fieldnames or []):
        raise SystemExit("A primeira linha do CSV precisa ter: empresa,email")
    return [l for l in leitor if l["empresa"] and l["email"]]


def pasta_da_empresa(empresa):
    """Nome da pasta: o nome da empresa sem caracteres que o Windows não aceita."""
    nome = re.sub(r'[<>:"/\\|?*]', "-", empresa)
    nome = re.sub(r"\s+", " ", nome).strip(" .")
    return PASTA_ANEXOS / nome


def pdfs_da_empresa(empresa):
    return sorted(
        p for p in pasta_da_empresa(empresa).iterdir()
        if p.is_file() and p.suffix.lower() == ".pdf"
    )


def montar_mensagem(linha):
    msg = EmailMessage()
    msg["From"] = REMETENTE
    msg["To"] = linha["email"].strip()
    msg["Subject"] = ASSUNTO.format(empresa=linha["empresa"])
    msg.set_content(CORPO.format(empresa=linha["empresa"]))

    for caminho in pdfs_da_empresa(linha["empresa"]):
        msg.add_attachment(
            caminho.read_bytes(),
            maintype="application",
            subtype="pdf",
            filename=caminho.name,
        )
    return msg


def main():
    linhas = ler_destinatarios()
    for l in linhas:                 # cria as pastas que ainda não existem
        pasta_da_empresa(l["empresa"]).mkdir(parents=True, exist_ok=True)

    soltos = [p.name for p in PASTA_ANEXOS.iterdir() if p.suffix.lower() == ".pdf"]
    if soltos:
        raise SystemExit(f"Há PDFs fora das pastas das empresas, mova antes: {soltos}")

    sem_pdf = sorted({l["empresa"] for l in linhas if not pdfs_da_empresa(l["empresa"])})
    linhas = [l for l in linhas if l["empresa"] not in sem_pdf]
    if sem_pdf:
        print(f"\n{len(sem_pdf)} empresa(s) SEM PDF (não receberão nada):")
        for empresa in sem_pdf:
            print(f"  - {empresa}")
    print(f"\n{len(linhas)} e-mails a enviar.")

    for l in linhas:
        nomes = ", ".join(p.name for p in pdfs_da_empresa(l["empresa"]))
        print(f"{l['empresa']} | {l['email']} <- {nomes}")

    if not linhas:
        print("Nada a enviar.")
        return

    resposta = input("\nConfira a lista acima. Digite ENVIAR para enviar de verdade: ")
    if resposta.strip().upper() != "ENVIAR":
        print("Nada foi enviado.")
        return

    senha = SMTP_PASS or getpass.getpass("Senha do e-mail (não aparece ao digitar): ")

    contexto = ssl.create_default_context()
    with open(ARQUIVO_LOG, "w", newline="", encoding="utf-8") as logf:
        log = csv.writer(logf)
        log.writerow(["data_hora", "empresa", "email", "anexos", "status", "erro"])

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=60) as servidor:
            servidor.starttls(context=contexto)
            servidor.login(SMTP_USER, senha)

            for linha in linhas:
                agora = datetime.now().isoformat(timespec="seconds")
                anexos = " | ".join(p.name for p in pdfs_da_empresa(linha["empresa"]))
                try:
                    servidor.send_message(montar_mensagem(linha))
                    log.writerow([agora, linha["empresa"], linha["email"],
                                  anexos, "ENVIADO", ""])
                    print(f"OK    {linha['email']}")
                except Exception as e:
                    log.writerow([agora, linha["empresa"], linha["email"],
                                  anexos, "ERRO", str(e)])
                    print(f"ERRO  {linha['email']}: {e}")
                logf.flush()

                time.sleep(PAUSA_ENTRE_ENVIOS)

    print(f"Concluído. Log salvo em {ARQUIVO_LOG}")


if __name__ == "__main__":
    main()
