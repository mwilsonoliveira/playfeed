<div align="center">

# 🎮 Playfeed 2.1.0

**O universo dos games em um só feed.**

Notícias de portais brasileiros e internacionais, destaques em tempo real<br/>
e oportunidades de jogos grátis — com links diretos às fontes.

![Next.js](https://img.shields.io/badge/Next.js-App%20Router-17191a?style=flat-square&logo=nextdotjs)
![React](https://img.shields.io/badge/React-TypeScript-17191a?style=flat-square&logo=react)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-17191a?style=flat-square&logo=fastapi)
![Turborepo](https://img.shields.io/badge/Monorepo-Turborepo-17191a?style=flat-square&logo=turborepo)
![Spec-driven](https://img.shields.io/badge/Desenvolvimento-Spec%20Driven-c4f568?style=flat-square&labelColor=17191a)

[Funcionalidades](#funcionalidades) · [Arquitetura](#arquitetura) · [Começar](#come%C3%A7ando) · [Testes](#qualidade-e-testes) · [Specs](#spec-driven-development) · [Changelog](CHANGELOG.md)

</div>

---

## Sobre o projeto

O **Playfeed** reúne as últimas notícias de games em uma interface editorial rápida, com prioridade para conteúdo em português do Brasil. A proposta é facilitar a descoberta de notícias e ofertas sem precisar visitar vários sites separadamente, encaminhando o leitor à publicação original em uma nova aba.

O projeto utiliza um monorepo com frontend Next.js e API FastAPI. A coleta roda independentemente das visitas ao site: os dados ficam armazenados localmente e são disponibilizados pela API.

## Funcionalidades

| Notícias | Jogos grátis |
| --- | --- |
| Carrossel de destaques com rotação automática, independente dos filtros | Prévia de até seis ofertas na home, com link Ver mais |
| Lista editorial e mosaico responsivo | Página dedicada em `/jogos-gratis` com todas as ofertas ativas |
| Busca por manchete, filtro por portal e paginação | Busca por título e filtro por loja/plataforma na página dedicada |
| Deduplicação de títulos, priorizando fontes brasileiras | Links de resgate, data de expiração e atribuição ao GamerPower |
| Imagens progressivas WebP, placeholders e lazy loading | Cache persistente; ocultação de ofertas vencidas |
| Atualizações em tempo real via SSE, com fallback periódico | Atualização independente das notícias |

A interface também possui skeletons, suporte a redução de movimento, navegação por teclado, botão de voltar ao topo e espaço reservado para publicidade (sem scripts de anúncios ou rastreamento). A coluna lateral acompanha o scroll em telas desktop com altura suficiente, sem rolagem interna.

## Arquitetura

```mermaid
flowchart LR
    A["Portais · RSS / Atom / Sitemap"] --> B["Coletor de notícias"]
    G["GamerPower · JSON"] --> C["Coletor de ofertas"]
    B --> D[("SQLite WAL")]
    C --> D
    B --> I[("Cache WebP")]
    D --> E["FastAPI"]
    I --> E
    E -->|"HTTP + SSE"| F["Next.js"]
    F --> H["Playfeed · Notícias e jogos grátis"]
```

No desenvolvimento local, os dois coletores são iniciados com a API e executados a cada **15 minutos por padrão**. No perfil cloud, os mesmos coletores são executados separadamente via GitHub Actions. O servidor disponibiliza snapshots, e a web combina renderização inicial no servidor, SSE para revisão das notícias e polling a cada minuto como fallback. Nenhuma visita dispara uma coleta nos portais externos.

### Stack

| Camada | Tecnologias |
| --- | --- |
| Frontend | Next.js App Router, React, TypeScript, Tailwind CSS, componentes shadcn-style/Radix UI, Lucide |
| Backend | Python 3.12+, FastAPI, HTTPX, defusedxml, Pillow |
| Persistência | SQLite em modo WAL e cache de imagens WebP |
| Monorepo | pnpm workspaces e Turborepo |
| Testes e qualidade | Pytest, Vitest, Playwright, ESLint, Ruff, TypeScript e GitHub Actions |

Leia a [arquitetura detalhada](docs/architecture.md) e o [ADR da stack](docs/adr/0001-stack.md).

## Começando

### Pré-requisitos

- Git
- Node.js 24 (ou >=22)
- pnpm 11.25.0
- Python 3.12+

Clone o repositório e execute os comandos na raiz:

```bash
git clone https://github.com/mwilsonoliveira/playfeed.git
cd playfeed
npm install -g pnpm@11.25.0
pnpm install --frozen-lockfile
```

<details open>
<summary><strong>Windows — PowerShell</strong></summary>

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r apps/api/requirements-dev.txt
pnpm dev
```

Se a política do PowerShell impedir a ativação, use um terminal CMD com `.venv\Scripts\activate.bat` ou siga a política de execução da sua máquina.

</details>

<details>
<summary><strong>Linux e macOS</strong></summary>

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r apps/api/requirements-dev.txt
pnpm dev
```

</details>

### Ambiente local

| Serviço | Endereço |
| --- | --- |
| Portal de notícias | [localhost:3000](http://localhost:3000) |
| Jogos grátis | [localhost:3000/jogos-gratis](http://localhost:3000/jogos-gratis) |
| API / documentação OpenAPI | [localhost:8000/docs](http://localhost:8000/docs) |
| Health check | [localhost:8000/health](http://localhost:8000/health) |

> Na primeira inicialização, o feed pode ficar vazio enquanto os coletores são executados. O portal não exibe notícias ou ofertas fictícias em produção.

### Docker (alternativa)

```bash
docker compose up --build
```

O frontend fica disponível na porta 3000. A API permanece interna e o banco fica em um volume persistente. O desenho atual pressupõe **uma única réplica da API**.

### Atualizar uma instalação

Pare o servidor, atualize a branch, execute `pnpm install --frozen-lockfile`, ative o ambiente virtual e execute `python -m pip install -r apps/api/requirements-dev.txt`. Reinicie com `pnpm dev`. As migrações SQLite preservam os artigos existentes.

## Fontes, ofertas e configuração

### Notícias

As fontes são configuradas em [apps/api/sources.json](apps/api/sources.json). Adrenaline, Flow Games, G1 Games, Omelete, Canaltech, GameVício, GameBlast, ND Games, PlayStation Blog, Xbox Wire, Gematsu e Rock Paper Shotgun são exemplos registrados. O IGN Brasil está habilitado para novas tentativas (retornou 403 na verificação); Voxl permanece registrado, desabilitado enquanto não houver um endpoint público estruturado confirmado.

A ordem de prioridade é configurável. Duplicatas com título exatamente igual priorizam o portal mais bem posicionado. Notícias brasileiras aparecem antes das internacionais, ordenadas por data dentro de cada grupo.

Os excertos vêm somente da descrição/resumo do feed, limitados a 25 palavras e 180 caracteres. As miniaturas são opt-in por fonte (`allow_thumbnails`, `image_hosts`): o cache mantém variantes WebP de 40, 640 e 1280 px, TTL de 7 dias e limite de limpeza de 256 MiB ao lado do banco; o navegador recebe cache de 24h. Se uma imagem falhar, é usado um fallback visual da fonte.

### Jogos grátis

A API pública do [GamerPower](https://www.gamerpower.com/api-read) fornece as ofertas (Steam, Epic Games, GOG e outras plataformas). O cache local é servido por `/v1/giveaways` e pelo proxy `/api/giveaways` da web. A página completa e a prévia da home compartilham os dados.

Somente ofertas de jogos classificadas como ativas e com valor original positivo informado são exibidas; ofertas vencidas são removidas e falhas preservam os dados válidos por até 24h. Datas sem fuso do provedor são interpretadas como UTC. Verifique disponibilidade, estoque, região, prazo e condições de resgate no link da oferta. Não há garantia de ofertas de todas as lojas a todo momento.

### Variáveis de ambiente

Configure no terminal ou na plataforma de hospedagem, sem versionar segredos.

| Variável | Padrão | Finalidade |
| --- | --- | --- |
| `API_URL` | `http://127.0.0.1:8000` | Endereço interno da API (web server-side) |
| `PLAYFEED_DB_PATH` | `apps/api/data/playfeed.sqlite` | Banco persistente |
| `PLAYFEED_SOURCES_PATH` | `apps/api/sources.json` | Configuração das fontes |
| `PLAYFEED_INTERVAL_SECONDS` | `900` | Intervalo entre coletas (mínimo 60) |
| `PLAYFEED_SCHEDULER_ENABLED` | `true` | Habilita os coletores |

Para cadastrar uma fonte, informe o endpoint RSS/Atom ou sitemap XML oficial, a prioridade, os hosts permitidos e o idioma. Reinicie a API após alterações na configuração. Para rodar uma coleta manual de notícias, com o agendador desligado:

```bash
cd apps/api
python -m playfeed.refresh
```

## Qualidade e testes

Com o ambiente Python ativado, execute na raiz:

```bash
pnpm lint
pnpm typecheck
pnpm test
pnpm build
pnpm --filter @playfeed/web exec playwright install chromium
pnpm test:e2e
```

Os testes de navegador usam dados sintéticos e uma base isolada em `apps/api/.e2e-data/`, portas 8100 (API) e 3100 (web). Não alteram o banco real nem consultam portais externos. Para usar um Chromium existente, configure `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH`.

Consulte os [resultados de verificação](docs/verification.md). O workflow [Quality gates](.github/workflows/ci.yml) executa os checks em PRs e pushes na main.

## Estrutura do monorepo

```text
playfeed/
├── apps/
│   ├── api/             # Coletores, persistência, FastAPI e testes
│   └── web/             # Interface, proxies same-origin e testes
├── packages/
│   └── contracts/       # Contratos TypeScript compartilhados
├── docs/
│   ├── specs/           # Requisitos e critérios de aceite
│   ├── adr/             # Decisões arquiteturais
│   ├── architecture.md
│   └── verification.md
├── .github/workflows/   # CI
├── AGENTS.md            # Instruções para agentes de desenvolvimento
└── compose.yaml
```

## Spec-driven development

Toda funcionalidade começa por uma spec numerada, com critérios de aceite e plano de testes. A implementação e a documentação evoluem juntas.

1. Leia o [AGENTS.md](AGENTS.md) e as [specs existentes](docs/specs/README.md).
2. Defina o comportamento, os limites e os critérios de aceite.
3. Implemente e adicione testes rastreáveis.
4. Execute os quality gates, atualize a verificação e abra um pull request.

## Deploy gratuito (Vercel + Render + Turso)

A opção cloud mantém os dados duráveis no Turso Cloud (libSQL), usa o Render Free para o FastAPI somente leitura e executa os dois coletores no GitHub Actions a cada 15 minutos. O SQLite local e o Docker Compose continuam disponíveis. Consulte o [guia de deploy e configuração segura das credenciais](docs/deploy-cloud.md), [spec 007](docs/specs/007-turso-cloud-deployment.md) e [ADR 0002](docs/adr/0002-turso-cloud.md). O Render Free pode suspender após inatividade e o cache local de imagens é descartável.

## Uso responsável e produção

O Playfeed agrega metadados e direciona tráfego aos portais; não republica o corpo das matérias. Na produção as miniaturas só aparecem para fontes com autorização documentada e atribuição disponível (spec 008). As demais usam o fallback visual até revisão dos termos e permissões. A atribuição ao GamerPower permanece visível.

O espaço de publicidade é apenas uma área reservada de layout, sem integração com redes de anúncios. Não há contas, comentários ou admin de fontes neste MVP.

Para disponibilizar em produção, configure persistência durável, coleta independente, domínio/HTTPS, proxy com streaming SSE, monitoramento e backups. Não use armazenamento efêmero ou funções serverless curtas para os coletores. A API deve operar em uma única réplica no desenho atual; em escala horizontal, evolua para PostgreSQL e um worker com lock distribuído.

---

<div align="center">

**Playfeed** · Descubra, acompanhe e jogue.

</div>

### Páginas institucionais

- `/politica-de-privacidade` e `/termos` são páginas independentes, vinculadas ao rodapé comum.
- O contato público e a identificação do operador foram confirmados pelo mantenedor; podem ser atualizados com `PLAYFEED_OPERATOR_NAME` e `PLAYFEED_CONTACT_EMAIL` no ambiente de build da aplicação web. Revise o texto com o responsável do portal; atualize a política antes de introduzir anúncios, analytics ou novos tratamentos.

### Política de miniaturas

O modo padrão `PLAYFEED_THUMBNAIL_POLICY=reviewed` preserva a revisão de direitos (spec 008). O modo `publisher-feed` foi selecionado explicitamente pelo operador para produção (spec 010), ampliando a exibição aos feeds com miniaturas validadas e atribuição, sem representar licença de terceiros. Ambos respeitam o opt-in por fonte, a lista de hosts HTTPS e a chave global; nenhum modo concede licença de direitos autorais.
