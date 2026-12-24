const jsonHeaders = { "Content-Type": "application/json" };

async function parse(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || data.error || response.statusText);
  }
  return data;
}

async function fetchWithTimeout(url, options = {}, timeoutMs = 30000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch (err) {
    if (err.name === "AbortError") throw new Error("Request timed out");
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  health: () => fetch("/api/health").then(parse),
  detect: (query) =>
    fetch("/api/query/detect", { method: "POST", headers: jsonHeaders, body: JSON.stringify({ query }) }).then(parse),
  search: (query) =>
    fetchWithTimeout("/api/search", { method: "POST", headers: jsonHeaders, body: JSON.stringify({ query, limit: 8 }) }, 25000).then(parse),
  papers: () => fetch("/api/papers").then(parse),
  upload: (file) => {
    const body = new FormData();
    body.append("file", file);
    return fetch("/api/papers/upload", { method: "POST", body }).then(parse);
  },
  uploadBatch: (files) => {
    const body = new FormData();
    [...files].forEach((file) => body.append("files", file));
    return fetch("/api/papers/upload-batch", { method: "POST", body }).then(parse);
  },
  importPaper: (hit) =>
    fetch("/api/papers/import", {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify({
        title: hit.title,
        pdf_url: hit.pdf_url,
        url: hit.url,
        doi: hit.doi,
        arxiv_id: hit.arxiv_id,
        abstract: hit.abstract,
        authors: hit.authors || [],
        year: hit.year,
        source: hit.source,
        oa_status: hit.oa_status,
      }),
    }).then(parse),
  job: (id) => fetch(`/api/jobs/${id}`).then(parse),
  chat: (query, conversation_id, paper_ids, auto_discover = true) =>
    fetchWithTimeout("/api/chat", {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify({ query, conversation_id, paper_ids, auto_discover }),
    }, 180000).then(parse),
  conversations: () => fetch("/api/conversations").then(parse),
  conversation: (id) => fetch(`/api/conversations/${id}`).then(parse),
  guide: (paperId) => fetch(`/api/papers/${paperId}/guide`).then(parse),
  explainPassage: (paperId, text, blockId) =>
    fetchWithTimeout(
      `/api/papers/${paperId}/guide/explain`,
      {
        method: "POST",
        headers: jsonHeaders,
        body: JSON.stringify({ text, block_id: blockId || null }),
      },
      60000
    ).then(parse),
  report: (conversation_id, kind) =>
    fetch("/api/reports", {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify({ conversation_id, kind }),
    }).then(parse),
};
