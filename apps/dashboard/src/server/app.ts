// The small server. It gives the page its files and the runs, and nothing else.

import { serveStatic } from "@hono/node-server/serve-static";
import { Hono } from "hono";
import { secureHeaders } from "hono/secure-headers";
import { type Formats, readDetails, readRuns } from "./runs.ts";

const OUR_NAMES = new Set(["localhost", "127.0.0.1"]);

export function makeApp(data: string, formats: Formats, page = "dist"): Hono {
  const app = new Hono();

  // Another website can give its own name the address of this computer, and then read our runs.
  // The browser still sends the name it asked for, so we refuse every name that is not ours.
  app.use(async (context, next) => {
    const { hostname } = new URL(context.req.url);
    if (!OUR_NAMES.has(hostname)) return context.text("This page is private.", 403);
    await next();
  });
  // The page may only load what comes from this server.
  app.use(secureHeaders({ contentSecurityPolicy: { defaultSrc: ["'self'"] } }));

  app.get("/api/runs", async (context) => {
    context.header("Cache-Control", "no-store");
    return context.json(await readRuns(data, formats));
  });
  app.get("/api/runs/:id", async (context) => {
    context.header("Cache-Control", "no-store");
    const found = await readDetails(data, context.req.param("id"), formats);
    if (!found) return context.json({ problem: "There is no such run." }, 404);
    return context.json(found, "problem" in found ? 422 : 200);
  });
  app.use("*", serveStatic({ root: page }));
  return app;
}
