// OpenClaw plugin: handles the ✅ Approve / ❌ Reject / 🔁 Regenerate buttons that
// pipeline/notify.py puts under each review video. OpenClaw routes callback data
// "shorts:<action>:<qid>" to the handler registered for namespace "shorts" with
// payload "<action>:<qid>". Runs the pipeline's review commands directly (no LLM).

import { execFile, spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const PROJECT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const PYTHON = path.join(PROJECT, "venv", "bin", "python");
// Reviewer's Telegram user id. Set SHORTS_OWNER_ID in the gateway environment.
const OWNER_ID = process.env.SHORTS_OWNER_ID ?? "";
const QID_RE = /^[a-z0-9-]+$/;

function run(args, timeoutMs) {
  return new Promise((resolve) => {
    execFile(PYTHON, ["-m", ...args], { cwd: PROJECT, timeout: timeoutMs }, (error, stdout, stderr) => {
      const out = `${stdout}${stderr}`.trim();
      resolve({ ok: !error, out: out.split("\n").slice(-3).join("\n") || String(error ?? "") });
    });
  });
}

async function handle(ctx, logger) {
  const { callback, respond, senderId, auth } = ctx;
  if (!auth?.isAuthorizedSender || !OWNER_ID || String(senderId) !== OWNER_ID) {
    await respond.reply({ text: "Only the channel owner can review Shorts." });
    return { handled: true };
  }
  const [action, qid] = callback.payload.split(":");
  if (!qid || !QID_RE.test(qid)) {
    await respond.reply({ text: `Unrecognised Shorts button: ${callback.payload}` });
    return { handled: true };
  }
  logger?.info?.(`jee-shorts-review: ${action} ${qid}`);

  if (action === "approve") {
    await respond.clearButtons();
    await respond.reply({ text: `⏳ Approving ${qid}…` });
    // Upload can take a few minutes on the Pi.
    const res = await run(["pipeline.review", "approve", qid], 15 * 60 * 1000);
    await respond.reply({ text: `${res.ok ? "✅" : "⚠️"} ${res.out}` });
  } else if (action === "reject") {
    const res = await run(["pipeline.review", "reject", qid, "--reason", "rejected from Telegram"], 60 * 1000);
    await respond.clearButtons();
    await respond.reply({
      text: res.ok
        ? `❌ Rejected ${qid}. To record why, send: reason ${qid} <your reason>`
        : `⚠️ ${res.out}`,
    });
  } else if (action === "regenerate") {
    const res = await run(["pipeline.review", "retry", qid], 60 * 1000);
    if (!res.ok) {
      await respond.reply({ text: `⚠️ ${res.out}` });
      return { handled: true };
    }
    await respond.clearButtons();
    // Detached: a full run takes ~6 minutes and sends the new video itself.
    spawn(path.join(PROJECT, "scripts", "run_daily.sh"), ["--qid", qid], {
      cwd: PROJECT,
      detached: true,
      stdio: "ignore",
    }).unref();
    await respond.reply({ text: `🔁 Regenerating ${qid}; the new video will arrive here in ~6 minutes.` });
  } else {
    await respond.reply({ text: `Unknown action: ${action}` });
  }
  return { handled: true };
}

export default {
  id: "jee-shorts-review",
  name: "JEE Shorts review",
  description: "Approve/Reject/Regenerate buttons for the JEE chemistry Shorts pipeline.",
  register(api) {
    api.registerInteractiveHandler({
      channel: "telegram",
      namespace: "shorts",
      handler: (ctx) => handle(ctx, api.logger),
    });
  },
};
