'use client';

import { useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import { analyzeContract, ApiError, loadSample, type Analysis } from '../lib/api';
import { labels } from '../lib/i18n';
import { useLanguage } from './AppShell';
import LoanResults from './LoanResults';

export default function LoanChecker() {
  const language = useLanguage();
  const [file, setFile] = useState<File>();
  const cameraInput = useRef<HTMLInputElement>(null);
  const photoInput = useRef<HTMLInputElement>(null);
  const [result, setResult] = useState<Analysis>();
  const [status, setStatus] = useState<'loading' | 'error' | 'unavailable' | 'sampleLoaded'>();
  const copy = labels[language];
  const loading = status === 'loading';

  function selectPhoto(event: ChangeEvent<HTMLInputElement>) {
    const selected = event.currentTarget.files?.[0];
    event.currentTarget.value = '';
    if (selected && selected.size > 0) {
      setFile(selected);
      setResult(undefined);
      setStatus(undefined);
    }
  }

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
    if (file && !loading) {
      void showAnalysis(() => analyzeContract(file));
    }
  }

  return (
    <>
      <h1>{copy.title}</h1>
      <form onSubmit={handleSubmit}>
        <p className="photo-help">{copy.photo}</p>
        <input ref={cameraInput} type="file" accept="image/*" capture="environment" onChange={selectPhoto} disabled={loading} hidden />
        <input ref={photoInput} type="file" accept="image/*" onChange={selectPhoto} disabled={loading} hidden />
        <div className="photo-actions">
          <button type="button" disabled={loading} onClick={() => cameraInput.current?.click()}>
            {copy.takePhoto}
          </button>
          <button type="button" disabled={loading} onClick={() => photoInput.current?.click()}>
            {copy.choosePhoto}
          </button>
        </div>
        <p className="file-status" role="status">
          {file ? <>{copy.selectedPhoto} <bdi>{file.name}</bdi></> : copy.noPhoto}
        </p>
        <button type="submit" disabled={!file || loading}>{copy.analyze}</button>
        <button type="button" disabled={loading} onClick={() => void showAnalysis(loadSample, true)}>
          {copy.sample}
        </button>
      </form>
      <p role="status">{status && copy[status]}</p>
      {status === 'sampleLoaded' && <a href="/demo/sample-contract.jpg">{copy.viewSample}</a>}
      {result && <LoanResults result={result} language={language} />}
    </>
  );
}
