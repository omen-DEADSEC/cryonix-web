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
# Alpine's own nginx package: it gets Alpine's security fixes as soon as they are released
# (the nginx.org-based images can lag behind). apk upgrade applies all other Alpine fixes.
FROM alpine:3.24

# Not pinned on purpose: always the newest Alpine-patched nginx
# hadolint ignore=DL3018
RUN apk upgrade --no-cache \
    && apk add --no-cache nginx \
    && rm -f /etc/nginx/http.d/default.conf

COPY nginx-main.conf /etc/nginx/nginx.conf
COPY nginx.conf /etc/nginx/cryonix.conf
COPY --from=build /app/dist /usr/share/nginx/html

# Same non-root user id as before (Kubernetes runs the pod as 101:101); nginx writes only to /tmp
USER 101:101

EXPOSE 8080

CMD ["nginx", "-e", "stderr", "-g", "daemon off;"]
