'use client';

import { useState, type FormEvent } from 'react';
import { analyzeContract, ApiError, loadSample, type Analysis } from '../lib/api';
import { labels, type Language } from '../lib/i18n';
import LoanResults from './LoanResults';

export default function LoanChecker() {
  const [language, setLanguage] = useState<Language>('en');
  const [result, setResult] = useState<Analysis>();
  const [status, setStatus] = useState<'loading' | 'error' | 'unavailable' | 'sampleLoaded'>();
  const copy = labels[language];
  const loading = status === 'loading';

  async function showAnalysis(getResult: () => Promise<Analysis>, sample = false) {
    setResult(undefined);
    setStatus('loading');
    try {
      setResult(await getResult());
      setStatus(sample ? 'sampleLoaded' : undefined);
    } catch (error) {
      setStatus(!sample && error instanceof ApiError && [404, 405].includes(error.status)
        ? 'unavailable'
        : 'error');
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const file = new FormData(event.currentTarget).get('file');
    if (file instanceof File && file.size > 0) {
      void showAnalysis(() => analyzeContract(file));
    }
  }

  return (
    <main lang={language}>
      <nav aria-label={copy.language}>
        <button type="button" lang="en" aria-pressed={language === 'en'} onClick={() => setLanguage('en')}>
          English
        </button>
        <button type="button" lang="th" aria-pressed={language === 'th'} onClick={() => setLanguage('th')}>
          ไทย
        </button>
      </nav>
      <h1>{copy.title}</h1>
      <form onSubmit={handleSubmit}>
        <label htmlFor="contract">{copy.photo}</label>
        <input id="contract" name="file" type="file" accept="image/*" capture="environment" required disabled={loading} />
        <button type="submit" disabled={loading}>{copy.analyze}</button>
        <button type="button" disabled={loading} onClick={() => void showAnalysis(loadSample, true)}>
          {copy.sample}
        </button>
      </form>
      <p role="status">{status && copy[status]}</p>
      {status === 'sampleLoaded' && <a href="/demo/sample-contract.jpg">{copy.viewSample}</a>}
      {result && <LoanResults result={result} language={language} />}
    </main>
  );
}
