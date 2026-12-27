// The small server. It gives the page its files and the runs, and leaves requests for the Engine.

import { serveStatic } from "@hono/node-server/serve-static";
import { Hono } from "hono";
import { bodyLimit } from "hono/body-limit";
import { secureHeaders } from "hono/secure-headers";
import { changedWords } from "./changed.ts";
import { ask, readEngine } from "./engine.ts";
import { readFollowed } from "./followed.ts";
import { readIdeas } from "./ideas.ts";
import { readTest, readTests } from "./readers.ts";
import { type Formats, readDetails, readEvery, readRuns } from "./runs.ts";
import { wrongNow } from "./wrong.ts";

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
  app.get("/api/runs/:id/since/:before", async (context) => {
    context.header("Cache-Control", "no-store");
    const { id, before } = context.req.param();
    const [now, old] = await Promise.all(
      [id, before].map((each) => readDetails(data, each, formats)),
    );
    if (!now || !old) return context.json({ problem: "There is no such run." }, 404);
    if ("problem" in now) return context.json(now, 422);
    if ("problem" in old) return context.json(old, 422);
    return context.json(changedWords(old, now));
  });
  app.get("/api/models", async (context) => {
    context.header("Cache-Control", "no-store");
    return context.json(await readTests(data, formats));
  });
  app.get("/api/models/:id", async (context) => {
    context.header("Cache-Control", "no-store");
    const found = await readTest(data, context.req.param("id"), formats);
    return found ? context.json(found) : context.json({ problem: "There is no such test." }, 404);
  });
  app.get("/api/wrong", async (context) => {
    context.header("Cache-Control", "no-store");
    return context.json(wrongNow((await readEvery(data, formats)).runs));
  });
  app.get("/api/followed", async (context) => {
    context.header("Cache-Control", "no-store");
    return context.json(await readFollowed(data, formats));
  });
  app.get("/api/ideas", async (context) => {
    context.header("Cache-Control", "no-store");
    return context.json(await readIdeas(data, formats));
  });
  app.get("/api/engine", async (context) => {
    context.header("Cache-Control", "no-store");
    return context.json(await readEngine(data, formats));
  });
  app.post("/api/requests", bodyLimit({ maxSize: 10_000 }), async (context) => {
    // Another website can send us a form, but the browser always says where it comes from.
    if (context.req.header("Origin") !== new URL(context.req.url).origin) {
      return context.json({ problem: "Only our own page can ask." }, 403);
    }
    const wish = await context.req.json().catch(() => null);
    const asked = await ask(data, formats, wish);
    if ("problem" in asked) return context.json({ problem: asked.problem }, asked.status);
    return context.json(asked, 202);
  });
  app.use("*", serveStatic({ root: page }));
  return app;
}
