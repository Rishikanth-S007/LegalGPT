export const BACKEND_URL = (process.env.REACT_APP_BACKEND_URL || 'http://localhost:8000').replace(/\/$/, '');

// Update these two when the knowledge base is rebuilt (scripts/build_kb.py prints both).
export const KB_FACTS = { situations: 253, categories: 17, reviewed: '21 December 2026' };

export function isPreview(search) {
  const s = search !== undefined ? search : typeof window !== 'undefined' ? window.location.search : '';
  return new URLSearchParams(s).get('preview') === '1';
}

export function initialLanguage(search) {
  const s = search !== undefined ? search : typeof window !== 'undefined' ? window.location.search : '';
  return new URLSearchParams(s).get('lang') === 'hi' ? 'hi' : 'en';
}
