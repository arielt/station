FROM node:24-alpine

WORKDIR /usr/src/app

COPY package*.json ./
COPY . .
COPY --from=station run-app.sh ./deployments/docker/run-app.sh

CMD [ "sh", "./deployments/docker/run-app.sh" ]
