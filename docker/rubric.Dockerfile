FROM node:20-slim

ARG HERMES_REPO=https://github.com/disruptorsai/Hermes-Migration.git
ARG HERMES_REF=4dbad9a2cfc66eec6784e7d89071f6e00ec9841b

RUN apt-get update \
  && apt-get install -y --no-install-recommends git ca-certificates \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /rubric-src
RUN git clone --depth 1 "$HERMES_REPO" . \
  && git fetch --depth 1 origin "$HERMES_REF" \
  && git checkout "$HERMES_REF"

RUN mkdir -p /rubric/templates \
  && cp -R "/rubric-src/kyle/rubric/templates/scaffold" /rubric/templates/scaffold \
  && cp -R "/rubric-src/kyle/rubric/templates/flows" /rubric/templates/flows \
  && sed -i "s/server.listen(PORT, '127.0.0.1'/server.listen(PORT, '0.0.0.0'/g" /rubric/templates/scaffold/server.js /rubric/templates/flows/server.js \
  && cd /rubric/templates/scaffold \
  && npm install ws

WORKDIR /rubric/templates/scaffold
CMD ["node", "server.js"]
