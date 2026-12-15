# ---------- Stage 1: build the React app ----------
FROM node:22-alpine AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Same address as the page: the ingress sends /api to Django
ARG VITE_API_BASE_URL=/api
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
RUN npm run build

# ---------- Stage 2: serve the built files with nginx (non-root, port 8080) ----------
# "stable-alpine" follows nginx's current stable release; --pull in CI fetches the newest build,
# and apk upgrade applies Alpine security fixes released after that build.
FROM nginxinc/nginx-unprivileged:stable-alpine

USER 0
RUN apk upgrade --no-cache
USER 101

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 8080
