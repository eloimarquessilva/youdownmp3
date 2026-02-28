# Contribuindo

Obrigado por querer contribuir com o YouDownMP3! Este repositório segue um fluxo simples:

1. Abra uma *issue* para descrever bugs, dúvidas ou novas funcionalidades antes de começar a codificar. Use os templates fornecidos em `.github/ISSUE_TEMPLATE/`.
2. Faça um fork e crie uma branch com nome claro (`feature/x`, `fix/y`).
3. Atualize o código, escreva testes (quando aplicável) e garanta que o linters/formatters sejam respeitados.
4. Rode os passos abaixo antes de abrir o pull request:
   - `python -m venv .venv`
   - `.\.venv\Scripts\activate` (ou `source .venv/bin/activate` no Linux/macOS)
   - `pip install -r requirements.txt`
   - `python -m compileall app run.py`
5. Abra um PR descrevendo as mudanças e mencione quaisquer decisões importantes ou impactos operacionais. Use o template em `.github/pull_request_template.md`.

## Regras básicas

- Siga o estilo do código existente e mantenha o texto em português (do README e mensagens) ou inglês onde for mais claro.
- Faça commits pequenos, com mensagens descritivas.
- Atualize `CHANGELOG.md` com as alterações de alto nível antes de solicitar o merge.
