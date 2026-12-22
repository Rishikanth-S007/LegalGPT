import React from 'react';
import { NavLink } from 'react-router-dom';

export default function Masthead({ s, language, onLanguage, search }) {
  return (
    <header className="masthead">
      <div className="masthead__brand">
        <span className="masthead__mark" aria-hidden="true">§</span>
        <div>
          <p className="masthead__name">{s.brand}</p>
          <p className="masthead__tag">{s.tagline}</p>
        </div>
      </div>
      <nav className="masthead__tabs" aria-label="Sections">
        <NavLink to={`/local-law${search}`} className={({ isActive }) => (isActive ? 'tab is-active' : 'tab')}>
          {s.tabLegal}
        </NavLink>
        <NavLink to={`/scholarship${search}`} className={({ isActive }) => (isActive ? 'tab is-active' : 'tab')}>
          {s.tabScholarship}
        </NavLink>
      </nav>
      <div className="lang" role="group" aria-label={s.langLabel}>
        <button type="button" aria-pressed={language === 'en'} onClick={() => onLanguage('en')} lang="en">
          EN
        </button>
        <button type="button" aria-pressed={language === 'hi'} onClick={() => onLanguage('hi')} lang="hi">
          हिन्दी
        </button>
      </div>
    </header>
  );
}
