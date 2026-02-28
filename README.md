# YouDownMP3

Aplicacao web em Python para receber um link de video ou playlist do YouTube, converter o audio para MP3 e entregar os arquivos em um unico ZIP.

## Stack

- Flask
- yt-dlp
- ffmpeg
- Waitress no Windows
- Gunicorn no Linux
- Apache como proxy reverso

## Requisitos

- Python 3.11+
- ffmpeg disponivel no `PATH`
- Apache com `mod_proxy` e `mod_proxy_http`

## Setup local no Laragon

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
Copy-Item .env.example .env
waitress-serve --host 127.0.0.1 --port 5005 run:app
```

Ou use o atalho:

```powershell
.\start_waitress.ps1
```

Se quiser usar o servidor embutido do Flask durante o desenvolvimento:

```powershell
python run.py
```

## Fluxo

1. O usuario envia uma URL do YouTube.
2. A aplicacao cria um job com pasta temporaria propria.
3. O `yt-dlp` baixa o audio e usa `ffmpeg` para gerar MP3.
4. Todos os MP3 do job sao compactados em `result.zip`.
5. O frontend consulta o status por polling e libera o download quando concluir.

## Estrutura

```text
app/
  static/
  templates/
  services/
deploy/
storage/jobs/
run.py
```

## Configuracao do Apache no Laragon

1. Habilite no `httpd.conf`:

```apache
LoadModule proxy_module modules/mod_proxy.so
LoadModule proxy_http_module modules/mod_proxy_http.so
```

2. Inclua um VirtualHost baseado em [deploy/laragon/apache-vhost.conf](deploy/laragon/apache-vhost.conf).

3. Reinicie o Apache do Laragon.

## Deploy em Linux

- Instale tambem `requirements-linux.txt`.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-linux.txt
```

- Ajuste [deploy/linux/gunicorn.service](deploy/linux/gunicorn.service).
- Configure o Apache com [deploy/linux/apache-vhost.conf](deploy/linux/apache-vhost.conf).

## Observacoes operacionais

- O projeto limpa jobs antigos automaticamente com base em `JOB_TTL_MINUTES`.
- O limite padrao de playlist fica em `MAX_PLAYLIST_ITEMS` e agora vem configurado em `200`.
- O processamento e feito em threads locais. Para alta carga, vale migrar jobs para fila dedicada.
