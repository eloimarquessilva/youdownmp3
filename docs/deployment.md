# Implantação e execução

## Preparar o ambiente

1. Clone o repositório e instale um interpretador compatível com Python 3.11 ou superior.
2. Crie um virtualenv (`python -m venv .venv`) e ative-o (`.\.venv\Scripts\activate` no Windows, `source .venv/bin/activate` no Linux/Mac).
3. Instale as dependências principais para desenvolvimento e Windows com `pip install -r requirements.txt`. Para servidores Linux ou production stack, rode `pip install -r requirements-prod-linux.txt` (que já inclui o `gunicorn` extra).
4. Copie `.env.example` para `.env` e ajuste os valores (especialmente `SECRET_KEY`, `STORAGE_ROOT` e limites de job) antes de iniciar o serviço.

## Execução local para testes

- Windows (Laragon/Waitress): use `./start_waitress.ps1` ou execute
  `waitress-serve --host 127.0.0.1 --port 5005 run:app`.
- Desenvolvimento rápido: `python run.py` (usa o servidor Flask embutido; não para produção).

## Deploy em produção

1. Garanta que `ffmpeg` e `yt-dlp` estejam disponíveis no `PATH` da conta que rodará o serviço.
2. Ajuste o `WorkingDirectory`/`Environment` na unidade de serviço (ex.: `/var/www/youdownmp3`), conforme o template `deploy/linux/gunicorn.service`.
3. Configure o proxy reverso de sua escolha (ex.: Apache ou Nginx) usando os exemplos em `deploy/laragon/apache-vhost.conf` e `deploy/linux/apache-vhost.conf`. O projeto espera que o servidor HTTP externo encaminhe requisições para `127.0.0.1:5005` (Laragon) ou `:8000` (Gunicorn). O próprio proxy deve habilitar os módulos proxy necessários.
4. Crie scripts de monitoramento adicionais para observar `storage/jobs/` e o worker de limpeza, se a estratégia padrão não for suficiente.

## Observabilidade mínima

- O endpoint `GET /health` retorna `{"status": "ok"}` e pode ser usado por sistemas de monitoramento.
- Armazene logs de `gunicorn`/`waitress` e rotacione o `storage/jobs/` separadamente, caso gere muito tráfego.
