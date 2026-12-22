import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useLocation } from 'react-router-dom';
import Masthead from '../components/Masthead';
import AskPanel from '../components/AskPanel';
import Answer from '../components/Answer';
import Scholarships from '../components/Scholarships';
import presets from '../data/presets.json';
import { predict, warmUp } from '../api';
import { KB_FACTS, initialLanguage, isPreview } from '../config';
import { t } from '../i18n';

const ROTATE_MS = 7000;

function exampleAnswer(preset, language) {
  return {
    structured: preset.answer[language],
    category: preset.category,
    matchScore: null,
    lowConfidence: false,
    generatedBy: 'template',
    languageServed: language,
    fallbackReason: null,
    isExample: true,
  };
}

export default function Workspace({ tab }) {
  const { search } = useLocation();
  const preview = useMemo(() => isPreview(search), [search]);
  const [language, setLanguage] = useState(() => initialLanguage(search));
  const s = t(language);

  const [query, setQuery] = useState('');
  const [presetId, setPresetId] = useState(presets[0].id);
  const [live, setLive] = useState(null); // a real answer from the API, replaces the example
  const [status, setStatus] = useState('idle'); // idle | loading | error
  const [waking, setWaking] = useState(false);
  const [interacted, setInteracted] = useState(false);
  const ctrl = useRef(null);
  const lastQuery = useRef('');

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  // Wake the free-tier server in the background so a real question is not the first request.
  useEffect(() => {
    if (!preview) warmUp();
  }, [preview]);

  // In the embedded preview the example answers rotate until someone touches the page.
  useEffect(() => {
    if (!preview || interacted || tab !== 'legal') return undefined;
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return undefined;
    const id = setInterval(() => {
      setPresetId((cur) => presets[(presets.findIndex((p) => p.id === cur) + 1) % presets.length].id);
    }, ROTATE_MS);
    return () => clearInterval(id);
  }, [preview, interacted, tab]);

  const markInteracted = useCallback(() => setInteracted(true), []);

  const ask = useCallback(
    async (text, lang) => {
      if (ctrl.current) ctrl.current.abort();
      ctrl.current = new AbortController();
      lastQuery.current = text;
      setStatus('loading');
      setWaking(false);
      try {
        const a = await predict(text, lang, { signal: ctrl.current.signal, onWaking: () => setWaking(true) });
        setLive(a);
        setStatus('idle');
      } catch (e) {
        if (e && e.name === 'AbortError') return;
        setStatus('error');
      } finally {
        setWaking(false);
      }
    },
    []
  );

  const changeLanguage = (lang) => {
    if (lang === language) return;
    setLanguage(lang);
    // A real answer is re-requested in the new language (the server caches repeats); examples just swap.
    if (live && lastQuery.current && !preview) ask(lastQuery.current, lang);
  };

  const preset = presets.find((p) => p.id === presetId) || presets[0];
  const shown = live || exampleAnswer(preset, language);
  const chips = presets.map((p) => ({ id: p.id, text: p.query[language] }));
  const hindiFallback = live && language === 'hi' && live.languageServed !== 'hi' && live.category !== null;

  const onPreset = (p) => {
    markInteracted();
    setLive(null);
    setStatus('idle');
    setQuery(p.text);
    setPresetId(p.id);
  };

  return (
    <div className={`app${preview ? ' is-preview' : ''}`}>
      <Masthead s={s} language={language} onLanguage={changeLanguage} search={search} />

      <main className="workspace">
        {tab === 'scholarship' ? (
          <Scholarships s={s} language={language} onInteract={markInteracted} />
        ) : (
          <div className="workspace__grid">
            <section className="workspace__left">
              <h1 className="hero">{s.heroTitle}</h1>
              <p className="lede">{s.heroSub(KB_FACTS.situations, KB_FACTS.categories)}</p>
              <AskPanel
                s={s}
                language={language}
                value={query}
                onChange={setQuery}
                onSubmit={() => ask(query.trim(), language)}
                busy={status === 'loading'}
                presets={chips}
                onPreset={onPreset}
                activePreset={live ? null : presetId}
                label={s.askLabel}
                placeholder={s.askPlaceholder}
                examplesLabel={s.examples}
                submitLabel={s.submit}
                busyLabel={s.submitting}
                showPrivacy={!preview}
                onInteract={markInteracted}
              />
            </section>

            <section className="workspace__right" aria-live="polite">
              {waking && <p className="notice">{s.waking}</p>}
              {hindiFallback && <p className="notice">{s.hindiUnavailable}</p>}
              {status === 'error' ? (
                <div className="notice notice--error">
                  <p><strong>{s.errorTitle}</strong></p>
                  <p>{s.errorBody}</p>
                  <button type="button" className="btn btn--quiet" onClick={() => ask(lastQuery.current, language)}>{s.retry}</button>
                </div>
              ) : (
                <div className={status === 'loading' ? 'is-loading' : ''} key={live ? 'live' : preset.id}>
                  {status === 'loading' && !waking && <p className="eyebrow">{s.loading}</p>}
                  <Answer answer={shown} s={s} />
                </div>
              )}
            </section>
          </div>
        )}
      </main>

      {!preview && tab === 'legal' && (
        <section className="about" aria-label="About">
          <div className="about__col">
            <h2>{s.aboutCovers}</h2>
            <ul className="plain two-col">{s.categories.map((c) => <li key={c}>{c}</li>)}</ul>
          </div>
          <div className="about__col">
            <h2>{s.aboutHow}</h2>
            <ol className="steps">{s.how.map((x) => <li key={x}>{x}</li>)}</ol>
          </div>
          <div className="about__col">
            <h2>{s.aboutNot}</h2>
            <ul className="plain">
              {s.not.map((x, i) => <li key={i}>{typeof x === 'function' ? x(KB_FACTS.reviewed) : x}</li>)}
            </ul>
          </div>
          <div className="about__faq">
            <h2>{s.faqTitle}</h2>
            {s.faq.map(([q, a]) => (
              <details key={q}>
                <summary>{q}</summary>
                <p>{a}</p>
              </details>
            ))}
          </div>
        </section>
      )}

      {!preview && (
        <footer className="sitefoot">
          <p>{s.footerLaw(KB_FACTS.reviewed)}</p>
          <p>
            {s.footerBy} · <a href="https://github.com/Rishikanth-S007/LegalGPT" target="_blank" rel="noopener noreferrer">{s.sourceCode}</a>
          </p>
        </footer>
      )}
    </div>
  );
}
