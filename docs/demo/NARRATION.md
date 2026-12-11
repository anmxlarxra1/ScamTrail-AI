# ScamTrail final demo narration (docs/demo/scamtrail_demo_final.mp4, 2:04)

Voice: macOS text-to-speech (Aman, English India). Video: the original captioned recording (scamtrail_demo.mp4, kept as fallback) + an 18 s closing screen. Scene 1 is a scripted walkthrough; scenes 2-4 are live model analyses; numbers are from intel/results/RESULTS.md.

- **0:01** Fake internships rarely look fake at first. The money is lost later, in the WhatsApp chat. ScamTrail follows that conversation, stage by stage. This opening walkthrough is scripted, to show the idea.
- **0:19** Now it's live. This is our own Qwen 3.5 model, fine-tuned with Adaption's AutoScientist, running on a laptop. We replay a Hinglish WhatsApp chat one message at a time, and the model never sees what comes next. It raises a warning at message three, before the recruiter asks for money in message four. Every red underline is an exact quote, checked against the original text, so the explanation can't invent evidence.
- **1:02** It reads Hindi and Hinglish natively. In our tests, the original keyword system caught only fourteen percent of Hinglish scams.
- **1:22** And a genuine offer, even one that mentions fees, is recognised as legitimate.
- **1:33** Everything is measured once, on frozen test sets. On two hundred and ninety-one real job postings, ScamTrail, our trained model combined with a classic classifier, scores an F1 of zero point eight three, at two percent false positives. Adaption training doubled the language model's own score on real postings.
- **1:51** Built with Adaptive Data, Invent a Dataset and AutoScientist, by team chitkaraguysss: Bhanvi Gandhi, Anmol Arora and Jaskirat Singh. The code and the trained model are open on GitHub and Hugging Face.
