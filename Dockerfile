# Build the Vite frontend with Node.js.  Vite 8 needs a recent Node 20/22.
FROM node:22-alpine AS frontend-build
WORKDIR /workspace/frontend
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# Package Spring Boot and embed the built frontend under classpath:/static/.
FROM maven:3.9-eclipse-temurin-21 AS backend-build
WORKDIR /workspace/backend
COPY backend/pom.xml ./
COPY backend/src/ ./src/
COPY --from=frontend-build /workspace/frontend/dist/ ./src/main/resources/static/
RUN mvn -B -ntp -DskipTests package

# Small runtime: Java only (no Maven or Node.js in production).
FROM eclipse-temurin:21-jre-jammy
WORKDIR /app
RUN groupadd --system sendix && useradd --system --gid sendix --home-dir /app sendix \
    && mkdir -p /app/data/uploads && chown -R sendix:sendix /app
COPY --from=backend-build --chown=sendix:sendix /workspace/backend/target/backend-*.jar /app/app.jar
USER sendix
ENV PORT=10000
EXPOSE 10000
# Cap the heap to leave room for Spring native memory, Netty, and threads on 512 MB.
ENTRYPOINT ["sh", "-c", "exec java -Xms64m -Xmx256m -XX:+ExitOnOutOfMemoryError -Dserver.address=0.0.0.0 -jar /app/app.jar --server.port=${PORT:-10000}"]
