FROM node:24-bookworm-slim
RUN npm install -g pnpm@11.25.0
WORKDIR /app
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml turbo.json ./
COPY apps/web/package.json ./apps/web/
COPY apps/api/package.json ./apps/api/
COPY packages/contracts/package.json ./packages/contracts/
RUN pnpm install --frozen-lockfile
COPY apps/web ./apps/web
COPY packages/contracts ./packages/contracts
ENV NEXT_TELEMETRY_DISABLED=1
RUN pnpm --filter @playfeed/web build && chown -R node:node /app
USER node
WORKDIR /app/apps/web
EXPOSE 3000
CMD ["pnpm", "start", "--hostname", "0.0.0.0"]
