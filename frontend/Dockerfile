# syntax=docker/dockerfile:1
FROM node:22-alpine AS build
WORKDIR /ui
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci --dry-run --no-audit --no-fund && npm ci --no-audit --no-fund
COPY index.html vite.config.ts tsconfig.json ./
COPY src/ src/
ENV VITE_API_URL=/api
RUN npm run build

FROM nginx:1.28-alpine
COPY nginx.conf /etc/nginx/nginx.conf
COPY --from=build /ui/dist/ /usr/share/nginx/html/
USER nginx
EXPOSE 8080
ENTRYPOINT ["nginx", "-g", "daemon off;"]
