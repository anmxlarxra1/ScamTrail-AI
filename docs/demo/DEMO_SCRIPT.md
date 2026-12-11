# ScamTrail demo (docs/demo/scamtrail_demo.webm, 1:46, 1280x800, captions burned in)

Recorded automatically in Chrome by `docs/demo/record_demo.js` against the running app (`PUBLIC=1 ./start_demo.sh`).
Scene 1 is a **scripted, labelled** walkthrough. Scenes 2-4 are **live analyses** by the Adaption-trained model on a MacBook Air M4 (no caching). Scene 5 shows measured results read from `intel/results`.

| Time | Screen | Voice-over (suggested) |
|---|---|---|
| 0:00-0:18 | Landing page, then the scripted walkthrough plays | "Fake internships rarely look fake at first. The money is lost later, in the WhatsApp chat. ScamTrail follows that chat stage by stage. This walkthrough is scripted to show the idea." |
| 0:18-1:01 | LIVE: Hinglish WhatsApp chat, Replay message by message | "Now it's live: our Qwen3.5-4B fine-tuned with Adaption AutoScientist, running on this laptop. Each message is judged without seeing later ones. The warning appears at message 3, before the fee request in message 4. Every red underline is an exact quote, verified against the text." |
| 1:01-1:21 | LIVE: Hindi (Devanagari) chat | "It reads Hindi and Hinglish natively. The original keyword system caught 14% of Hinglish scams in our tests." |
| 1:21-1:33 | LIVE: genuine startup offer | "And a genuine offer, even one that mentions fees, is recognised as legitimate. False alarms erode trust." |
| 1:33-1:46 | Model & evidence page | "Everything is measured on frozen test sets. On 291 real job postings ScamTrail scores 0.83 F1 at 2% false positives; most of that comes from the classic classifier, and Adaption training added the multilingual, chat and evidence abilities. Built with Adaptive Data, Invent-a-Dataset and AutoScientist." |

Upload as-is (captions are burned in) or add the voice-over in any editor. If re-recording: `cd <scratch>/pw && node record_demo.js http://localhost:5173 <outdir>` (needs `playwright-core` and Google Chrome).
