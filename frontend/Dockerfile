# Build stage
FROM node:20-alpine as build-stage

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
# Собираем оптимизированный билд для продакшена
RUN npm run build

# Production stage
FROM nginx:stable-alpine as production-stage

# Копируем билд в папку nginx
COPY --from=build-stage /app/dist /usr/share/nginx/html
# Копируем кастомный конфиг Nginx
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
