# CaLLMe Champ: The Hackathon on AI in Small Spaces · Sat 5 Dec 2026 · Room 1S, Politecnico di Torino
Sources:
- Event page: https://www.eventbrite.it/e/callme-champ-the-hackathon-on-ai-in-small-spaces-tickets-2005006497407 (read 2026-11-28)
- **Kick-off slides, photographed 5 Dec 11:33–11:38** (`docs/kickoff-photos/`), checked against the **organisers' decks** in the Drive folder "Challenges & Scoring Criteria" (link shared by the organisers with the participants). Everything in "word for word" below is copied from those.

Team **Token Mafia**: Arif (Fakrul Islam), Uluhan Simsek, Ayşe Naz Karakuyu.
(Our other team at this event, **Token Mafia 01**: Hamid, Shayaan, Maryam Bahramnejad. Teams are capped at 3.)

Organisers: MALTO, IEEE-HKN Mu Nu Chapter, Focoos AI. Keynote: Fabio Cermelli (Focoos AI CTO).

## Deliverables and deadlines (from STRATEGY.md; confirm with the organisers)
| What | Format / limit | Due |
|---|---|---|
| Slides | not stated on the slides we photographed | **15:30** (coding stops); our deadline 15:15 |
| Final jury pitch | length not stated | 16:00 |
| Code / repo / demo | not stated | not stated |

## Judging criteria (word for word, with weights) · "Four criteria, 90 points"
"Each criterion is judged on three bands: low, medium, high."

### 1 · Efficiency · 30 points
*"Does it run well on an edge device your targeted user could actually buy?"*
Answer these:
1. Which device and workload do you assume?
2. Against a baseline, how much did you save in cost, peak memory or latency? E.g. count tokens across all model calls if you use LLMs.
3. Which optimisation did you use, and what did it cost in output quality?
4. At the expected number of tasks per day, is it practical in waiting time and money?

| Band | Points | Description |
|---|---|---|
| Low | 1–9 | Claims it is efficient, with no numbers, baseline or realistic device |
| Medium | 10–21 | Device, workload and some estimates, but only part of the picture |
| High | 22–30 | Measured against a baseline on an affordable device, trade-offs explained |

### 2 · Technical Quality · 20 points
*"Are the right models doing the right jobs?"*
Answer these:
1. Which models and methods did you choose, and why do they fit their task? Briefly describe your pipeline.
2. What runs locally, what needs an external service, and what still works offline? Aim to run almost everything on-device.
3. Walk through one realistic edge case: how do you detect a wrong or uncertain output, and what happens next?

| Band | Points | Description |
|---|---|---|
| Low | 1–6 | No clear pipeline; key steps depend on the cloud |
| Medium | 7–14 | Pipeline explained; edge case or offline story incomplete |
| High | 15–20 | Clear pipeline, almost fully on-device, robust to failures |

### 3 · Presentation · 20 points
*"Can we follow one example from problem to outcome?"*
Answer these:
1. Can the audience follow one concrete example from start to finish?
2. Is your value proposition clear enough? Have you fully taken into account users' needs?
3. Which results have you actually observed, and which do you only expect?
4. Why did you make your main design choice?

| Band | Points | Description |
|---|---|---|
| Low | 1–6 | A list of features; value and users' needs unclear |
| Medium | 7–14 | Clear example, but the value or the evidence is fuzzy |
| High | 15–20 | Clear value for real users, one example end to end, honest results |

### 4 · Novelty & Impact · 20 points
*"Why would someone switch to this? What value does it bring?"*
Answer these:
1. What do your users rely on today, and how is your approach different?
2. Which difference should give them a better outcome, and why?
3. Is the gain worth the cost and effort of switching?

| Band | Points | Description |
|---|---|---|
| Low | 1–6 | Called "novel", with no view of how users cope today |
| Medium | 7–14 | Alternative named, but the added value is vague |
| High | 15–20 | Clear added value over today's option, worth the switch |

### "Before you pitch · Ask yourself"
- **Efficiency:** Can a real device actually run it?
- **Technical quality:** Is your pipeline worth it? Does it look robust?
- **Presentation:** Is your value clear, with one example end to end?
- **Novelty & impact:** What value do you add over today's alternative?

### Bonus
- **"VLM · Bonus points: Put a vision-language model in the loop and earn extra points."** (Health track slide.) The Learning deck's speaker notes say the same: "a vision-language model in the loop earns extra points". Not known: how many points, and whether it also applies to Sustainability. 90 points are listed; the remaining 10 (if the total is 100) may be this bonus. **Ask.**
- Event page: bonus for running models locally on your own machine.

### Reference: "A VLM starter pipeline" (organisers' Colab, for prototyping only)
"An open model on Colab's free GPU, from text to images":
01 Serve Qwen3-4B with vLLM, behind an OpenAI-style API · 02 Structure: Force JSON answers that always parse · 03 Measure: Tokens per second, plus a 20–50 example test set · 04 See: Swap in Qwen3-VL-4B for images or video frames · 05 Show: Wrap it in a Gradio demo for the jury.
"Colab is for prototyping: your final solution should run on an edge device."
Link: (the organisers' Colab link: on their Scoring Criteria deck, slide 8) (view-only: File › Save a copy in Drive, then Runtime › Change runtime type › T4 GPU).

Official decks (Drive folder "Challenges & Scoring Criteria", shared by the organisers): (link shared by the organisers with the participants) · Scoring Criteria.pptx · HKN Challange Learning & Education.pptx · MALTO Challange Healthcare.pptx (its last slide is the Sustainability track intro; no Sustainability idea slides exist in the folder).

## Yes/no checks the jury ticks
None given as yes/no. Each track lists what "a strong proposal explains" and three must-haves ("Got a better idea? Bring it."), below. Treat those as checks.

## Tracks (word for word)

### The Learning track (HKN-IEEE, Mu Nu Chapter)
**"How could local AI turn students from spectators into protagonists of their own learning?"**
Techniques to build on: Active recall · Spaced repetition · Feynman technique · Learning by doing.
A strong proposal explains:
- **Who benefits:** The students your solution is for, and the study moment it changes.
- **What makes it active:** How the student does the thinking, instead of reading a ready-made answer.
- **Why local matters:** Notes, answers and habits stay private, on models an ordinary laptop can run.

The problem: **"The work gets done. The concepts don't stick."**
- Passive learning: One question is enough to get a summary, a solution or a fully worked exercise. It is easy to become a spectator of your own study.
- Constant distractions: Notifications, social media and a phone always within reach lower concentration and, with it, the quality of study.
- The opportunity: A generic chatbot gives everyone the same answer. An application can adapt to the level and the mistakes of each student.

Three ideas to get you started:
1. **An AI that asks instead of answering:** You explain. The AI finds the gaps and asks follow-up questions. (Detail: The student explains a topic in simple words, as in the Feynman technique. The AI looks for gaps, asks follow-up questions and proposes new exercises based on the mistakes it notices. Who benefits: students who want to check they really understand a topic before an exam. Why run it locally: notes, answers and learning history never leave the device. How it could work: Explain in simple words › Spot the gaps › Ask follow-up questions › Exercises from mistakes. Beyond a chatbot: unlike a generic chatbot, the tutor keeps track of each student's weak points over time and builds the next questions on them.)
2. **Practice from your own notes:** A photo of your notes becomes quizzes and flashcards. (Detail: A photo of handwritten notes, a textbook page or a whiteboard becomes quizzes, flashcards and exercises. Spaced repetition, points and challenges keep students coming back. Who benefits: students revising for an exam, alone or sharing quizzes with classmates. Why run it locally: personal notes, answers and study habits stay on the student's laptop. How it could work: Photo of your notes › Read the content › Quizzes and flashcards › Practise, repeat, share. Speaker notes: "testing yourself beats rereading. The hard part is reading imperfect photos on an ordinary laptop.")
3. **Studying without distractions:** An assistant that protects your focus and times your breaks. (Detail: A study assistant adds a short pause before social media opens, notices through the webcam when you leave the desk or keep looking away, and suggests a break at the right moment. Who benefits: students who lose focus to notifications, social media and a phone within reach. Why run it locally: the vision model runs on the laptop: no video is recorded or sent anywhere. How it could work: Webcam and app activity › Spot distractions › Pause or confirm › Suggest a break. The hard part: "Rely on observable behaviour instead of claiming to measure attention, and keep CPU and battery use low.")

"These are only ideas. Pick one, remix it, or propose your own, as long as it tackles a learning-related problem. Novelty is part of the evaluation."
Got a better idea? Any task works, as long as it:
- Tackles a real learning or studying problem
- Makes the student active, not a spectator
- Runs almost entirely on the student's own device
"NOVELTY COUNTS: Original ideas are welcome: novelty is part of the evaluation."

### The Health track ("Task ideas by MALTO")
**"How could local AI support health, or make an everyday task more accessible?"** Settings: Hospitals · Homes · Community settings.
A strong proposal explains:
- **Who benefits:** The people your solution is for, and the moment it helps them.
- **What runs on-device:** Can you handle all the workload on an edge device with your pipeline?
- **Why local matters:** Privacy, working offline, predictable latency…

Ideas:
1. **Sign language to speech:** A camera recognises sign language and turns it straight into spoken words, so deaf and hearing people can talk without always relying on an interpreter. Who benefits: deaf and hearing people in hospitals, schools, workplaces and public services. Why local: video and sensitive conversations never leave the device, so people can speak freely. Aim for: spoken language, not only text on a screen. Pipeline: Camera video › Recognise signs (VLM) › Build the sentence › Speak it aloud. All on the device. *VLM bonus points: a vision-language model can read signs straight from video frames, using hand shape, face and motion to produce whole sentences.*
2. **Offline eye screening:** A health worker photographs the back of the eye with a phone-mounted retinal camera. A model on the phone flags signs of diabetic retinopathy that need a specialist. Who benefits: patients and health workers at clinics with little access to eye specialists. Why local: no image upload, and it works on a poor connection: the referral is discussed while the patient is still there. Inspired by: a community screening study in Mumbai. Pipeline: Retinal photo › On-phone analysis (VLM) › Flag retinopathy › Refer on the spot. *VLM bonus points: go beyond a yes/no label: a VLM can point to what it sees and explain the finding in plain words.*
3. **Everyday sound alerts:** A local audio model recognises sounds at home, such as a knock or a microwave beep, and shows the label on a smartwatch, which vibrates. Who benefits: people who are deaf or hard of hearing, deciding where to turn their attention. Why local: works when the internet is down; the clip is discarded, so private conversations are never stored. Inspired by: SoundWatch, University of Washington. Pipeline: Microphone › Classify the sound › Label + time on watch › Discard the clip. The hard part: overlapping sounds: telling a knock at the door apart while the TV is on.

Got a better idea? Any task works, as long as it:
- Tackles a real health or accessibility need
- Runs almost entirely on an edge device its users could buy
- Brings clear value over what users do today
- VLM bonus points: Put a vision-language model in the loop and earn extra points.

### The Sustainability track
**"Where do we waste energy without noticing, and how could local AI help us waste less?"** Settings: Campus · Homes · Mobility.
A strong proposal explains:
- **Who saves:** The people or the building it is for, and the moment it helps them.
- **How much:** An estimate of the energy saved, in kWh, euro or CO₂, and how you got it.
- **Why local matters:** A solution that wastes little itself: a small model, short answers, on-device.
No idea slides were given for Sustainability (only this intro slide, in both the photos and the Drive decks).

## Criteria → proof map (fill after the idea pick)
| Criterion | Pts | Slide | Demo moment |
|---|---|---|---|
| Efficiency | 30 | Device + workload; baseline vs ours (latency, peak RAM, tokens/day); optimisation and its quality cost; tasks/day practical? | Live on the laptop with Wi-Fi off; numbers on screen |
| Technical Quality | 20 | Pipeline: which model does which job and why; robustness (failure cases) | Show one failure handled |
| Presentation | 20 | One user, one example from problem to outcome; observed vs expected results; main design choice | The demo is that one example |
| Novelty & Impact | 20 | What users rely on today; our difference; worth switching? | Side by side with today's option |
| VLM bonus | ? | Where the VLM sits in the loop | Show it reading a frame |
| Local bonus | ? | Everything on-device | Wi-Fi off |

## Questions still open (ask the organisers now)
1. (Answered: the Technical Quality slide is in the Drive deck, copied above.)
2. 90 points are listed: is the VLM bonus the other 10? Does it apply to every track?
3. Deliverables: slides format, repo required? Pitch length and Q&A?
4. (Answered 5 Dec ~12:15, told to Arif: **yes, code written before today is allowed.**)
5. Must we pick one track, and do we tell them which?
