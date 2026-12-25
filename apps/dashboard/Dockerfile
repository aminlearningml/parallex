# The box the dashboard runs in: the same on your computer and on GitHub.
# The image is pinned to an exact fingerprint (sha), so it can't change without a pull request.
FROM node:26-trixie-slim@sha256:a74d637856659a6f5bb7e8e815a0c9c0be1901711ae0d0279c1e8a53e8d0c27e
WORKDIR /dashboard

# Packages first: Docker repeats this slow step only when the lock file changes.
# Packages may not run their own scripts while they are installed.
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund

COPY . .
RUN npm run build

# Run as a normal user, not as root.
USER node
CMD ["node", "src/server/main.ts"]
