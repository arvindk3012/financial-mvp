FROM node:24-bookworm-slim
WORKDIR /srv
ENV NEXT_TELEMETRY_DISABLED=1 FINANCIAL_API=http://api:8000
COPY portal/package*.json ./
RUN npm ci
COPY portal/app ./app
COPY portal/public ./public
COPY portal/next.config.mjs portal/proxy.js ./
RUN npm run build
USER node
CMD ["node","node_modules/next/dist/bin/next","start","-H","0.0.0.0"]
