import { BACKEND_URL } from './config';

// Render's free instance sleeps after 15 idle minutes and takes about a minute to wake. While it
// boots, the proxy answers 502/503/504 or drops the connection, so those are retried.
const RETRY_STATUS = new Set([502, 503, 504]);
export const WAKE_DELAYS_MS = [2000, 3000, 4000, 5000, 6000, 8000, 8000, 10000, 10000, 10000];
const ATTEMPT_TIMEOUT_MS = 30000;

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

function sleep(ms, signal) {
  return new Promise((resolve, reject) => {
    if (signal && signal.aborted) return reject(new DOMException('Aborted', 'AbortError'));
    const t = setTimeout(resolve, ms);
    if (signal) {
      signal.addEventListener(
        'abort',
        () => {
          clearTimeout(t);
          reject(new DOMException('Aborted', 'AbortError'));
        },
        { once: true }
      );
    }
  });
}

async function attempt(url, body, signal, fetchImpl) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), ATTEMPT_TIMEOUT_MS);
  const onAbort = () => ctrl.abort();
  if (signal) signal.addEventListener('abort', onAbort, { once: true });
  try {
    return await fetchImpl(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal: ctrl.signal,
    });
  } finally {
    clearTimeout(timer);
    if (signal) signal.removeEventListener('abort', onAbort);
  }
}

export async function postJson(path, body, opts = {}) {
  const { signal, onWaking, delays = WAKE_DELAYS_MS, fetchImpl = (...a) => fetch(...a) } = opts;
  const url = `${BACKEND_URL}${path}`;
  for (let i = 0; i <= delays.length; i += 1) {
    let res;
    try {
      res = await attempt(url, body, signal, fetchImpl);
    } catch (err) {
      if (signal && signal.aborted) throw err; // the user started a new search
      if (i === delays.length) throw new ApiError('network', 0);
      if (onWaking) onWaking(i + 1);
      await sleep(delays[i], signal);
      continue;
    }
    if (RETRY_STATUS.has(res.status)) {
      if (i === delays.length) throw new ApiError('unavailable', res.status);
      if (onWaking) onWaking(i + 1);
      await sleep(delays[i], signal);
      continue;
    }
    if (!res.ok) {
      let detail = '';
      try {
        const j = await res.json();
        detail = typeof j.detail === 'string' ? j.detail : '';
      } catch (e) {
        /* body was not JSON */
      }
      throw new ApiError(detail || `http_${res.status}`, res.status);
    }
    return res.json();
  }
  throw new ApiError('network', 0);
}

// Only match_score is read. `confidence` is a legacy field and is deliberately ignored.
export function normalizeAnswer(resp) {
  const r = resp || {};
  const sd = r.structured_data || {};
  return {
    structured: sd,
    category: r.category === undefined ? null : r.category,
    matchScore: typeof r.match_score === 'number' ? r.match_score : null,
    lowConfidence: Boolean(r.low_confidence),
    generatedBy: r.generated_by || 'template',
    languageServed: r.language_served || 'en',
    fallbackReason: r.fallback_reason || null,
    isExample: false,
  };
}

export async function predict(query, language, opts) {
  const data = await postJson('/api/predict', { query, language }, opts);
  return normalizeAnswer(data.response);
}

export async function searchScholarships(query, language, opts) {
  return postJson('/api/scholarship/search', { query, language }, opts);
}

export function warmUp() {
  try {
    fetch(`${BACKEND_URL}/health`, { mode: 'cors' }).catch(() => {});
  } catch (e) {
    /* best effort */
  }
}
