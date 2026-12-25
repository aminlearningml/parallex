# ADR-004: How We Build the Dashboard

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision Owner:** You
- **Related ADRs:** ADR-003

*The Owner accepts this decision by merging its pull request.*

## Context
Today the Owner types a command and reads files to see what the Engine did. That leaves six questions open: what ran, what for, what was tested, how, what did we expect, and what happened?

A private sketch of the dashboard answers them, and the Owner likes it. It has:
- **One graph** of all practice runs and exams, with what we expected and what happened.
- **What was different** between the runs, such as the amount of text.
- **A pop-up** for each run, with the six answers and random samples.
- **A button** to start a new run and follow it.

[ADR-003](003-tech-stack.md) already says that the dashboard is written in TypeScript and reads the result files. It left the framework open. A new question is how a button on a page can start the Engine.

What matters here:
- **There is no budget,** so every tool must be free.
- **Everything runs in containers** on the Owner's computer.
- **Anyone may see the results, but the controls are private** ([glossary](../glossary.md)). Practice results are never published.
- **An exam opens once.** A wrong click must not use it up.

## Options Considered

### What the page is made with
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. React and Vite, with a very small server** | Few parts, and each can be explained. The page becomes plain files that any free host can serve. The private part is a separate program, so we can leave it out of the public version | React's own guide [suggests a framework](https://react.dev/learn/build-a-react-app-from-scratch) for most apps, because you may need its features later. We add page addresses or data loading ourselves if we need them | Easy: the React parts move along |
| **B. TanStack Start or Next.js** | One tool for the page and the server. Ready for many pages and user accounts | Much more than one screen needs. Public and private code live in one program, so a mistake could publish a control | Medium |
| **C. Astro** | Very good for pages that are mostly text | Our page is mostly interactive, so we would write React inside it anyway | Easy |

### How the button starts the Engine
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. It doesn't: the Owner types the command** | Nothing to build | You can see results, but not start a run | Easy |
| **B. The page starts a container through Docker** | The Engine stays as it is | The page needs control over Docker. That is [as strong as full control over the computer](https://blog.quarkslab.com/why-is-exposing-the-docker-socket-a-really-bad-idea.html) | Easy |
| **C. The Engine becomes a web server** | A common pattern. Answers at once | The Engine gets a web part, with new packages and new ways to break | Medium |
| **D. A request file** | The page writes "please do a practice run" in the `data/` folder. A waiting Engine sees it and starts. The two parts share only files, as ADR-003 wants | The Engine must be on and waiting. A small delay, because it looks every second | Easy: a file can become a real queue later |

## Decision
**React and Vite with a very small server (A), and a request file to start the Engine (D).**

```mermaid
flowchart LR
  subgraph Computer[Only on the Owner's computer]
    Page[Page] <--> Server[Small server]
    Server -->|1. request, with a reason| Data[(data folder)]
    Data -->|2. waiting Engine starts| Engine
    Engine -->|3. progress, then the result| Data
    Data -->|4. shown in the graph| Server
  end
```

| Part | Choice |
| :--- | :--- |
| Page | React, built with Vite |
| Small server | [Hono](https://hono.dev/) on Node.js. It reads the result files and writes request files, nothing else |
| Graph | Drawn by our own code, without a chart library. The sketch showed that it is simple enough |
| Tests | Vitest |
| Runs in | Its own container, in `apps/dashboard/` |

With these rules:

1. **Every run starts with a reason.** One sentence: what is this run for? The Engine doesn't save that today, so nobody can look it up later.
2. **The button starts practice runs only.** An exam is shown on the page, but the Owner still opens it by typing the command. We can change this later.
3. **The Engine stays the judge.** The page only asks. The Engine checks the request, does the run and decides what passed. The page never calculates a result again.
4. **The controls can't be reached from outside.** The server listens only on the Owner's computer, and refuses requests that come from another website.
5. **A public version has no server in it,** so it has no controls. It shows only results that we chose to publish, never practice results.
6. **The formats are written down in `contracts/`:** the request, the progress and the result. Both sides are tested against them.

**Why:** it is the smallest setup that answers the six questions. Its safety comes from what is missing: the public version can't start a run, because that part is not there.

**What a request file teaches:** it is a very small message queue. One part leaves a job, and another part picks it up when it is ready. Bigger systems do the same with a real queue.

## Consequences & Trade-offs
- **Good:** no paid service, and no new package in the Engine.
- **Good:** the command still works, so the dashboard can break without stopping our work.
- **Costs / risks accepted:**
  - The Engine needs three small changes: wait for a request, write its progress, and save the reason.
  - Old runs have no saved reason. We can write one by hand from our notes, and mark it as added later.
  - The repo now has checks for two languages.
- **What would make us revisit this:** the dashboard gets many pages or user accounts (then a framework, such as TanStack Start), or several runs must happen at once (then a real queue).

## Not Decided Here
- What each screen does exactly, and the fields in the files. That is for the RFC.
- Where the public version is hosted, and when.
- What happens after the Owner marks a sample as odd.
