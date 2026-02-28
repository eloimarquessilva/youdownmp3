# Arquitetura

## Visão geral

* O Flask expõe duas rotas principais: `POST /jobs` para criar downloads e `GET /jobs/<id>/status`/`/download` para acompanhar o progresso e baixar o ZIP final. A blueprint `app.routes.bp` contém as respostas JSON e o streaming do ZIP.
* A fábrica `app.create_app` monta a app, garante o diretório de `STORAGE_ROOT`, registra o `JobRegistry` em `app.extensions["jobs"]` e dispara o worker de limpeza (`start_cleanup_worker`).
* Por baixo dos panos, `app.services.jobs.JobRegistry` gerencia o ciclo de vida dos jobs e usa threads para processar downloads.

## Ciclo de vida de um job

1. Um `Job` é criado com um identificador seguro e gravado em `storage/jobs/<id>/meta.json`.
2. Um `Thread` é disparado; o registry usa `yt-dlp` para resolver vídeos ou playlists e registra títulos, slug e contagem total.
3. Cada item é baixado com `YoutubeDL`, convertido com `ffmpeg` e guardado em `storage/jobs/<id>/mp3/`.
4. Ao fim, os MP3 válidos são compactados em `result.zip` e a meta atualiza `status=completed`.
5. Em paralelo, `services.cleanup.start_cleanup_worker` apaga jobs com `updated_at` mais antigos que `JOB_TTL_MINUTES` por meio de `JobRegistry.cleanup_expired`.

## Componentes principais

* `app.services.jobs.JobRegistry`: controla fila, semáforo (`MAX_CONCURRENT_JOBS`), grava meta JSON, valida `MAX_PLAYLIST_ITEMS` e expõe download.
* `app.services.cleanup.start_cleanup_worker`: roda em thread separada, limpa storage e reconecta ao contexto Flask antes de chamar `cleanup_expired`.
* `app.config.Config`: centraliza variáveis de ambiente e caminhos, incluindo `STORAGE_ROOT`, `JOB_TTL_MINUTES`, `MP3_QUALITY` etc.

## Layout do storage

```
storage/jobs/
├── <job-id>/
│   ├── meta.json      # snapshot público do job
│   ├── mp3/           # arquivos gerados durante o job
│   └── result.zip     # ZIP final entregue ao cliente
```

## Variáveis de ambiente

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `FLASK_ENV` | Controla o modo do Flask (`development` ativa o servidor embutido). | `production` |
| `SECRET_KEY` | Chave usada pelo Flask para segurança das sessões e forms. | `change-me` |
| `STORAGE_ROOT` | Caminho raiz para jobs e arquivos temporários. | `storage/jobs` |
| `JOB_TTL_MINUTES` | Tempo de vida útil dos jobs antes da limpeza automática. | `60` |
| `MAX_PLAYLIST_ITEMS` | Limite de itens por playlist para proteger o worker. | `200` |
| `MAX_CONCURRENT_JOBS` | Quantidade simultânea de jobs processados. | `2` |
| `CLEANUP_INTERVAL_SECONDS` | Intervalo entre limpezas agendadas. | `600` |
| `MP3_QUALITY` | Taxa de bits pedida ao FFmpeg. | `192` |

Estas variáveis estão listadas em `.env.example` e podem ser sobrescritas por um `.env` local carregado via `python-dotenv`.
