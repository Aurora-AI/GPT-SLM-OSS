FROM node:18-slim
WORKDIR /app
COPY package.json package-lock.json* /app/
RUN npm ci --production
COPY . /app
CMD ["node", "dist/consumer.js"]
