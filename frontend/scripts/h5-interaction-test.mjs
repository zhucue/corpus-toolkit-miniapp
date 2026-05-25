import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";

const EDGE = "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const DEBUG_PORT = 9222;
const BASE_URL = "http://127.0.0.1:8088/#/";
const SAMPLE_TEXT = "Academic writing writing requires careful revision and careful evidence.";

async function getJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`${url} -> ${response.status}`);
  }
  return response.json();
}

async function waitForEndpoint(url, attempts = 30) {
  for (let index = 0; index < attempts; index += 1) {
    try {
      return await getJson(url);
    } catch {
      await delay(500);
    }
  }
  throw new Error(`Timed out waiting for ${url}`);
}

function send(ws, id, method, params = {}) {
  ws.send(JSON.stringify({ id, method, params }));
}

async function command(ws, method, params = {}) {
  const id = ++command.nextId;
  send(ws, id, method, params);
  return new Promise((resolve, reject) => {
    const onMessage = (data) => {
      const message = JSON.parse(data.toString());
      if (message.id !== id) return;
      ws.off("message", onMessage);
      if (message.error) reject(new Error(message.error.message));
      else resolve(message.result);
    };
    ws.on("message", onMessage);
  });
}
command.nextId = 0;

async function evalExpression(ws, expression) {
  const result = await command(ws, "Runtime.evaluate", {
    expression,
    awaitPromise: true,
    returnByValue: true,
  });
  if (result.exceptionDetails) {
    throw new Error(result.exceptionDetails.text);
  }
  return result.result.value;
}

async function waitFor(ws, expression, attempts = 40) {
  for (let index = 0; index < attempts; index += 1) {
    const value = await evalExpression(ws, expression);
    if (value) return value;
    await delay(500);
  }
  throw new Error(`Timed out waiting for expression: ${expression}`);
}

async function main() {
  const { WebSocket } = await import("ws");
  const profile = `${process.cwd()}\\.tmp-edge-profile`;
  const edge = spawn(
    EDGE,
    [
      `--remote-debugging-port=${DEBUG_PORT}`,
      `--user-data-dir=${profile}`,
      "--no-first-run",
      "--disable-features=Translate",
      BASE_URL,
    ],
    { detached: true, stdio: "ignore" },
  );
  edge.unref();

  await waitForEndpoint(`http://127.0.0.1:${DEBUG_PORT}/json/version`);
  const pages = await waitForEndpoint(`http://127.0.0.1:${DEBUG_PORT}/json`);
  const page = pages.find((item) => item.url.startsWith(BASE_URL)) ?? pages[0];
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((resolve) => ws.once("open", resolve));
  await command(ws, "Runtime.enable");
  await command(ws, "Page.enable");

  const results = [];
  const check = async (name, expression, detailExpression = "''") => {
    const ok = Boolean(await waitFor(ws, expression));
    const detail = await evalExpression(ws, detailExpression);
    results.push({ name, ok, detail });
  };

  await check(
    "home renders tool cards",
    "document.querySelectorAll('.tool-card').length >= 4",
    "document.querySelector('.title')?.textContent ?? ''",
  );

  await evalExpression(ws, "document.querySelector('.tool-card')?.click()");
  await check(
    "navigate to word frequency page",
    "location.hash.includes('/pages/wordfreq/index') && document.querySelector('textarea')",
    "location.hash",
  );

  await evalExpression(
    ws,
    `(() => {
      const textarea = document.querySelector('textarea');
      textarea.value = ${JSON.stringify(SAMPLE_TEXT)};
      textarea.dispatchEvent(new Event('input', { bubbles: true }));
      textarea.dispatchEvent(new Event('change', { bubbles: true }));
      return textarea.value.length;
    })()`,
  );
  await check(
    "word input accepts sample text",
    "document.querySelector('textarea')?.value.length >= 10",
    "document.querySelector('textarea')?.value.length ?? 0",
  );

  await evalExpression(ws, "Array.from(document.querySelectorAll('button')).at(-1)?.click()");
  await check(
    "word frequency renders result",
    "document.body.textContent.includes('tokens') && document.body.textContent.includes('writing')",
    "document.body.textContent.slice(0, 300)",
  );

  await evalExpression(
    ws,
    "Array.from(document.querySelectorAll('.tab')).find((item) => item.textContent.includes('N-gram'))?.click()",
  );
  await evalExpression(ws, "Array.from(document.querySelectorAll('button')).at(-1)?.click()");
  await check(
    "ngram renders result",
    "document.body.textContent.includes('N-gram') && document.body.textContent.includes('genre') === false || document.body.textContent.includes('academic writing')",
    "document.body.textContent.slice(0, 300)",
  );

  console.log(JSON.stringify(results, null, 2));
  ws.close();
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
