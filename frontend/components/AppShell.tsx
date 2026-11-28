'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import type { SavedStatement } from '../lib/profile';
import { labels, type Language } from '../lib/i18n';

type ProfileState = {
  statement: SavedStatement | undefined;
  setStatement: (value: SavedStatement | undefined) => void;
  name: string | undefined;
  setName: (value: string) => void;
};

const ProfileContext = createContext<ProfileState | null>(null);

export function useProfile() {
  const profile = useContext(ProfileContext);
  if (!profile) throw new Error('Profile context is unavailable');
  return profile;
}

const LanguageContext = createContext<Language>('en');

export function useLanguage() {
  return useContext(LanguageContext);
}

export default function AppShell({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState<Language>('en');
  const [statement, setStatement] = useState<SavedStatement>();
  const [name, setName] = useState<string>();
  const pathname = usePathname();
  const copy = labels[language];

  useEffect(() => {
    document.documentElement.lang = language;
    document.title = copy.pageTitle;
  }, [language, copy.pageTitle]);

  return (
    <LanguageContext.Provider value={language}>
      <div className="app-shell">
        <header className="language-controls" role="group" aria-label={copy.language}>
          <button type="button" lang="en" aria-pressed={language === 'en'} onClick={() => setLanguage('en')}>
            English
          </button>
          <button type="button" lang="th" aria-pressed={language === 'th'} onClick={() => setLanguage('th')}>
            ไทย
          </button>
        </header>
        <ProfileContext.Provider value={{ statement, setStatement, name, setName }}>
          <main>{children}</main>
        </ProfileContext.Provider>
        <nav className="bottom-nav" aria-label={copy.navigation}>
          <Link href="/" aria-current={pathname === '/' ? 'page' : undefined}>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M3 10 12 3l9 7v10H3z M9 20v-6h6v6" />
            </svg>
            {copy.home}
          </Link>
          <Link href="/scan" aria-current={pathname === '/scan' ? 'page' : undefined}>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5M7 12h10" />
            </svg>
            {copy.scan}
          </Link>
          <Link href="/statements" aria-current={pathname === '/statements' ? 'page' : undefined}>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6 M9 16h6" />
            </svg>
            {copy.statements}
          </Link>
          <Link href="/profile" aria-current={pathname === '/profile' ? 'page' : undefined}>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="12" cy="8" r="4" />
              <path d="M4 21v-2a8 8 0 0 1 16 0v2" />
            </svg>
            {copy.profile}
          </Link>
        </nav>
      </div>
    </LanguageContext.Provider>
  );
}
