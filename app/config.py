import os
from dotenv import load_dotenv

load_dotenv()

# Agendamento
INTERVALO_COLETA_HORAS = int(os.getenv("INTERVALO_COLETA_HORAS", "6"))
INTERVALO_VERIFICACAO_SEGUNDOS = int(
    os.getenv("INTERVALO_VERIFICACAO_SEGUNDOS", "60")
)
RETRY_COLETA_MINUTOS = int(os.getenv("RETRY_COLETA_MINUTOS", "15"))

# Segurança
PUBLICACAO_AUTOMATICA = (
    os.getenv("PUBLICACAO_AUTOMATICA", "false").lower()
    in ("true", "1", "sim")
)

# Banco de dados
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./dealhunter.db"
)
