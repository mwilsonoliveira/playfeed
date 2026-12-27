# Changelog

As versões do monorepo seguem o versionamento semântico (SemVer). Web, API e contratos compartilham a mesma versão de release; a API HTTP continua sob `/v1`.

## [2.1.0] — 2026-12-26

### Adicionado
- Políticas de privacidade e termos de uso, com links no rodapé e contato para solicitações.
- Política configurável de miniaturas dos feeds de notícias, com atribuição às fontes e créditos disponíveis.
- Link **Ver mais** na prévia de jogos grátis para a página dedicada.
- Versionamento coordenado dos pacotes e da identificação da API, com teste de consistência.

### Alterado
- Menu de navegação simplificado, com **Últimas notícias** e **Jogos grátis**; filtro e lista de fontes preservados.
- Card lateral com até seis ofertas ativas, sem filtro de loja nem seta no cabeçalho. A página completa mantém a busca e o filtro por loja.
- Sidebar acompanha a rolagem quando todo o conteúdo cabe na altura disponível, sem scrollbar interna.

### Compatibilidade
- Sem alterações incompatíveis no contrato HTTP, nos dados persistidos ou nas dependências.

## [2.0.0]

- Reestruturação do Playfeed como monorepo Next.js, FastAPI e Turborepo: agregação de notícias em português, carousel de destaques, ofertas de jogos, atualização automática, cache de imagens e implantação em Vercel/Render com Turso.
