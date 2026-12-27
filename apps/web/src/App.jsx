import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "./api";
import { BrandMark, Icon } from "./icons";
import {
  buildExplanationScript,
  buildInstructionScript,
  listGuideVoices,
  loadSavedGuideVoice,
  onGuideVoicesChanged,
  recognitionSupported,
  saveGuideVoice,
  speakText,
  speechSupported,
  startGuideCommands,
  stopSpeaking,
} from "./voice";

const TABS = [
  { id: "Research", icon: "research" },
  { id: "Discover", icon: "discover" },
  { id: "Library", icon: "library" },
  { id: "History", icon: "history" },
];

const LANGUAGE_NAMES = {
  en: "English",
  es: "Spanish",
  hi: "Hindi",
  bn: "Bengali",
  zh: "Chinese",
  fr: "French",
  de: "German",
  ja: "Japanese",
  ko: "Korean",
  ar: "Arabic",
  pt: "Portuguese",
};

async function waitForJob(jobId) {
  if (!jobId) return { status: "done" };
  for (let i = 0; i < 180; i += 1) {
    const job = await api.job(jobId);
    if (job.status === "done" || job.status === "error") return job;
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  throw new Error("Job timed out");
}

function languageLabel(code) {
  if (!code) return "Unknown language";
  return LANGUAGE_NAMES[code] || code;
}

function formatDate(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

function AnswerBox({ boxRef, question, answer, citations, messages, waiting, error, emptyHint }) {
  const turns = messages?.length
    ? messages
    : question || answer
      ? [
          question ? { id: "question", role: "user", content: question, citations: [] } : null,
          answer ? { id: "answer", role: "assistant", content: answer, citations: citations || [] } : null,
        ].filter(Boolean)
      : [];

  return (
    <article className="answer-box" ref={boxRef}>
      <p className="page-kicker">Answer</p>
      {waiting ? <p className="brief">Working on the answer…</p> : null}
      {error ? <p className="banner error">{error}</p> : null}
      {turns.map((message) => (
        <div className="answer-turn" key={message.id}>
          <p className="brief-role">{message.role === "assistant" ? "Answer" : "Question"}</p>
          <p className="brief">{message.content}</p>
          {(message.citations || []).map((cite) => (
            <p className="cite" key={`${message.id}-${cite.id}`}>
              [{cite.id}] {cite.paper_title} / {cite.section}: {cite.quote}
            </p>
          ))}
        </div>
      ))}
      {!waiting && !error && !turns.length ? <p className="meta-line">{emptyHint}</p> : null}
    </article>
  );
}

function ComparisonTable({ rows }) {
  if (!rows?.length) return null;
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Paper</th>
            <th>Language</th>
            <th>Year</th>
            <th>Method</th>
            <th>Dataset</th>
            <th>Metric</th>
            <th>Limitation</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, idx) => (
            <tr key={`${row.paper}-${idx}`}>
              <td>{row.paper}</td>
              <td>{row.original_language}</td>
              <td>{row.year}</td>
              <td>{row.method}</td>
              <td>{row.dataset}</td>
              <td>{row.metric}</td>
              <td>{row.limitation}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ReadingGuide({ paperId, onBack }) {
  const [guide, setGuide] = useState(null);
  const [selectedId, setSelectedId] = useState("");
  const [explanation, setExplanation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [explaining, setExplaining] = useState(false);
  const [error, setError] = useState("");
  const [muted, setMuted] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [listening, setListening] = useState(false);
  const [voiceNote, setVoiceNote] = useState("");
  const [guideVoices, setGuideVoices] = useState(() => listGuideVoices());
  const [voiceName, setVoiceName] = useState(() => loadSavedGuideVoice() || "Samantha");
  const [pageIndex, setPageIndex] = useState(0);
  const lastScriptRef = useRef("");
  const recognitionRef = useRef(null);
  const canSpeak = speechSupported();
  const canCommand = recognitionSupported();

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError("");
    setPageIndex(0);
    api
      .guide(paperId)
      .then((data) => {
        if (!cancelled) setGuide(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [paperId]);

  useEffect(() => {
    return () => {
      stopSpeaking();
      recognitionRef.current?.stop?.();
    };
  }, []);

  useEffect(() => {
    return onGuideVoicesChanged((voices) => {
      setGuideVoices(voices);
      setVoiceName((current) => {
        if (voices.some((voice) => voice.name === current)) return current;
        const fallback = voices.find((voice) => voice.name === "Samantha") || voices[0];
        return fallback?.name || current;
      });
    });
  }, []);

  function currentScript() {
    if (explanation) return buildExplanationScript(explanation);
    return buildInstructionScript(guide?.instructions);
  }

  function playScript(script) {
    if (muted) {
      setVoiceNote("Voice is muted. Unmute to listen.");
      return;
    }
    const spoken = script || currentScript();
    lastScriptRef.current = spoken;
    setVoiceNote("");
    const started = speakText(spoken, {
      voiceName,
      onStart: () => setSpeaking(true),
      onEnd: () => setSpeaking(false),
      onError: (err) => {
        setSpeaking(false);
        setVoiceNote(err.message);
      },
    });
    if (!started) setSpeaking(false);
  }

  function stopPlayback() {
    stopSpeaking();
    setSpeaking(false);
  }

  function toggleMute() {
    setMuted((current) => {
      const next = !current;
      if (next) {
        stopSpeaking();
        setSpeaking(false);
        setVoiceNote("Voice muted.");
      } else {
        setVoiceNote("");
      }
      return next;
    });
  }

  function runGuideCommand(command) {
    if (command === "stop") {
      stopPlayback();
      setVoiceNote("Stopped.");
      return;
    }
    if (command === "mute") {
      if (!muted) toggleMute();
      return;
    }
    if (command === "unmute") {
      if (muted) toggleMute();
      return;
    }
    if (command === "instructions") {
      playScript(buildInstructionScript(guide?.instructions));
      return;
    }
    if (command === "replay") {
      playScript(lastScriptRef.current || currentScript());
      return;
    }
    playScript(currentScript());
  }

  function toggleVoiceCommands() {
    if (listening) {
      recognitionRef.current?.stop?.();
      setListening(false);
      return;
    }
    setVoiceNote("Listening for listen, replay, stop, or mute.");
    const recognition = startGuideCommands({
      onCommand: (command) => {
        setVoiceNote(`Heard: ${command}`);
        runGuideCommand(command);
      },
      onError: (err) => setVoiceNote(err.message),
      onEnd: () => {
        setListening(false);
        recognitionRef.current = null;
      },
    });
    if (recognition) {
      recognitionRef.current = recognition;
      setListening(true);
    }
  }

  async function selectPassage(block) {
    if (!block?.text) return;
    stopPlayback();
    setSelectedId(block.id);
    setExplaining(true);
    setError("");
    try {
      const data = await api.explainPassage(paperId, block.text, block.id);
      setExplanation(data);
      setVoiceNote("Explanation ready. Click Listen to hear it.");
    } catch (err) {
      setError(err.message);
    } finally {
      setExplaining(false);
    }
  }

  const fallbackBlocks = guide?.fallback_sections || [];
  const pages = guide?.pages || [];
  const page = pages[pageIndex] || pages[0];

  return (
    <section className="guide">
      <div className="guide-toolbar">
        <div className="guide-toolbar-copy">
          <button className="btn btn-ghost" onClick={onBack}>
            <Icon name="back" size={16} />
            Back to library
          </button>
          <h2>{guide?.english_title || "Reading guide"}</h2>
          <p className="meta-line">
            Original language {languageLabel(guide?.language)} · {pages.length || 0} {pages.length === 1 ? "page" : "pages"}
          </p>
        </div>
        {pages.length ? (
          <div className="page-nav">
            <button className="btn btn-ghost" type="button" disabled={pageIndex <= 0} onClick={() => setPageIndex((n) => Math.max(0, n - 1))}>
              Previous
            </button>
            <span className="mono">
              Page {Math.min(pageIndex + 1, pages.length)} of {pages.length}
            </span>
            <button
              className="btn btn-ghost"
              type="button"
              disabled={pageIndex >= pages.length - 1}
              onClick={() => setPageIndex((n) => Math.min(pages.length - 1, n + 1))}
            >
              Next
            </button>
          </div>
        ) : null}
      </div>

      <div className="guide-steps">
        <div>
          <p className="page-kicker">How to use this guide</p>
          <ol>
            {(guide?.instructions || [
              "This is a reading guide for this paper.",
              "Select any sentence or paragraph on the left.",
              "The right panel will name the section, explain what that part is doing, and show the English translation.",
            ]).map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </div>
        <div>
          <div className="guide-voice" data-voice-scope="reading-guide">
            <button className="btn btn-primary" type="button" onClick={() => playScript(currentScript())} disabled={!canSpeak || muted}>
              <Icon name="listen" size={16} />
              Listen
            </button>
            <button className="btn btn-secondary" type="button" onClick={() => playScript(lastScriptRef.current || currentScript())} disabled={!canSpeak || muted}>
              Replay
            </button>
            <button className="btn btn-ghost" type="button" onClick={stopPlayback} disabled={!speaking}>
              Stop
            </button>
            <button className="btn btn-ghost" type="button" onClick={toggleMute}>
              {muted ? "Unmute" : "Mute"}
            </button>
            {canCommand ? (
              <button className="btn btn-ghost" type="button" onClick={toggleVoiceCommands}>
                {listening ? "Stop voice commands" : "Voice commands"}
              </button>
            ) : null}
            {guideVoices.length ? (
              <label className="guide-voice-pick">
                Voice
                <select
                  value={guideVoices.some((voice) => voice.name === voiceName) ? voiceName : guideVoices[0].name}
                  onChange={(event) => {
                    const next = event.target.value;
                    setVoiceName(next);
                    saveGuideVoice(next);
                    stopPlayback();
                  }}
                >
                  {guideVoices.map((voice) => (
                    <option key={voice.name} value={voice.name}>
                      {voice.label || voice.name}
                    </option>
                  ))}
                </select>
              </label>
            ) : null}
          </div>
          <p className="meta-line">
            {canSpeak
              ? speaking
                ? "Speaking the guide."
                : "Listen reads the instructions, or the selected passage explanation and English translation."
              : "Speech is not available in this browser. You can still read the guide."}
          </p>
          {voiceNote ? <p className="meta-line">{voiceNote}</p> : null}
        </div>
      </div>

      {error ? <p className="banner error">{error}</p> : null}
      {loading ? (
        <div className="skeleton-stack">
          <div className="skeleton lg" />
          <div className="skeleton" />
          <div className="skeleton" />
        </div>
      ) : null}

      <div className="guide-layout">
        <div className="guide-paper">
          <p className="page-kicker">Document</p>
          <p className="meta-line">Click a highlighted paragraph on the page.</p>
          {page ? (
            <div className="guide-page">
              <div className="guide-page-frame">
                {page.image_url ? <img src={page.image_url} alt={`Page ${page.page}`} /> : null}
                {(page.blocks || []).map((block) => {
                  const [x0, y0, x1, y1] = block.bbox || [0, 0, 0, 0];
                  const width = page.width || 1;
                  const height = page.height || 1;
                  return (
                    <button
                      key={block.id}
                      type="button"
                      className={`guide-block${selectedId === block.id ? " selected" : ""}`}
                      style={{
                        left: `${(x0 / width) * 100}%`,
                        top: `${(y0 / height) * 100}%`,
                        width: `${((x1 - x0) / width) * 100}%`,
                        height: `${((y1 - y0) / height) * 100}%`,
                      }}
                      title={block.text}
                      onClick={() => selectPassage(block)}
                    >
                      <span className="sr-only">{block.text}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          ) : null}
          {!guide?.has_text_layer && fallbackBlocks.length ? (
            <div>
              <h3>Paper text</h3>
              <p className="meta-line">This PDF has no selectable text layer. Choose a passage below.</p>
              {fallbackBlocks.map((block) => (
                <button
                  key={block.id}
                  type="button"
                  className={`guide-fallback${selectedId === block.id ? " selected" : ""}`}
                  onClick={() => selectPassage(block)}
                >
                  {block.text}
                </button>
              ))}
            </div>
          ) : null}
        </div>
        <aside className="guide-panel">
          <p className="page-kicker">Research assistant</p>
          <h3>Guide</h3>
          {explanation && !explaining ? (
            <div className="guide-voice" data-voice-scope="reading-guide">
              <button className="btn btn-primary" type="button" onClick={() => playScript(buildExplanationScript(explanation))} disabled={!canSpeak || muted}>
                Listen
              </button>
              <button
                className="btn btn-secondary"
                type="button"
                onClick={() => playScript(lastScriptRef.current || buildExplanationScript(explanation))}
                disabled={!canSpeak || muted}
              >
                Replay
              </button>
              <button className="btn btn-ghost" type="button" onClick={stopPlayback} disabled={!speaking}>
                Stop
              </button>
              <button className="btn btn-ghost" type="button" onClick={toggleMute}>
                {muted ? "Unmute" : "Mute"}
              </button>
            </div>
          ) : null}
          {!explanation && !explaining ? (
            <div className="empty-state">
              <h3>Select a paragraph</h3>
              <p className="page-lead">The guide will name the section, explain what that part is doing, and show the English translation.</p>
            </div>
          ) : null}
          {explaining ? (
            <div className="skeleton-stack">
              <div className="skeleton lg" />
              <div className="skeleton" />
              <p className="meta-line">Translating and explaining the selected passage…</p>
            </div>
          ) : null}
          {explanation && !explaining ? (
            <div>
              <span className="lang-chip">{explanation.section}</span>
              <p className="meta-line">Language: {languageLabel(explanation.language)}</p>
              <h4>What this part is doing</h4>
              <p>{explanation.explanation}</p>
              <h4>Selected text</h4>
              <p className="brief">{explanation.original_text}</p>
              <h4>English translation</h4>
              <p className="brief">{explanation.already_english ? "This passage is already in English." : explanation.english_text}</p>
              {explanation.english_working_copy ? (
                <>
                  <h4>English working copy</h4>
                  <p className="brief">{explanation.english_working_copy}</p>
                </>
              ) : null}
            </div>
          ) : null}
        </aside>
      </div>
    </section>
  );
}

function SourceAppendix({ rows }) {
  if (!rows?.length) return null;
  return (
    <div className="section-block">
      <div className="section-head">
        <h3>Source appendix</h3>
      </div>
      {rows.map((row, idx) => (
        <p className="cite" key={`${row.original_title}-${idx}`}>
          {row.original_title} / {row.english_title} · {row.language} · OA {row.oa_status}
          {row.link ? ` · ${row.link}` : ""}
        </p>
      ))}
    </div>
  );
}

export default function App() {
  const [tab, setTab] = useState("Research");
  const [researchQuery, setResearchQuery] = useState("");
  const [discoverQuery, setDiscoverQuery] = useState("");
  const [detected, setDetected] = useState(null);
  const [discoverMeta, setDiscoverMeta] = useState(null);
  const [papers, setPapers] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [hits, setHits] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [sessionExtra, setSessionExtra] = useState({});
  const [history, setHistory] = useState([]);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [guidePaperId, setGuidePaperId] = useState(null);
  const [asking, setAsking] = useState(false);
  const [searching, setSearching] = useState(false);
  const [askError, setAskError] = useState("");
  const [searchError, setSearchError] = useState("");
  const [discoverAnswer, setDiscoverAnswer] = useState("");
  const researchAnswerRef = useRef(null);
  const discoverAnswerRef = useRef(null);

  function scrollToAnswer(ref) {
    requestAnimationFrame(() => {
      ref.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }

  const readyPapers = useMemo(() => papers.filter((p) => p.status === "ready"), [papers]);

  async function refreshLibrary() {
    const data = await api.papers();
    setPapers(data.papers || []);
  }

  async function refreshHistory() {
    const data = await api.conversations();
    setHistory(data.conversations || []);
  }

  useEffect(() => {
    refreshLibrary().catch((err) => setError(err.message));
    refreshHistory().catch(() => {});
  }, []);

  function togglePaper(id) {
    setSelectedIds((current) => (current.includes(id) ? current.filter((item) => item !== id) : [...current, id]));
  }

  async function onDetect() {
    if (!researchQuery.trim()) return;
    const data = await api.detect(researchQuery);
    setDetected(data);
  }

  async function onSearch() {
    if (!discoverQuery.trim()) return;
    setError("");
    setSearchError("");
    setSearching(true);
    setStatus("Detecting language, translating the query, and searching scholarly indexes…");
    scrollToAnswer(discoverAnswerRef);
    try {
      const data = await api.search(discoverQuery);
      setHits(data.results || []);
      setDiscoverMeta(data);
      setDiscoverAnswer(data.answer || "");
      await refreshHistory();
      setStatus(
        `Found ${data.results?.length || 0} papers` +
          (data.errors && Object.keys(data.errors).length ? ` · source issues: ${Object.keys(data.errors).join(", ")}` : "")
      );
      scrollToAnswer(discoverAnswerRef);
    } catch (err) {
      setError(err.message);
      setSearchError(err.message);
      setStatus("");
      scrollToAnswer(discoverAnswerRef);
    } finally {
      setSearching(false);
    }
  }

  async function onUpload(event) {
    const files = event.target.files;
    if (!files?.length) return;
    setError("");
    setStatus(`Uploading and ingesting ${files.length} PDF(s)…`);
    try {
      const data = files.length === 1 ? { papers: [await api.upload(files[0])] } : await api.uploadBatch(files);
      for (const item of data.papers || []) {
        const job = await waitForJob(item.job_id);
        if (job.status === "error") throw new Error(job.error || "Ingest failed");
      }
      await refreshLibrary();
      setStatus("Ingest complete");
    } catch (err) {
      setError(err.message);
    }
  }

  async function onImport(hit) {
    setError("");
    setStatus(`Importing ${hit.title}…`);
    try {
      const data = await api.importPaper(hit);
      if (data.job_id) {
        const job = await waitForJob(data.job_id);
        if (job.status === "error") throw new Error(job.error || "Import failed");
      }
      await refreshLibrary();
      setStatus(`Imported ${hit.title}`);
    } catch (err) {
      setError(err.message);
    }
  }

  async function onAsk() {
    if (!researchQuery.trim()) return;
    setError("");
    setAskError("");
    setAsking(true);
    setStatus("Detecting language, retrieving evidence from the library, verifying claims…");
    scrollToAnswer(researchAnswerRef);
    try {
      await onDetect();
      const ids = selectedIds.length ? selectedIds : readyPapers.map((p) => p.id);
      const data = await api.chat(researchQuery, conversationId, ids, true);
      setConversationId(data.conversation_id);
      const convo = await api.conversation(data.conversation_id);
      setMessages(convo.messages || []);
      setSessionExtra(convo.extra || data.synthesis || {});
      await refreshLibrary();
      await refreshHistory();
      setStatus(data.synthesis?.partial ? "Answer ready (partial translation)" : "Answer ready");
      scrollToAnswer(researchAnswerRef);
    } catch (err) {
      setError(err.message);
      setAskError(err.message);
      setStatus("");
      scrollToAnswer(researchAnswerRef);
    } finally {
      setAsking(false);
    }
  }

  async function openConversation(id) {
    setError("");
    try {
      const convo = await api.conversation(id);
      setConversationId(id);
      setMessages(convo.messages || []);
      setSessionExtra(convo.extra || {});
      setAskError("");
      await refreshHistory();
      setTab("Research");
      scrollToAnswer(researchAnswerRef);
    } catch (err) {
      setError(err.message);
    }
  }

  function openReadingGuide(paperId) {
    setError("");
    setStatus("");
    setGuidePaperId(paperId);
    setTab("Library");
  }

  async function downloadReport(kind) {
    if (!conversationId) return;
    const report = await api.report(conversationId, kind);
    window.open(`/api/reports/${report.id}/download`, "_blank");
  }

  const lastAssistant = [...messages].reverse().find((message) => message.role === "assistant");
  const extra = lastAssistant?.extra || sessionExtra || {};
  const guideOpen = tab === "Library" && Boolean(guidePaperId);

  return (
    <div className={`app${guideOpen ? " guide-open" : ""}`}>
      <aside className="sidebar">
        <div className="brand">
          <BrandMark />
          <div>
            <p className="brand-kicker">Research journal</p>
            <h1>Polyglot</h1>
          </div>
        </div>
        <nav className="nav-list" aria-label="Primary">
          {TABS.map((item) => (
            <button
              key={item.id}
              className={`nav-item${tab === item.id ? " active" : ""}`}
              onClick={() => {
                setGuidePaperId(null);
                setTab(item.id);
              }}
            >
              <Icon name={item.icon} />
              <span>{item.id}</span>
            </button>
          ))}
        </nav>
      </aside>
      <div className="workspace">
        <main className="workspace-inner">
          {error ? <p className="banner error">{error}</p> : null}
          {status ? <p className="banner">{status}</p> : null}

          {tab === "Research" && (
            <section>
              <p className="page-kicker">Research desk</p>
              <h2 className="page-title">Ask across languages, then read the brief.</h2>
              <p className="page-lead">
                Write in Hindi, Spanish, English, Bengali, or another language. The question and papers are translated to English, then the brief returns in your language.
              </p>
              <div className="writing-surface">
                <textarea
                  value={researchQuery}
                  onChange={(e) => setResearchQuery(e.target.value)}
                  placeholder="Ask in Hindi, Spanish, English, Bengali, or another language. The query and papers are translated to English, then the brief is written in your language."
                />
                <div className="surface-foot">
                  <div className="action-row">
                    <button className="btn btn-primary" onClick={onAsk}>Ask and brief</button>
                    <button className="btn btn-secondary" onClick={onDetect}>Detect language</button>
                    {conversationId ? (
                      <>
                        <button className="btn btn-ghost" onClick={() => downloadReport("pdf")}>PDF report</button>
                        <button className="btn btn-ghost" onClick={() => downloadReport("docx")}>DOCX report</button>
                      </>
                    ) : null}
                  </div>
                  {detected ? (
                    <span className="lang-chip">
                      {languageLabel(detected.detected.language)} · {detected.detected.method}
                    </span>
                  ) : (
                    <span className="meta-line">Language is detected from the question.</span>
                  )}
                </div>
              </div>
              <AnswerBox
                boxRef={researchAnswerRef}
                messages={messages}
                waiting={asking}
                error={askError}
                emptyHint="Ask a question to see the answer here."
              />
              {detected ? (
                <p className="meta-line" style={{ marginTop: 12 }}>
                  English query: {typeof detected.english === "string" ? detected.english : detected.english.text}
                </p>
              ) : null}
              {extra.intent ? (
                <p className="meta-line">
                  Intent: {extra.intent}
                  {extra.partial ? " · Partial translation" : ""}
                  {extra.engine ? ` · Engine: ${extra.engine}` : ""}
                </p>
              ) : null}
              {readyPapers.length ? (
                <div className="section-block">
                  <div className="section-head">
                    <div>
                      <h3>Papers for this question</h3>
                      <p className="meta-line">Leave all unchecked to answer from the ready library papers.</p>
                    </div>
                  </div>
                  {readyPapers.map((paper) => (
                    <label key={paper.id} className={`paper-choice${selectedIds.includes(paper.id) ? " selected" : ""}`}>
                      <input type="checkbox" checked={selectedIds.includes(paper.id)} onChange={() => togglePaper(paper.id)} />
                      <div>
                        <h4>{paper.english_title || paper.title}</h4>
                        <p className="original-title">{paper.original_title || paper.title}</p>
                      </div>
                      <div className="choice-meta">
                        <span className="lang-chip">{languageLabel(paper.language)}</span>
                        <span className="status-chip">{paper.translation_status}</span>
                      </div>
                    </label>
                  ))}
                </div>
              ) : null}
              {(extra.verification || []).length ? (
                <div className="section-block">
                  <div className="section-head">
                    <h3>Verifier</h3>
                  </div>
                  {extra.verification.map((item) => (
                    <p key={item.id} className={item.status === "unsupported" ? "verify-warn" : "meta-line"}>
                      {item.status}: {item.claim}
                    </p>
                  ))}
                </div>
              ) : null}
              {extra.comparison_table?.length ? (
                <div className="section-block">
                  <div className="section-head">
                    <h3>Comparison table</h3>
                  </div>
                  <ComparisonTable rows={extra.comparison_table} />
                </div>
              ) : null}
              <SourceAppendix rows={extra.source_appendix} />
              {(extra.papers_used || []).length ? (
                <div className="section-block">
                  <div className="section-head">
                    <h3>Papers used</h3>
                  </div>
                  {extra.papers_used.map((paper) => (
                    <p className="meta-line" key={paper.id}>
                      {paper.original_title} / {paper.english_title} · {paper.language} · {paper.translation_status}
                    </p>
                  ))}
                </div>
              ) : null}
            </section>
          )}

          {tab === "Discover" && (
            <section>
              <p className="page-kicker">Discovery catalogue</p>
              <h2 className="page-title">Find papers worth reading.</h2>
              <p className="page-lead">Search scholarly indexes in any language. Open-access papers can be added to the library.</p>
              <div className="search-surface">
                <input
                  type="text"
                  value={discoverQuery}
                  onChange={(e) => setDiscoverQuery(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") onSearch();
                  }}
                  placeholder="Search scholarly indexes in any language"
                />
                <button className="btn btn-primary" onClick={onSearch}>Search</button>
              </div>
              <AnswerBox
                boxRef={discoverAnswerRef}
                question={discoverMeta?.original_query || ""}
                answer={discoverAnswer}
                waiting={searching}
                error={searchError}
                emptyHint="Search to see the answer here."
              />
              {discoverMeta ? (
                <p className="meta-line" style={{ marginTop: 14 }}>
                  Detected {languageLabel(discoverMeta.detected?.language)}. English query: {discoverMeta.english_query}
                  {discoverMeta.cached ? " · cached" : ""}
                </p>
              ) : null}
              {!hits.length && !status ? (
                <div className="empty-state">
                  <h3>No papers yet</h3>
                  <p className="page-lead">Search to browse titles, authors, and open-access status from the scholarly indexes.</p>
                </div>
              ) : null}
              {hits.map((hit) => (
                <article className="discover-item" key={`${hit.source}-${hit.title}`}>
                  <div>
                    <h3>{hit.title}</h3>
                    <p className="discover-meta">
                      {(hit.authors || []).slice(0, 6).join(", ")}
                      {hit.year ? ` · ${hit.year}` : ""}
                    </p>
                    <p>{(hit.abstract || "").slice(0, 360)}</p>
                    <div className="choice-meta" style={{ marginTop: 10 }}>
                      <span className="source-chip">{hit.source}</span>
                      <span className="lang-chip">{hit.language || "lang?"}</span>
                      {hit.pdf_url ? <span className="status-chip">open PDF</span> : <span className="status-chip">{hit.oa_status || "no OA PDF"}</span>}
                      {!hit.pdf_url && hit.url ? <span className="status-chip">scrape fallback</span> : null}
                      {hit.oa_status === "closed" ? <span className="status-chip warn">paywalled full text out of scope</span> : null}
                    </div>
                  </div>
                  {hit.pdf_url || hit.url ? (
                    <button className="btn btn-secondary" onClick={() => onImport(hit)}>
                      Add to library
                    </button>
                  ) : null}
                </article>
              ))}
            </section>
          )}

          {tab === "Library" && guidePaperId ? <ReadingGuide paperId={guidePaperId} onBack={() => setGuidePaperId(null)} /> : null}

          {tab === "Library" && !guidePaperId && (
            <section>
              <p className="page-kicker">Research archive</p>
              <div className="section-head">
                <div>
                  <h2 className="page-title">Library</h2>
                  <p className="page-lead">
                    {papers.length} {papers.length === 1 ? "paper" : "papers"} in the archive. Open a reading guide to select a paragraph, hear the explanation, and read the English translation.
                  </p>
                </div>
                <label className="file-label btn btn-primary">
                  <Icon name="upload" size={16} />
                  Upload PDFs
                  <input type="file" accept="application/pdf" multiple onChange={onUpload} hidden />
                </label>
              </div>
              {!papers.length ? (
                <div className="empty-state">
                  <h3>The archive is empty</h3>
                  <p className="page-lead">Upload a PDF or import an open-access paper from Discover.</p>
                </div>
              ) : null}
              {papers.map((paper) => (
                <article className="archive-row" key={paper.id}>
                  <div>
                    <h3>{paper.english_title || paper.title}</h3>
                    <p className="original-title">{paper.original_title || paper.title}</p>
                    {paper.partial ? <p className="banner error">Partial translation: this paper was not fully understood in English.</p> : null}
                  </div>
                  <div className="archive-meta">
                    <span className="lang-chip">{languageLabel(paper.language)}</span>
                    <span className="status-chip">{paper.status}</span>
                    <span className="status-chip">{paper.translation_status}</span>
                    <span className="source-chip">{paper.source}</span>
                    <span className="meta-line">OA {paper.oa_status}</span>
                  </div>
                  <button className="btn btn-secondary" onClick={() => openReadingGuide(paper.id)}>
                    Open reading guide
                  </button>
                </article>
              ))}
            </section>
          )}

          {tab === "History" && (
            <section>
              <p className="page-kicker">Session archive</p>
              <h2 className="page-title">History</h2>
              <p className="page-lead">Return to an earlier search or research question and read the saved answer.</p>
              {!history.length ? (
                <div className="empty-state">
                  <h3>No sessions yet</h3>
                  <p className="page-lead">Ask a research question or search Discover to start the archive.</p>
                </div>
              ) : null}
              {history.map((item) => (
                <article className="history-row" key={item.id}>
                  <div>
                    <h3>{item.query || item.title}</h3>
                    <p className="history-answer">
                      {item.has_answer ? item.answer_preview || item.answer : "Answer missing"}
                    </p>
                    <div className="history-meta">
                      <span className="lang-chip">{languageLabel(item.user_language)}</span>
                      <span className="status-chip">{item.kind === "discover" ? "Discover search" : "Research question"}</span>
                      {item.created_at ? <span className="mono">{formatDate(item.created_at)}</span> : null}
                    </div>
                  </div>
                  <button className="btn btn-ghost" onClick={() => openConversation(item.id)}>
                    Open session
                  </button>
                </article>
              ))}
            </section>
          )}
        </main>
      </div>
    </div>
  );
}
