# YouDownMP3

Aplicação web para transformar links do YouTube (vídeos ou playlists) em um ZIP contendo apenas os MP3 resultantes. A arquitetura centra em jobs curtos, armazenamento temporário e um worker de limpeza que garante estabilidade mesmo sob carga moderada.

## Status
- ✅ Compatível com Python 3.11+ e testes básicos via `python -m compileall`.
- 🛠️ CI verifica instalação das dependências e compilação rápida antes de qualquer merge.

## Stack tecnológica
- **Backend:** Flask + `app.services.jobs` (threads, yt-dlp, FFmpeg).
- **Worker:** threads com `JobRegistry` e limpeza periódica (`start_cleanup_worker`).
- **Servidor:** Waitress no Windows, Gunicorn no Linux, normalmente atrás de um proxy reverso (Apache/Nginx).

## Quick start
1. Instale o Python 3.11+ e certifique-se de que `ffmpeg`, `yt-dlp` e `curl` (opcional) estão no `PATH`.
2. Crie um virtualenv: `python -m venv .venv` e ative com `.venv/Scripts/activate` (Windows) ou `source .venv/bin/activate` (Linux/macOS).
3. Instale dependências: `pip install -r requirements.txt`.
4. Copie `.env.example` para `.env` e ajuste `SECRET_KEY`, limites (`MAX_PLAYLIST_ITEMS`, `MAX_CONCURRENT_JOBS`) e `STORAGE_ROOT` conforme necessário.
5. Para rodar localmente no Laragon/Windows: execute `start_waitress.ps1` (ou `waitress-serve --host 127.0.0.1 --port 5005 run:app` diretamente).
6. Para ambientes Linux/produção, rode `pip install -r requirements-prod-linux.txt` conforme `docs/deployment.md` (inclui o `gunicorn` extra).
7. Para desenvolvimento rápido: `python run.py` usa o servidor Flask embutido.

> Para produção, consulte `docs/deployment.md` e os exemplos em `deploy/` para configurações de proxy reverso e systemd.

## Variáveis de ambiente
| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `FLASK_ENV` | Controla o modo do Flask (`development` vs `production`). | `production` |
| `SECRET_KEY` | Chave secreta do Flask. Deve ser única por deploy. | `change-me` |
| `STORAGE_ROOT` | Diretório raiz para jobs, MP3 temporários e ZIPs. | `storage/jobs` |
| `JOB_TTL_MINUTES` | Tempo em minutos antes do cleanup remover um job antigo. | `60` |
| `MAX_PLAYLIST_ITEMS` | Limita quantos itens uma playlist pode ter. | `200` |
| `MAX_CONCURRENT_JOBS` | Quantos downloads podem rodar ao mesmo tempo. | `2` |
| `CLEANUP_INTERVAL_SECONDS` | Frequência (em segundos) do worker de limpeza. | `600` |
| `MP3_QUALITY` | Bitrate solicitado ao FFmpeg. | `192` |

Todas estão descritas em `.env.example` e carregadas automaticamente via `python-dotenv` em `app/config.py`.

## Arquitetura resumida
- `JobRegistry` cria metadados (`storage/jobs/<id>/meta.json`), processa vídeos/playlists, gera MP3s e compacta o resultado em `result.zip`.
- `start_cleanup_worker` chama `cleanup_expired` periodicamente para manter o storage enxuto e reaproveitar workers.
- As rotas JSON (`/jobs`, `/jobs/<id>/status`, `/jobs/<id>/download`) expõem o mínimo necessário para um frontend puro ou integrações.
- Veja `docs/architecture.md` para um desenho completo, incluindo ciclo de vida, storage layout e variáveis de configuração.

## Deploy e operação
- Consulte `docs/deployment.md` para pré-requisitos, templates Apache e systemd (em `deploy/laragon` e `deploy/linux`).
- A documentação operacional em `docs/operations.md` cobre limpeza automática, ajustes de performance e backup.
- O endpoint `GET /health` pode ser usado por health checks simples.

## Contribuições
- Leia `CONTRIBUTING.md` e siga `CODE_OF_CONDUCT.md` antes de abrir issues ou PRs.
- Use templates em `.github/ISSUE_TEMPLATE/` e `.github/pull_request_template.md` para garantir informações completas.
- Atualize `CHANGELOG.md` ao adicionar funcionalidades ou corrigir bugs significativos.

## Licença
- MIT (veja `LICENSE`).
