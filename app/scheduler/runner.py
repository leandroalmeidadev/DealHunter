import json
import logging
import signal
import time

from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from threading import Event

from app.config import (
    INTERVALO_COLETA_HORAS,
    INTERVALO_VERIFICACAO_SEGUNDOS,
    RETRY_COLETA_MINUTOS,
    PUBLICACAO_AUTOMATICA,
)
from app.database.connection import criar_tabelas
from app.scheduler.tasks import executar_coleta, publicar_proxima_oferta


BASE_DIR = Path(__file__).resolve().parents[2]
DIRETORIO_LOGS = BASE_DIR / "logs"

encerrar = Event()

HORA_INICIO = 7
HORA_FIM = 20


def dentro_horario():
    hora = datetime.now().hour
    return HORA_INICIO <= hora < HORA_FIM


def configurar_logs():
    DIRETORIO_LOGS.mkdir(parents=True, exist_ok=True)

    formato = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    arquivo = RotatingFileHandler(
        DIRETORIO_LOGS / "dealhunter.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    arquivo.setFormatter(formato)

    console = logging.StreamHandler()
    console.setFormatter(formato)

    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.addHandler(arquivo)
    logger.addHandler(console)


def registrar_encerramento(signum, frame):
    logging.info("Sinal de encerramento recebido.")
    encerrar.set()


def obter_fim_ultima_coleta():
    arquivo = BASE_DIR / "data" / "coleta_shopee.json"

    try:
        with arquivo.open("r", encoding="utf-8") as f:
            dados = json.load(f)

        if dados.get("coleta_completa") is not True:
            return None

        fim = dados.get("fim_coleta")

        if not fim:
            return None

        data = datetime.fromisoformat(fim)

        if data.tzinfo is not None:
            data = data.astimezone().replace(tzinfo=None)

        return data

    except (OSError, ValueError, TypeError):
        return None


def executar_agendador():
    configurar_logs()

    signal.signal(signal.SIGINT, registrar_encerramento)
    signal.signal(signal.SIGTERM, registrar_encerramento)

    logging.info("========== DEALHUNTER INICIADO ==========")
    logging.info("Horário de operação: 07:00 às 20:00.")

    criar_tabelas()

    ultima_coleta = obter_fim_ultima_coleta()

    if ultima_coleta is None:
        espera_coleta = 0
        logging.info("Coleta completa não encontrada. Coleta necessária.")
    else:
        decorrido = (datetime.now() - ultima_coleta).total_seconds()
        intervalo = INTERVALO_COLETA_HORAS * 3600
        espera_coleta = max(0, intervalo - decorrido)

    proxima_coleta = time.monotonic() + espera_coleta

    logging.info(
        "Publicação automática: %s",
        "ATIVADA" if PUBLICACAO_AUTOMATICA else "DESATIVADA"
    )

    horario_ativo = False

    while not encerrar.is_set():

        if not dentro_horario():
            if horario_ativo:
                logging.info(
                    "Horário encerrado. DealHunter em pausa até amanhã às 07:00."
                )
                horario_ativo = False

            encerrar.wait(INTERVALO_VERIFICACAO_SEGUNDOS)
            continue

        if not horario_ativo:
            logging.info("Janela de operação iniciada.")
            horario_ativo = True

        if time.monotonic() >= proxima_coleta:
            logging.info("Iniciando coleta Shopee.")

            try:
                sucesso = executar_coleta()

                if sucesso:
                    logging.info("Coleta concluída com sucesso.")
                    proxima_coleta = (
                        time.monotonic() + INTERVALO_COLETA_HORAS * 3600
                    )
                else:
                    logging.warning(
                        "Coleta incompleta. Nova tentativa em %s minutos.",
                        RETRY_COLETA_MINUTOS
                    )
                    proxima_coleta = (
                        time.monotonic() + RETRY_COLETA_MINUTOS * 60
                    )

            except Exception:
                logging.exception("Erro durante a coleta Shopee.")
                proxima_coleta = (
                    time.monotonic() + RETRY_COLETA_MINUTOS * 60
                )

        if (
            PUBLICACAO_AUTOMATICA
            and not encerrar.is_set()
            and dentro_horario()
        ):
            try:
                publicar_proxima_oferta(simulacao=False)
            except Exception:
                logging.exception("Erro durante a publicação.")

        encerrar.wait(INTERVALO_VERIFICACAO_SEGUNDOS)

    logging.info("DealHunter encerrado com segurança.")


if __name__ == "__main__":
    executar_agendador()