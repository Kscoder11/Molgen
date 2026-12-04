FROM node:24-alpine
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
ENV API_ORIGIN=http://backend:8000
RUN npm run build
CMD ["node","node_modules/next/dist/bin/next","start","-H","0.0.0.0"]
