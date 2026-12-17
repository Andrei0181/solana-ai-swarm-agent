FROM node:20-alpine
WORKDIR /app
COPY package.json index.js server.json SKILL.md LICENSE ./
RUN chmod +x index.js
ENTRYPOINT ["node", "/app/index.js"]
