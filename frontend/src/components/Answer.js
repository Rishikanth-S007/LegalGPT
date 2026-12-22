import React, { useState } from 'react';

const RISK_LEVEL = { Low: 1, Medium: 2, High: 3 };

function Paragraphs({ text }) {
  return String(text || '')
    .split(/\n{2,}/)
    .filter(Boolean)
    .map((p, i) => <p key={i}>{p}</p>);
}

function Meter({ risk, s }) {
  const level = RISK_LEVEL[risk] || 0;
  const label = (s.risks && s.risks[risk]) || s.risks.Unknown;
  return (
    <div className="meter">
      <span className="meter__bars" role="img" aria-label={`${s.risk}: ${label}`}>
        {[1, 2, 3].map((n) => (
          <i key={n} className={n <= level ? 'on' : ''} />
        ))}
      </span>
      <span className="meter__label">{label}</span>
    </div>
  );
}

export function toPlainText(a, s) {
  const sd = a.structured;
  return [
    sd.applicable_law,
    '',
    `${s.position}`,
    sd.legal_position,
    '',
    `${s.outcome}`,
    sd.predicted_outcome,
    '',
    `${s.steps}`,
    ...(sd.next_steps || []).map((x, i) => `${i + 1}. ${x}`),
    '',
    `${s.helpline}: ${sd.helpline || ''}`,
    '',
    sd.disclaimer || '',
  ].join('\n');
}

export default function Answer({ answer, s }) {
  const [copied, setCopied] = useState(false);
  const sd = answer.structured;

  if (answer.category === null && !answer.isExample) {
    return (
      <article className="statute statute--plain">
        <h2 className="statute__oos">{s.oosTitle}</h2>
        <Paragraphs text={sd.legal_position} />
        <p>{sd.predicted_outcome}</p>
        {sd.helpline && <p className="mono">{sd.helpline}</p>}
      </article>
    );
  }

  const matchText = answer.isExample ? s.matchExample : answer.lowConfidence ? s.matchClosest : s.matchStrong;
  const sourceText = answer.generatedBy === 'llm' ? s.sourceLlm : s.sourceTemplate;

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(toPlainText(answer, s));
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (e) {
      /* clipboard blocked (for example inside a sandboxed frame) */
    }
  };

  return (
    <article className="statute" aria-live="polite">
      <header className="statute__head">
        <p className="eyebrow">{s.applicable}</p>
        <h2 className="statute__cite">
          <span aria-hidden="true" className="statute__sign">§</span>
          {sd.applicable_law}
        </h2>
      </header>

      <div className="statute__grid">
        <div className="statute__text">
          <section>
            <h3>{s.position}</h3>
            <Paragraphs text={sd.legal_position} />
          </section>
          <section>
            <h3>{s.outcome}</h3>
            <p>{sd.predicted_outcome}</p>
          </section>
          <section>
            <h3>{s.steps}</h3>
            <ol className="steps">
              {(sd.next_steps || []).map((x, i) => (
                <li key={i}>{x}</li>
              ))}
            </ol>
          </section>
        </div>

        <aside className="margin" aria-label="Notes">
          <div className="note">
            <p className="note__label">{s.risk}</p>
            <Meter risk={sd.risk_level} s={s} />
          </div>
          <div className="note">
            <p className="note__label">{s.helpline}</p>
            <p className="mono">{sd.helpline}</p>
          </div>
          <div className="note">
            <p className="note__label">{s.match}</p>
            <p>{matchText}</p>
            {!answer.isExample && answer.matchScore !== null && <p className="mono muted">{answer.matchScore.toFixed(2)}</p>}
          </div>
          {!answer.isExample && (
            <div className="note">
              <p className="note__label">{s.source}</p>
              <p>{sourceText}</p>
            </div>
          )}
        </aside>
      </div>

      <footer className="statute__foot">
        <p className="disclaimer">{sd.disclaimer}</p>
        <button type="button" className="btn btn--quiet" onClick={copy}>
          {copied ? s.copied : s.copy}
        </button>
      </footer>
    </article>
  );
}
