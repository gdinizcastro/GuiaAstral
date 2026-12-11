import os
import tempfile

# Configuração de teste: definida antes de importar a API
os.environ.setdefault("SEGREDO_WEBHOOK", "segredo-de-teste")
os.environ.setdefault("PASTA_DADOS", tempfile.mkdtemp(prefix="guiaastral-teste-"))
