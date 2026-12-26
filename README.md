# Playfeed 2.0

Portal agregador de notícias de games. As manchetes levam à publicação original, em uma nova aba. Não republicamos os artigos.

## Stack

- **Monorepo:** pnpm workspaces + Turborepo.
- **Web:** Next.js App Router, React, TypeScript, Tailwind CSS, componentes no padrão shadcn/ui e Lucide.
- **API:** Python 3.12+, FastAPI, HTTPX, XML seguro e SQLite/WAL.
- **Atualização:** coletor RSS/Atom inicia junto à API e roda a cada 15 minutos por padrão. SSE envia revisões em tempo real e o navegador consulta a API a cada minuto como fallback.
- **Qualidade:** Pytest, Vitest, Playwright, ESLint, Ruff, TypeScript e GitHub Actions.

## Começando no Windows (PowerShell)

Pré-requisitos: Git, Node.js 24 (ou >=22), pnpm 11.25.0, Python 3.12+. Os comandos são executados na raiz do repositório.

```powershell
npm install -g pnpm@11.25.0
pnpm install --frozen-lockfile
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r apps/api/requirements-dev.txt
pnpm dev
```

Se a política do PowerShell impedir a ativação, use um terminal CMD e execute `.venv\Scripts\activate.bat`, ou ative conforme a política da sua máquina.

Linux/macOS: substitua a criação e ativação do venv por `python3 -m venv .venv && source .venv/bin/activate`.

- Web: http://localhost:3000
- API/OpenAPI: http://localhost:8000/docs
- Health: http://localhost:8000/health

O primeiro carregamento pode estar vazio enquanto a coleta inicial termina. Não há notícias fictícias no portal. A rotina publica somente manchetes de fontes habilitadas e aprovadas. Confira termos dos provedores antes de operar comercialmente.

### Qualidade

Com o ambiente Python ativado:

```bash
pnpm lint
pnpm typecheck
pnpm test
pnpm build
pnpm --filter @playfeed/web exec playwright install chromium
pnpm test:e2e
```

Os testes de browser usam dados sintéticos em `apps/api/.e2e-data/`, porta 8100 (API de teste) e 3100 (web de teste); não fazem requisições a portais externos e não modificam o banco real. Se seu Chromium já estiver instalado, defina `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH` para o executável.

### Coleta manual (opcional)

Com o agendador desligado, para não executar duas rotinas ao mesmo tempo:

```bash
cd apps/api
python -m playfeed.refresh
```

### Configuração

Variáveis de ambiente (configure no terminal ou na plataforma de hospedagem, sem commit de segredos):

| Variável | Padrão | Uso |
| --- | --- | --- |
| `API_URL` | `http://127.0.0.1:8000` | Endereço interno da API (server-side web) |
| `PLAYFEED_DB_PATH` | `apps/api/data/playfeed.sqlite` | Banco persistente |
| `PLAYFEED_SOURCES_PATH` | `apps/api/sources.json` | Fontes controladas pelo operador |
| `PLAYFEED_INTERVAL_SECONDS` | `900` | Intervalo entre coletas (mínimo 60) |
| `PLAYFEED_SCHEDULER_ENABLED` | `true` | Ativa a rotina automática |

Fonte nova: adicione a URL RSS/Atom, hosts de artigos permitidos, idioma e nome em `apps/api/sources.json`; revise os termos de uso e os direitos de imagens. Miniaturas opt-in via `allow_thumbnails` e `image_hosts`; por padrão essa funcionalidade fica desligada, com representação visual da fonte. Não coloque corpo de matéria no banco. Reinicie a API após alterar o arquivo.

### Container

```bash
docker compose up --build
```

O frontend fica em http://localhost:3000. A API é interna e deve rodar como **uma única réplica**; o banco está em volume persistente. Em produção, configure domínio, HTTPS, backup, monitoramento das coletas e reverse proxy com streaming SSE. Não há deploy público configurado; o serviço precisa estar ligado 24/7 para manter a rotina funcionando. Não use armazenamento efêmero ou uma função serverless curta para o coletor neste desenho.

## Estrutura

```
apps/
  api/                 # ingestão, persistência, API, SSE, testes
  web/                 # portal e testes de frontend
packages/
  contracts/           # tipos compartilhados de API
docs/
  specs/               # requisitos, critérios de aceite e testes
  adr/                 # decisões arquiteturais
  architecture.md
AGENTS.md              # fluxo obrigatório para agentes de IA
```

## Spec-driven development

Leia [AGENTS.md](AGENTS.md), o [índice de specs](docs/specs/README.md), a [arquitetura](docs/architecture.md) e [ADR 0001](docs/adr/0001-stack.md). Consulte os [resultados da verificação](docs/verification.md). Mudanças começam por specs numeradas e critérios de aceite; os testes devem rastrear esses critérios.

## Limites do MVP

Sem login, comentários, cópia de matérias ou admin de fontes. As fontes padrão são candidatas de desenvolvimento, não uma declaração de direito sobre o conteúdo. SQLite atende a uma única instância; quando o tráfego exigir múltiplos processos/máquinas, migrar para PostgreSQL e um worker separado com lock distribuído.
