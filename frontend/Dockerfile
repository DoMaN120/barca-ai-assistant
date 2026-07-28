# Etap 1: build statycznej paczki Vite
FROM node:22-slim AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Backend jest osiągalny z przeglądarki użytkownika pod tym samym adresem,
# pod którym publikujesz port backendu (patrz docker-compose.yml)
ARG VITE_API_BASE_URL=http://localhost:8000
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

RUN npm run build

# Etap 2: serwowanie zbudowanych statyków przez nginx
FROM nginx:1.27-alpine

COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80
