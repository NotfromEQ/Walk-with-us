const allEntries = Array.isArray(window.WALK_WITH_US_DATA) ? window.WALK_WITH_US_DATA : [];
const featuredEntries = allEntries
  .filter(entry => entry.term && entry.thaiGloss)
  .map(entry => ({ entry, order: Math.random() }))
  .sort((left, right) => left.order - right.order)
  .map(item => item.entry);
const searchInput = document.getElementById("search");
const results = document.getElementById("results");
const summary = document.getElementById("result-summary");
const queueKey = "walk-with-us-community-queue";
const startListeningButton = document.getElementById("start-listening");
const stopListeningButton = document.getElementById("stop-listening");
const voiceStatus = document.getElementById("voice-status");
const southernTranscript = document.getElementById("southern-transcript");
const thaiTranslation = document.getElementById("thai-translation");
const speakTranslationButton = document.getElementById("speak-translation");
const modelInput = document.getElementById("model-input");
const runModelButton = document.getElementById("run-model");
const modelOutput = document.getElementById("model-output");
const modelConfidence = document.getElementById("model-confidence");
const modelEvidence = document.getElementById("model-evidence");
const modelMeta = document.getElementById("model-meta");
const recordStart = document.getElementById("record-start");
const recordStop = document.getElementById("record-stop");
const recordStatus = document.getElementById("record-status");
const recordingPreview = document.getElementById("recording-preview");
const recordedTranscript = document.getElementById("recorded-transcript");
const convertRecording = document.getElementById("convert-recording");
let latestTranslation = "";

function escapeHtml(value) {
  return String(value || "").replace(/[&<>'"]/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;","\"":"&quot;"}[char]));
}

function render(query = "") {
  const normalized = query.trim().toLowerCase();
  const matches = allEntries.filter(entry => {
    if (!normalized) return true;
    return [entry.term, entry.thaiGloss, entry.type, entry.partOfSpeech]
      .join(" ").toLowerCase().includes(normalized);
  });
  const visible = normalized ? matches.slice(0, 40) : featuredEntries.slice(0, 24);
  summary.textContent = normalized
    ? `พบ ${matches.length} รายการสำหรับ “${query.trim()}”`
    : `แสดงคำแนะนำ ${visible.length} จากทั้งหมด ${allEntries.length} รายการ`;
  results.innerHTML = visible.map(entry => {
    const gloss = entry.thaiGloss
      ? escapeHtml(entry.thaiGloss)
      : '<span class="missing">ยังไม่มีความหมายไทยกลางที่ตรวจสอบแล้ว</span>';
    return `<article class="entry"><div class="entry-top"><h3 class="term">${escapeHtml(entry.term)}</h3><span class="type">${escapeHtml(entry.partOfSpeech || entry.type || "คำศัพท์")}</span></div><p class="gloss">${gloss}</p></article>`;
  }).join("") || '<p>ไม่พบคำที่ตรงกัน ลองค้นด้วยคำไทยกลางหรือคำภาษาปักษ์ใต้คำอื่น</p>';
}

searchInput.addEventListener("input", event => render(event.target.value));
document.getElementById("clear-search").addEventListener("click", () => { searchInput.value = ""; searchInput.focus(); render(); });

document.getElementById("contribution-form").addEventListener("submit", event => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const item = { term: form.get("term").trim(), gloss: form.get("gloss").trim(), province: form.get("province").trim(), submittedAt: new Date().toISOString() };
  const queue = JSON.parse(localStorage.getItem(queueKey) || "[]");
  queue.push(item);
  localStorage.setItem(queueKey, JSON.stringify(queue));
  event.currentTarget.reset();
  document.getElementById("contribution-status").textContent = "บันทึกคำแนะนำไว้บนอุปกรณ์นี้แล้ว รอผู้รู้ในชุมชนตรวจสอบ";
});

function translateWithGlossary(text) {
  let translated = text.trim();
  const matches = [];
  const usableEntries = allEntries
    .filter(entry => entry.term && entry.thaiGloss)
    .sort((a, b) => b.term.length - a.term.length);

  usableEntries.forEach(entry => {
    if (!translated.includes(entry.term)) return;
    translated = translated.split(entry.term).join(entry.thaiGloss);
    matches.push(`${entry.term} → ${entry.thaiGloss}`);
  });
  return { translated, matches };
}

function levenshtein(left, right) {
  const rows = Array.from({ length: left.length + 1 }, (_, index) => index);
  for (let column = 1; column <= right.length; column += 1) {
    let previous = rows[0];
    rows[0] = column;
    for (let row = 1; row <= left.length; row += 1) {
      const saved = rows[row];
      rows[row] = Math.min(rows[row] + 1, rows[row - 1] + 1, previous + (left[row - 1] === right[column - 1] ? 0 : 1));
      previous = saved;
    }
  }
  return rows[left.length];
}

function runLexiconModel() {
  const text = modelInput.value.trim();
  if (!text) {
    modelOutput.textContent = "กรุณาพิมพ์คำหรือประโยคภาษาใต้ก่อน";
    modelOutput.classList.add("empty");
    modelMeta.hidden = true;
    return;
  }
  const entries = allEntries.filter(entry => entry.term && entry.thaiGloss).sort((a, b) => b.term.length - a.term.length);
  let output = text;
  const evidence = [];
  entries.forEach(entry => {
    if (!output.includes(entry.term)) return;
    output = output.split(entry.term).join(entry.thaiGloss);
    evidence.push({ term: entry.term, gloss: entry.thaiGloss, score: 1, label: "ตรงคำ" });
  });
  output.split(/([\s,.!?;:]+)/).filter(token => token.trim()).forEach(token => {
    if (evidence.some(item => item.gloss === token)) return;
    let best = null;
    entries.forEach(entry => {
      if (token.length < 3) return;
      const score = 1 - levenshtein(token, entry.term) / Math.max(token.length, entry.term.length);
      if (score >= .72 && (!best || score > best.score)) best = { entry, score };
    });
    if (!best) return;
    output = output.replace(token, best.entry.thaiGloss);
    evidence.push({ term: token, gloss: best.entry.thaiGloss, score: best.score, label: "ใกล้เคียง" });
  });
  const average = evidence.length ? evidence.reduce((sum, item) => sum + item.score, 0) / evidence.length : 0;
  const tokenCount = text.split(/\s+/).filter(Boolean).length;
  const confidence = Math.round((average * .7 + Math.min(1, evidence.length / tokenCount) * .3) * 100);
  modelOutput.textContent = output;
  modelOutput.classList.remove("empty");
  modelMeta.hidden = false;
  modelConfidence.textContent = evidence.length ? `ความมั่นใจ ${confidence}%` : "ยังไม่พบคำที่โมเดลรู้จัก";
  modelEvidence.textContent = evidence.length
    ? `หลักฐาน: ${evidence.map(item => `${item.term} → ${item.gloss} (${item.label})`).join(" · ")}`
    : "ส่งคำนี้ให้ชุมชนช่วยยืนยัน เพื่อเพิ่มข้อมูลฝึกได้";
}

runModelButton.addEventListener("click", runLexiconModel);
modelInput.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") runLexiconModel();
});

let captureRecorder;
let capturedAudio = [];

recordStart.addEventListener("click", async () => {
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
    recordStatus.textContent = "เบราว์เซอร์นี้ไม่รองรับการบันทึกเสียง ลองเปิดผ่าน Chrome หรือ Edge บน HTTPS";
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    capturedAudio = [];
    captureRecorder = new MediaRecorder(stream);
    captureRecorder.ondataavailable = event => capturedAudio.push(event.data);
    captureRecorder.onstop = () => {
      stream.getTracks().forEach(track => track.stop());
      const clip = new Blob(capturedAudio, { type: captureRecorder.mimeType || "audio/webm" });
      recordingPreview.src = URL.createObjectURL(clip);
      recordingPreview.hidden = false;
      recordStart.disabled = false;
      recordStop.disabled = true;
      recordStatus.textContent = "บันทึกเสียงแล้ว — ฟังซ้ำหรือกรอกข้อความที่ยืนยันแล้วเพื่อแปลงคำ";
    };
    captureRecorder.start();
    recordStart.disabled = true;
    recordStop.disabled = false;
    recordStatus.textContent = "กำลังบันทึกเสียง…";
  } catch {
    recordStatus.textContent = "ไม่สามารถเปิดไมโครโฟนได้ กรุณาอนุญาตการใช้ไมโครโฟน";
  }
});

recordStop.addEventListener("click", () => {
  if (captureRecorder?.state === "recording") captureRecorder.stop();
});

convertRecording.addEventListener("click", () => {
  modelInput.value = recordedTranscript.value;
  runLexiconModel();
  document.getElementById("model-title").scrollIntoView({ behavior: "smooth", block: "start" });
});

function showVoiceResult(transcript) {
  const cleanTranscript = transcript.trim();
  if (!cleanTranscript) return;
  const result = translateWithGlossary(cleanTranscript);
  latestTranslation = result.translated;
  southernTranscript.textContent = cleanTranscript;
  southernTranscript.classList.remove("empty");
  thaiTranslation.textContent = result.matches.length
    ? `${result.translated}  (${result.matches.join(", ")})`
    : `${result.translated}  — ยังไม่พบคำในพจนานุกรมที่ตรงกัน`;
  thaiTranslation.classList.remove("empty");
  speakTranslationButton.disabled = false;
}

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (!SpeechRecognition) {
  startListeningButton.disabled = true;
  voiceStatus.textContent = "เบราว์เซอร์นี้ยังไม่รองรับการรู้จำเสียง ลองเปิดผ่าน Chrome หรือ Edge";
} else {
  const recognition = new SpeechRecognition();
  recognition.lang = "th-TH";
  recognition.interimResults = true;
  recognition.continuous = false;
  let finalTranscript = "";

  startListeningButton.addEventListener("click", () => {
    finalTranscript = "";
    recognition.start();
  });
  stopListeningButton.addEventListener("click", () => recognition.stop());
  recognition.onstart = () => {
    startListeningButton.disabled = true;
    stopListeningButton.disabled = false;
    voiceStatus.textContent = "กำลังฟัง… พูดประโยคสั้น ๆ ได้เลย";
  };
  recognition.onresult = event => {
    let interimTranscript = "";
    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      const text = event.results[index][0].transcript;
      if (event.results[index].isFinal) finalTranscript += text;
      else interimTranscript += text;
    }
    const heard = finalTranscript || interimTranscript;
    if (heard) {
      southernTranscript.textContent = heard;
      southernTranscript.classList.remove("empty");
    }
  };
  recognition.onend = () => {
    startListeningButton.disabled = false;
    stopListeningButton.disabled = true;
    if (finalTranscript) {
      showVoiceResult(finalTranscript);
      voiceStatus.textContent = "ประมวลผลข้อความแล้ว ลองกดฟังเสียงไทยกลางได้";
    } else {
      voiceStatus.textContent = "ยังจับข้อความไม่ได้ ลองกดเริ่มฟังและพูดใกล้ไมโครโฟนอีกครั้ง";
    }
  };
  recognition.onerror = event => {
    const messages = {
      "not-allowed": "ยังไม่ได้อนุญาตไมโครโฟน — กดอนุญาตในเบราว์เซอร์แล้วลองใหม่",
      "no-speech": "ไม่ได้ยินเสียงพูด ลองใหม่อีกครั้ง",
      "network": "ระบบรู้จำเสียงต้องเชื่อมต่ออินเทอร์เน็ตในเบราว์เซอร์นี้"
    };
    voiceStatus.textContent = messages[event.error] || `เกิดข้อผิดพลาด: ${event.error}`;
  };
}

speakTranslationButton.addEventListener("click", () => {
  if (!latestTranslation || !("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(latestTranslation);
  utterance.lang = "th-TH";
  utterance.rate = 0.9;
  window.speechSynthesis.speak(utterance);
});

render();
