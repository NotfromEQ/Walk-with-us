# Walk With Us — Community-Verified Cultural Heritage & Dialect AI

> **"AI amplifies the storyteller. It never replaces them."**

**Walk With Us** is an end-to-end cultural tourism and heritage preservation platform designed to capture, transcribe, and translate local stories and regional dialects into a verified **Human Map**. By integrating a **Human-in-the-Loop (HITL)** verification workflow with local elders and community leaders, the system ensures cultural accuracy and prevents AI hallucination[cite: 1, 2].

![System Concept](assets/concept-flow.png)

---

## Project Status (Prototype & Architecture Ready)
* **Frontend / UX Prototype:** Live interactive prototype built on **Lovable** demonstrating the story capture, verification, and map exploration workflows.
* Prototype Link -> https://story-walk-legacy.lovable.app
* **AI & Training Pipeline:** Complete source code ready for acoustic fine-tuning (`wav2vec 2.0`) and hybrid translation. *(Note: Due to hackathon/project timeframe constraints, field data collection from local communities is scheduled as the next phase; the current repository contains the ready-to-train pipeline and evaluation scripts).*

---

## System Architecture & Data Flywheel

The platform operates on a 3-phase **Cultural Data Flywheel**[cite: 2]:

![Data Flywheel](assets/data-flywheel.png)

1. **Phase 1: Multi-Source Data Ingestion**[cite: 2]
   * Captures spoken local narratives via an Audio Capture Prototype alongside a crowdsourced regional lexicon[cite: 2].
   * **Output:** Raw audio dataset and unverified vocabulary pool[cite: 2].
2. **Phase 2: Community Verification (Human-in-the-Loop)**[cite: 2]
   * Local elders, community leaders, and volunteers review transcriptions, spelling, meanings, and dialect pronunciations[cite: 2].
   * **Output:** Verified Cultural Lexicon and "Gold Standard" paired audio-text datasets[cite: 2].
3. **Phase 3: Model Training & Evaluation**[cite: 2]
   * **Hybrid Translation:** Combines verified community lexicons with context-aware translation[cite: 2].
   * **Acoustic Fine-Tuning:** Fine-tunes `wav2vec 2.0` on Gold Standard regional dialect audio[cite: 2].
   * **Evaluation Metrics:** Benchmarked using **Character Error Rate (CER)** and **Hallucination Rate**[cite: 2].

---

## Tech Stack
* **Prototype & UI:** Lovable AI
* **Speech Recognition (ASR):** `wav2vec 2.0` (PyTorch / Hugging Face)[cite: 2]
* **Translation & NLP:** Hybrid Lexicon-Augmented Pipeline[cite: 2]
* **Evaluation:** Character Error Rate (CER) & Hallucination Tracking[cite: 2]

---

## Repository Structure
```text
├── prototype/          # Links and documentation for the Lovable UI prototype
├── pipeline/
│   ├── preprocessing/  # Audio segmentation and lexicon formatting scripts
│   ├── train_asr.py    # Fine-tuning script for wav2vec 2.0
│   └── evaluate.py     # CER and hallucination rate evaluation pipeline
└── assets/             # Architecture diagrams and UI screenshots
