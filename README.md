# Playfeed 2.0

Portal agregador de notícias de games. As manchetes levam à publicação original, em uma nova aba. Não republicamos os artigos.

## Stack

- **Monorepo:** pnpm workspaces + Turborepo.
- **Web:** Next.js App Router, React, TypeScript, Tailwind CSS, componentes no padrão shadcn/ui (Select com Radix UI) e Lucide.
- **API:** Python 3.12+, FastAPI, HTTPX, XML seguro e SQLite/WAL.
- **Atualização:** coletor RSS/Atom e sitemap de notícias inicia junto à API e roda a cada 15 minutos por padrão. SSE envia revisões em tempo real e o navegador consulta a API a cada minuto como fallback.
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

O primeiro carregamento pode estar vazio enquanto a coleta inicial termina. Não há notícias fictícias no portal. A rotina publica somente manchetes e pequenos resumos fornecidos pelos feeds habilitados; a lista padrão e o cache de miniaturas são destinados à validação local. Confira os termos e permissões dos provedores antes de disponibilizar o portal publicamente.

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

Fonte nova: adicione URL RSS/Atom (ou sitemap XML de notícias oficial, com prefixos de seção), prioridade, hosts autorizados, idioma e nome em `apps/api/sources.json`. Portais brasileiros são consultados primeiro, na prioridade configurada; duplicatas de título exato mantêm a fonte de maior prioridade. Notícias brasileiras aparecem antes das internacionais, ordenadas por publicação dentro de cada grupo.

As miniaturas de desenvolvimento são opt-in por fonte (`allow_thumbnails`, `image_hosts`); apenas imagens referenciadas nos feeds/sitemap são aceitas. O cache WebP mantém versões de 40/640/1280 px com TTL de 7 dias e limite de limpeza de 256 MiB, no diretório `image-cache/` ao lado do banco. Navegadores recebem cache de 24h. Caso faltem imagens, o card apresenta arte da fonte. Antes do deploy público, revise os direitos e desligue as miniaturas das fontes não autorizadas. Não coloque corpo de matéria no banco. Os excertos são texto simples, limitados a 25 palavras e 180 caracteres, provenientes somente da descrição/resumo do feed; notícias sem resumo não ganham texto inventado. Reinicie a API após alterações na configuração.

Para atualizar uma instalação antiga, pare o servidor, atualize o branch, execute `pnpm install --frozen-lockfile`, ative o venv e execute `python -m pip install -r apps/api/requirements-dev.txt`; reinicie `pnpm dev`. A migração SQLite preserva o histórico e invalida os validadores RSS uma única vez para preencher as imagens e descrições existentes.


### Destaques e filtros

O carrossel da home mantém os seis primeiros artigos do feed geral, independente da busca, da fonte selecionada e da paginação. As duas leituras do feed compartilham o mesmo canal SSE e a atualização de fallback, sem alterar a coleta dos portais. O botão Limpar filtros fica no cabeçalho de resultados.

### Jogos grátis e publicidade

O menu lateral e a página dedicada `/jogos-gratis` consultam a API pública do [GamerPower](https://www.gamerpower.com/api-read) via um coletor independente (na inicialização e a cada 15 minutos, seguindo `PLAYFEED_INTERVAL_SECONDS`). O snapshot persistente em SQLite é servido por `/v1/giveaways` e pelo proxy same-origin `/api/giveaways`. Não há requisição ao provedor por visitante. O browser atualiza a lista a cada minuto e ao voltar à aba. São exibidos jogos classificados pelo provedor como ativos, com valor original informado; ofertas vencidas são ocultadas, falhas preservam os dados válidos por até 24h. As datas sem fuso do provedor são interpretadas como UTC; consulte a disponibilidade, prazo, região e condições na página de resgate. Não há promessa de ofertas de todas as lojas a todo momento. Atribuição ao GamerPower visível no menu e na página. A página lista todas as ofertas válidas e permite buscar por título/plataforma e filtrar pela loja; usa os mesmos dados em cache da home.

A publicidade aparece primeiro na coluna lateral sticky em desktop (em mobile a coluna segue o fluxo). O slot de publicidade de 300 × 250 é apenas uma área de layout; nenhum script de anúncios, tracking ou receita foi configurado.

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
