# Operações e manutenção

## Monitoramento dos jobs

- A API expõe `GET /jobs/<id>/status`, que inclui `status`, `message`, `processed_items`, `failed_items` e `download_url` quando concluído. O front-end (ou um consumidor) deve lidar com os estados `queued`, `processing`, `completed` e `failed`.
- Os arquivos temporários vivem em `storage/jobs/`. Cada job tem um `meta.json` atualizado após cada etapa para permitir reconexão em caso de reinício do serviço.

## Limpeza automática

- O worker `app.services.cleanup.start_cleanup_worker` executa `JobRegistry.cleanup_expired` a cada `CLEANUP_INTERVAL_SECONDS` segundos e remove jobs com `updated_at` mais antigos que `JOB_TTL_MINUTES`.
- A configuração padrão (`600` segundos / `60` minutos) pode ser ajustada no `.env`. Em casos de alta rotatividade, reduza o TTL ou aumente a frequência para liberar espaço mais rápido.

## Ajustes de performance

- `MAX_CONCURRENT_JOBS`: define o número de threads que processam downloads simultaneamente. Não aumente esse valor sem avaliar o consumo de CPU/disk/FFmpeg.
- `MAX_PLAYLIST_ITEMS`: previne downloads extremamente longos. Playlist maiores devem ser quebradas em múltiplos jobs.
- Para cargas muito altas, considere mover `JobRegistry` para uma fila externa (RQ, Celery) e simplificar `Job` para apenas acompanhar metadados, deixando o download/tratamento em workers separados.

## Backup e portabilidade

- Ao migrar o storage, mova apenas `storage/jobs/` e o `.env` configurado; os jobs antigos podem ser reaproveitados porque todos os metadados estão em `meta.json`.
- Se o deploy estiver em contêiner, monte `storage/jobs/` e `//tmp/ffmpeg-logs` (se necessário) como volumes persistentes.
