import { serve } from "@hono/node-server";
import { makeApp } from "./app.ts";
import { readFormats } from "./runs.ts";

const data = process.env.PARALLEX_DATA ?? "../../data";
const contracts = process.env.PARALLEX_CONTRACTS ?? "../../contracts";
// In the container we must listen to all sides. compose.yaml opens it only for this computer.
const hostname = process.env.PARALLEX_HOST ?? "127.0.0.1";

const app = makeApp(data, await readFormats(contracts));
const server = serve({ fetch: app.fetch, hostname, port: 4000 }, () =>
  console.log("The dashboard is on: http://localhost:4000"),
);
// Without this, Docker waits 10 seconds before it stops the container.
for (const signal of ["SIGINT", "SIGTERM"])
  process.on(signal, () => server.close(() => process.exit()));
