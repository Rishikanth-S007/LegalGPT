import React, { useRef, useState } from 'react';
import { searchScholarships } from '../api';
import AskPanel from './AskPanel';

function fmtDate(iso, lang) {
  const d = new Date(`${iso}T00:00:00`);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat(lang === 'hi' ? 'hi-IN' : 'en-IN', { day: 'numeric', month: 'short', year: 'numeric' }).format(d);
}

function eligibilityList(e) {
  if (Array.isArray(e)) return e;
  if (typeof e === 'string' && e) return [e];
  return [];
}

export default function Scholarships({ s, language, onInteract }) {
  const [q, setQ] = useState('');
  const [state, setState] = useState({ status: 'idle', data: null });
  const [waking, setWaking] = useState(false);
  const ctrl = useRef(null);

  const run = async (text) => {
    if (ctrl.current) ctrl.current.abort();
    ctrl.current = new AbortController();
    setState({ status: 'loading', data: null });
    setWaking(false);
    try {
      const data = await searchScholarships(text, language, { signal: ctrl.current.signal, onWaking: () => setWaking(true) });
      setState({ status: 'done', data });
    } catch (e) {
      if (e && e.name === 'AbortError') return;
      setState({ status: 'error', data: null });
    } finally {
      setWaking(false);
    }
  };

  const items = (state.data && state.data.scholarships) || [];
  const statusText = (it) => it.status || (it.status_code === 'open' ? s.schOpen : s.schCheck);

  return (
    <div className="workspace__grid">
      <section className="workspace__left">
        <h1 className="hero">{s.schTitle}</h1>
        <p className="lede">{s.schSub}</p>
        <AskPanel
          s={s}
          language={language}
          value={q}
          onChange={setQ}
          onSubmit={() => run(q)}
          busy={state.status === 'loading'}
          presets={s.schExamples.map((text) => ({ text }))}
          onPreset={(p) => {
            setQ(p.text);
            run(p.text);
          }}
          label={s.schLabel}
          placeholder={s.schPlaceholder}
          examplesLabel={s.examples}
          submitLabel={s.schSubmit}
          busyLabel={s.submitting}
          showPrivacy={false}
          onInteract={onInteract}
        />
      </section>

      <section className="workspace__right" aria-live="polite">
        {waking && <p className="notice">{s.waking}</p>}
        {state.status === 'idle' && <p className="empty">{s.schEmpty}</p>}
        {state.status === 'loading' && !waking && <p className="empty">{s.loading}</p>}
        {state.status === 'error' && (
          <div className="notice notice--error">
            <p><strong>{s.errorTitle}</strong></p>
            <p>{s.errorBody}</p>
            <button type="button" className="btn btn--quiet" onClick={() => run(q)}>{s.retry}</button>
          </div>
        )}
        {state.status === 'done' && (
          <>
            <p className="eyebrow">{state.data.is_fallback ? s.schNoMatch : s.schFound(state.data.total_found)}</p>
            <ul className="sch">
              {items.map((it) => (
                <li key={it.name} className="sch__item">
                  <div className="sch__top">
                    <h2 className="sch__name">{it.name}</h2>
                    <span className={`sch__status sch__status--${it.status_code}`}>{statusText(it)}</span>
                  </div>
                  <p>{it.description}</p>
                  {it.deadline_note && <p className="muted">{it.deadline_note}</p>}
                  <dl className="sch__facts">
                    <div><dt>{s.schAmount}</dt><dd className="mono">{it.amount}</dd></div>
                    <div><dt>{s.schDeadline}</dt><dd className="mono">{fmtDate(it.deadline, language)}</dd></div>
                  </dl>
                  {eligibilityList(it.eligibility).length > 0 && (
                    <>
                      <p className="note__label">{s.schEligibility}</p>
                      <ul className="plain">
                        {eligibilityList(it.eligibility).map((e) => <li key={e}>{e}</li>)}
                      </ul>
                    </>
                  )}
                  {typeof it.application_link === 'string' && it.application_link.startsWith('https://') && (
                    <a className="link" href={it.application_link} target="_blank" rel="noopener noreferrer">{s.schApply}</a>
                  )}
                </li>
              ))}
            </ul>
          </>
        )}
      </section>
    </div>
  );
}
