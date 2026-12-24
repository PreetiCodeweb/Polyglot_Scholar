const COMMANDS = [
  { command: "listen", patterns: [/\blisten\b/, /\bread\b/, /\bspeak\b/, /\bplay\b/] },
  { command: "replay", patterns: [/\breplay\b/, /\bagain\b/, /\brepeat\b/] },
  { command: "stop", patterns: [/\bstop\b/, /\bpause\b/, /\bquiet\b/] },
  { command: "mute", patterns: [/\bmute\b/, /\bsilence\b/] },
  { command: "unmute", patterns: [/\bunmute\b/, /\bsound on\b/] },
  { command: "instructions", patterns: [/\binstructions\b/, /\bhow to use\b/, /\bhelp\b/] },
];

export const FEMALE_US_VOICES = ["Samantha", "Ava", "Allison", "Victoria", "Susan", "Nicky"];
export const MALE_VOICES = [
  "Alex",
  "Tom",
  "Aaron",
  "Nathan",
  "Evan",
  "Reed",
  "Eddy",
  "Daniel",
  "Arthur",
  "Oliver",
  "Google UK English Male",
  "Rishi",
  "Aman",
  "Fred",
];

const VOICE_STORAGE_KEY = "polyglot-guide-voice";

export function speechSupported() {
  return typeof window !== "undefined" && Boolean(window.speechSynthesis) && typeof window.SpeechSynthesisUtterance === "function";
}

export function recognitionSupported() {
  if (typeof window === "undefined") return false;
  return Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
}

export function cleanSpokenText(text) {
  return String(text || "")
    .replace(/\$\$[\s\S]*?\$\$/g, " formula ")
    .replace(/\$[^$]+\$/g, " formula ")
    .replace(/\\\[[\s\S]*?\\\]/g, " formula ")
    .replace(/\\\([\s\S]*?\\\)/g, " formula ")
    .replace(/\[\d+(?:\s*[,–-]\s*\d+)*\]/g, " ")
    .replace(/\(\s*\d{4}[a-z]?\s*\)/g, " ")
    .replace(/[*_`#]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

export function buildInstructionScript(instructions) {
  const steps = (instructions || []).map(cleanSpokenText).filter(Boolean);
  if (!steps.length) {
    return "This is a reading guide. Select a paragraph on the left. Then listen for the section, the explanation, and the English translation.";
  }
  return `How to use this guide. ${steps.join(" ")}`;
}

export function buildExplanationScript(explanation) {
  if (!explanation) return "";
  const section = cleanSpokenText(explanation.section) || "this part of the paper";
  const doing = cleanSpokenText(explanation.explanation);
  const english = explanation.already_english
    ? "This passage is already in English."
    : cleanSpokenText(explanation.english_text);
  const parts = [`This is the ${section} section.`];
  if (doing) parts.push(`What this part is doing. ${doing}`);
  if (english) parts.push(`English translation. ${english}`);
  return parts.join(" ");
}

function voiceLang(voice) {
  return String(voice?.lang || "")
    .toLowerCase()
    .replace("_", "-");
}

function matchesPreferredName(voice, preferredName) {
  const name = String(voice?.name || "");
  const pattern = new RegExp(`\\b${preferredName}\\b`, "i");
  return pattern.test(name);
}

function accentLabel(lang) {
  const value = String(lang || "")
    .toLowerCase()
    .replace("_", "-");
  if (value.startsWith("en-us")) return "English (US)";
  if (value.startsWith("en-gb")) return "English (UK)";
  if (value.startsWith("en-in")) return "English (India)";
  if (value.startsWith("en-au")) return "English (Australia)";
  return "English";
}

function firstInstalledVoice(voices, names) {
  for (const preferredName of names) {
    const voice = voices.find((item) => matchesPreferredName(item, preferredName));
    if (voice) {
      return {
        name: preferredName,
        voiceName: voice.name,
        lang: voice.lang,
        label: `${accentLabel(voice.lang)}: ${preferredName}`,
      };
    }
  }
  return null;
}

export function listGuideVoices() {
  if (!speechSupported()) return [];
  const voices = window.speechSynthesis.getVoices() || [];
  const englishVoices = voices.filter((voice) => voiceLang(voice).startsWith("en"));
  const usVoices = englishVoices.filter((voice) => voiceLang(voice).startsWith("en-us"));
  return [firstInstalledVoice(usVoices, FEMALE_US_VOICES), firstInstalledVoice(englishVoices, MALE_VOICES)].filter(Boolean);
}

export function loadSavedGuideVoice() {
  try {
    return localStorage.getItem(VOICE_STORAGE_KEY) || "";
  } catch {
    return "";
  }
}

export function saveGuideVoice(name) {
  try {
    if (name) localStorage.setItem(VOICE_STORAGE_KEY, name);
  } catch {
    // Ignore storage failures; the in-memory choice still applies.
  }
}

export function resolveGuideVoice(preferredName) {
  const available = listGuideVoices();
  if (!available.length) return null;
  const saved = preferredName || loadSavedGuideVoice();
  const chosen =
    available.find((item) => item.name === saved) ||
    available.find((item) => item.name === "Samantha") ||
    available[0];
  const voices = window.speechSynthesis.getVoices() || [];
  return voices.find((voice) => voice.name === chosen.voiceName) || null;
}

export function onGuideVoicesChanged(callback) {
  if (!speechSupported()) return () => {};
  const handler = () => callback(listGuideVoices());
  window.speechSynthesis.addEventListener("voiceschanged", handler);
  handler();
  return () => window.speechSynthesis.removeEventListener("voiceschanged", handler);
}

let resumeTimer = null;

function clearResumeTimer() {
  if (resumeTimer) {
    clearInterval(resumeTimer);
    resumeTimer = null;
  }
}

export function stopSpeaking() {
  clearResumeTimer();
  if (speechSupported()) window.speechSynthesis.cancel();
}

export function speakText(text, { onStart, onEnd, onError, voiceName } = {}) {
  const spoken = cleanSpokenText(text);
  if (!spoken) {
    onError?.(new Error("There is nothing to speak yet."));
    return false;
  }
  if (!speechSupported()) {
    onError?.(new Error("Speech is not available in this browser. You can still read the guide."));
    return false;
  }

  stopSpeaking();
  try {
    const utterance = new SpeechSynthesisUtterance(spoken);
    utterance.lang = "en-US";
    utterance.rate = 1;
    const voice = resolveGuideVoice(voiceName);
    if (voice) {
      utterance.voice = voice;
      utterance.lang = voice.lang || "en-US";
    }
    utterance.onstart = () => onStart?.();
    utterance.onend = () => {
      clearResumeTimer();
      onEnd?.();
    };
    utterance.onerror = (event) => {
      clearResumeTimer();
      if (event?.error === "interrupted" || event?.error === "canceled") {
        onEnd?.();
        return;
      }
      onError?.(new Error("Speech playback failed. You can still read the guide."));
    };
    window.speechSynthesis.speak(utterance);
  } catch (err) {
    clearResumeTimer();
    onError?.(new Error("Speech is not available in this browser. You can still read the guide."));
    return false;
  }
  resumeTimer = setInterval(() => {
    if (!window.speechSynthesis.speaking) {
      clearResumeTimer();
      return;
    }
    window.speechSynthesis.resume();
  }, 4000);
  return true;
}

export function matchGuideCommand(transcript) {
  const text = String(transcript || "").toLowerCase();
  const match = COMMANDS.find((item) => item.patterns.some((pattern) => pattern.test(text)));
  return match?.command || "";
}

export function startGuideCommands({ onCommand, onError, onEnd } = {}) {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) {
    onError?.(new Error("Voice commands are not available in this browser. Use the buttons instead."));
    return null;
  }
  const recognition = new Recognition();
  recognition.lang = "en-US";
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;
  recognition.onresult = (event) => {
    const transcript = event.results?.[0]?.[0]?.transcript || "";
    const command = matchGuideCommand(transcript);
    if (command) onCommand?.(command, transcript);
    else onError?.(new Error(`Heard "${transcript}". Try listen, replay, stop, or mute.`));
  };
  recognition.onerror = (event) => {
    if (event?.error === "aborted" || event?.error === "no-speech") {
      onEnd?.();
      return;
    }
    if (event?.error === "not-allowed") {
      onError?.(new Error("Microphone permission was denied. Use the Listen, Replay, Stop, and Mute buttons."));
      return;
    }
    onError?.(new Error("Voice commands failed. Use the buttons instead."));
  };
  recognition.onend = () => onEnd?.();
  recognition.start();
  return recognition;
}
