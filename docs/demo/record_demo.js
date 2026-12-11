// Records a captioned ScamTrail walkthrough (live model analyses; the landing walkthrough is labelled as scripted).
const { chromium } = require("playwright-core");
const base = process.argv[2], outDir = process.argv[3];
const HINDI = "[Recruiter]: बधाई हो, आपका बिना इंटरव्यू के चयन हो गया है। वेतन 30,000 रुपये महीना।\n[Candidate]: आगे क्या करना है?\n[Recruiter]: नौकरी पक्की करने के लिए 1500 रुपये पंजीकरण शुल्क आज ही भेजें और आधार कार्ड की फोटो भी।";
async function caption(page, text) {
  await page.evaluate((t) => {
    let el = document.getElementById("__cap");
    if (!el) { el = document.createElement("div"); el.id = "__cap";
      el.style.cssText = "position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:99999;max-width:900px;background:#12151b;color:#fff;font:600 20px/1.4 'IBM Plex Sans',sans-serif;padding:12px 20px;border-radius:6px;border-left:6px solid #e8a317;box-shadow:0 4px 18px rgba(0,0,0,.25)";
      document.body.appendChild(el); }
    el.textContent = t;
  }, text);
}
(async () => {
  const b = await chromium.launch({ channel: "chrome" });
  const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, recordVideo: { dir: outDir, size: { width: 1280, height: 800 } } });
  const p = await ctx.newPage();
  const t0 = Date.now(); const mark = (s) => console.log(`${((Date.now() - t0) / 1000).toFixed(0).padStart(4)}s  ${s}`);
  // 1. landing
  await p.goto(base + "/", { waitUntil: "networkidle" });
  await caption(p, "ScamTrail: early warning for fake jobs and internships, in English, Hinglish and Hindi"); mark("landing"); await p.waitForTimeout(4500);
  await p.locator("#journey").scrollIntoViewIfNeeded();
  await caption(p, "Scripted walkthrough (illustrative): the warning appears two messages before the fee request");
  await p.getByRole("button", { name: /Play the conversation/ }).click(); await p.waitForTimeout(12500);
  // 2. live Hinglish replay
  await p.goto(base + "/scamtrail", { waitUntil: "networkidle" });
  await caption(p, "LIVE: our Adaption-trained Qwen3.5-4B, running on this laptop. Replaying a Hinglish WhatsApp chat message by message"); mark("live replay");
  await p.getByRole("button", { name: "Hinglish WhatsApp chat" }).click();
  await p.getByRole("button", { name: /^Replay message by message/ }).click();
  await p.getByText(/First warning after message/).waitFor({ timeout: 120000 });
  await p.waitForFunction(() => !document.querySelector("[aria-busy='true']") && ![...document.querySelectorAll("button")].some((x) => x.disabled && /Replay/.test(x.textContent)), null, { timeout: 180000 });
  await caption(p, "First warning BEFORE the money request · red underlines are exact quotes, checked against the text"); await p.waitForTimeout(6000);
  await p.locator("[aria-label='Assessment']").scrollIntoViewIfNeeded(); await p.waitForTimeout(3000);
  // 3. live Hindi
  await p.getByRole("button", { name: "Hinglish WhatsApp chat" }).click();
  await p.fill("#st-text", HINDI);
  await caption(p, "LIVE: a Hindi (Devanagari) recruiter chat"); mark("live hindi");
  await p.getByRole("button", { name: /^Analyse/ }).click();
  await p.locator("[aria-label='Assessment'] >> text=/Likely scam|Suspicious|Looks legitimate|Not enough information/").first().waitFor({ timeout: 90000 });
  await p.evaluate(() => window.scrollTo(0, 0)); await p.waitForTimeout(5000);
  // 4. live genuine offer
  await p.getByRole("button", { name: "Genuine startup offer" }).click();
  await caption(p, "LIVE: a genuine offer, where the candidate asks about fees. No false alarm"); mark("live legit");
  await p.getByRole("button", { name: /^Analyse/ }).click();
  await p.locator("[aria-label='Assessment'] >> text=/Likely scam|Suspicious|Looks legitimate|Not enough information/").first().waitFor({ timeout: 90000 });
  await p.evaluate(() => window.scrollTo(0, 0)); await p.waitForTimeout(5000);
  // 5. measured results
  await p.goto(base + "/model", { waitUntil: "networkidle" });
  await caption(p, "Measured once on frozen test sets: 291 real job postings + synthetic multilingual chats"); mark("model page");
  for (let i = 0; i < 6; i++) { await p.mouse.wheel(0, 450); await p.waitForTimeout(1400); }
  await caption(p, "Built with Adaption: Adaptive Data on real postings · Invent-a-Dataset · AutoScientist fine-tuning"); await p.waitForTimeout(4000);
  mark("end"); await ctx.close(); await b.close();
  console.log("video:", await p.video().path());
})().catch((e) => { console.error("RECORD FAILED", e.message); process.exit(1); });
