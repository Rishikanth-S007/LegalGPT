import React, { useEffect, useRef, useState } from 'react';

function useSpeech(language, onText) {
  const Ctor = typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : null;
  const ref = useRef(null);
  const [listening, setListening] = useState(false);
  useEffect(() => () => ref.current && ref.current.abort(), []);
  if (!Ctor) return { supported: false };
  const toggle = () => {
    if (listening && ref.current) {
      ref.current.stop();
      return;
    }
    const r = new Ctor();
    r.lang = language === 'hi' ? 'hi-IN' : 'en-IN';
    r.interimResults = false;
    r.onresult = (e) => onText(e.results[0][0].transcript);
    r.onend = () => setListening(false);
    r.onerror = () => setListening(false);
    ref.current = r;
    setListening(true);
    r.start();
  };
  return { supported: true, listening, toggle };
}

export default function AskPanel({ s, language, value, onChange, onSubmit, busy, presets, onPreset, activePreset, label, placeholder, examplesLabel, submitLabel, busyLabel, showPrivacy = true, onInteract }) {
  const speech = useSpeech(language, (txt) => onChange(value ? `${value} ${txt}` : txt));
  const tooShort = value.trim().length < 3;
  return (
    <form
      className="ask"
      onSubmit={(e) => {
        e.preventDefault();
        if (!tooShort && !busy) onSubmit();
      }}
      onFocusCapture={onInteract}
      onPointerDownCapture={onInteract}
    >
      <label htmlFor="ask-input" className="ask__label">{label}</label>
      <textarea
        id="ask-input"
        className="ask__input"
        rows={4}
        maxLength={1000}
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
            e.preventDefault();
            if (!tooShort && !busy) onSubmit();
          }
        }}
      />
      <div className="ask__row">
        <button type="submit" className="btn btn--primary" disabled={tooShort || busy}>
          {busy ? busyLabel : submitLabel}
        </button>
        {speech.supported && (
          <button type="button" className="btn btn--quiet" onClick={speech.toggle} aria-pressed={speech.listening}>
            {speech.listening ? s.stop : s.speak}
          </button>
        )}
      </div>
      {presets && (
        <div className="examples">
          <p className="examples__label">{examplesLabel}</p>
          <ul className="examples__list">
            {presets.map((p) => (
              <li key={p.id || p.text}>
                <button
                  type="button"
                  className={`chip${activePreset === (p.id || p.text) ? ' is-active' : ''}`}
                  onClick={() => onPreset(p)}
                >
                  {p.text}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
      {showPrivacy && <p className="ask__note">{s.privacyNote}</p>}
    </form>
  );
}
