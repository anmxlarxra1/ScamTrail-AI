# HACKATHON REQUIREMENTS: AI BuildFest 2026 (VERIFIED)

Sources (read 2026-12-10): the Unstop event page and its public API data (https://unstop.com/hackathons/ai-buildfest-2026-frontend-arena-1774417), and the official problem-statements PDF linked from the "Build & Submit" round. **V** = verified, **U** = unknown.

## Event (V)
- Organised by **Frontend Arena** in collaboration with **Adaption**. Online, 48 h, teams of 2–4.
- **Build & Submit round: 10 Dec 2026 12:00 IST → 12 Dec 2026 12:00 IST.** The submission link and final deadline are "communicated during the event", so watch the official WhatsApp/Unstop channel.
- Adaption account verification (PDF of screenshots) is finished; the workshop was held on 9 Dec.

## Our problem statement (V): Track 01 – AI for Trust & Security · PS 01
"Intelligent Detection of Fraudulent Job & Internship Opportunities": analyse job descriptions, recruiter information and application requirements.
Expected solution:
1. Analyse job/internship descriptions for suspicious patterns.
2. Detect misleading salary claims, unrealistic opportunities and fraudulent requirements.
3. Assess the risk of a recruitment posting.
4. Generate understandable explanations.
5. Provide an accessible interface.

**Objective:** "Build a trained AI model that helps students and job seekers identify potentially fraudulent recruitment opportunities before applying."

→ **Plan impact:** the PS is **posting-centric**. Postings must be first-class in the training data, the evaluation and the demo. Conversation and early-warning analysis is our extension on top of the PS, not a replacement for it. The schema has an `explanation` field (item 4). Salary and requirement anomalies are tactics: `unrealistic_pay`, `fee_or_deposit`, `no_real_selection`, `vague_role` (item 2).

## Mandatory use of Adaption (V)
- Data: "**Adaptive Data** to transform raw files into a training dataset, **or Invent-a-Dataset** to generate a dataset".
- Training: "**AutoScientist** to train their own model".
- Solution: a working app or prototype that **uses the trained model**.
- Demo: "explain how the dataset and trained model contribute to solving the problem".
- Core rule: "meaningful use of Adaption for dataset preparation or generation and model training. Simply integrating an existing third-party AI API without training… will not satisfy this requirement."

→ The trained model **must** be in the live product path. The baseline and the rules can only be fallbacks or safety floors.

## Submission contents (V)
Team and member details · project title and the challenge addressed · problem and solution · **dataset details and how it was prepared/generated** · **explanation of training on Adaption** · **source repository + run instructions** · **working demo or recorded walkthrough** · **results, limitations, real-world usefulness**.

## Prizes (V; sponsor terms apply)
- Winner and two runners-up (Adaption credits of $1,000 per member, plus swag).
- **Best Use of Adaption: $100**, for "the most effective and meaningful use of Adaption's platform".
- **Adaption Leaderboard Prize: $200**, for reaching **#1 on any Adaption domain leaderboard at any point during the 48 h**. The SDK has **no leaderboard API**; the leaderboard terms are not public (**U**). Ask in the event channel: how runs are entered, which domains exist, whether public weights are required.

## Strategy for Best Use of Adaption
Use **both** data products in a way that matters, plus AutoScientist:
1. **Adaptive Data on real raw files.** EMSCAD training-split postings (real) are turned into SFT rows. Our label is fixed by the ground truth, and grounding QC runs afterwards.
2. **Invent-a-Dataset** for data that does not exist publicly: Hinglish posts and chats, hard negatives, insufficient-info cases.
3. **AutoScientist** SFT, reporting the platform win rate **and** our independent A/B/C evaluation.
4. Optional, if the results justify it: a second, warm-started run driven by error analysis.
5. Optional: publish the dataset to Hugging Face through `datasets.publish` (the event allows publishing; check licences first, and exclude EMSCAD-derived rows if their terms are unclear).

## Unknown (U), to ask in the event channel
Judging criteria and weights · leaderboard entry mechanics · whether pre-existing code is allowed (we disclose the teammate's baseline in the README either way) · AI-assisted coding policy · credits per team.
