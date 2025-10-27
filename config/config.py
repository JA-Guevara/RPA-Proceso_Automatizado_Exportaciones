import os
from dotenv import load_dotenv

load_dotenv()

class EnvConfig:
    
    # SharePoint Auth
    EXP_SP_TENANT_ID = os.getenv("EXP_SP_TENANT_ID")
    EXP_SP_CLIENT_ID = os.getenv("EXP_SP_CLIENT_ID")
    EXP_SP_CLIENT_SECRET = os.getenv("EXP_SP_CLIENT_SECRET")
    EXP_SP_RESOURCE = os.getenv("EXP_SP_RESOURCE")
    EXP_SP_SCOPE = os.getenv("EXP_SP_SCOPE")

    # SharePoint endpoints
    EXP_SP_SITE_URL = os.getenv("EXP_SP_SITE_URL")  
    EXP_SP_LIST1_ENDPOINT = os.getenv("EXP_SP_LIST1_ENDPOINT")
    EXP_SP_LIST2_ENDPOINT = os.getenv("EXP_SP_LIST2_ENDPOINT")

    # SQL Server
    EXP_DB_SERVER = os.getenv("EXP_DB_SERVER")
    EXP_DB_NAME = os.getenv("EXP_DB_NAME")
    EXP_DB_USER = os.getenv("EXP_DB_USER")
    EXP_DB_PASSWORD = os.getenv("EXP_DB_PASSWORD")

    # Bots configuration
    EXP_BOTS_LISTA1 = os.getenv("EXP_BOTS_LISTA1")
    EXP_BOTS_LISTA2 = os.getenv("EXP_BOTS_LISTA2")

    EXP_MAXIMO_POR_BOT = os.getenv("EXP_MAXIMO_POR_BOT")
    EXP_MINIMO_POR_BOT = os.getenv("EXP_MINIMO_POR_BOT")
    EXP_MAXIMO_ASIGNACION = os.getenv("EXP_MAXIMO_ASIGNACION")
    EXP_MAXIMO_ASIGNACION_FALLBACK = os.getenv("EXP_MAXIMO_ASIGNACION_FALLBACK")
    EXP_MAX_FALLBACK_POR_BOT = os.getenv("EXP_MAX_FALLBACK_POR_BOT")
    

    EXP_BOT_VISTA = os.getenv("EXP_BOT_VISTA")
    BOT_TABLA_MIGRACION = os.getenv("BOT_TABLA_MIGRACION")