'use client';

import Link from 'next/link';
import { useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import { analyzeContract, ApiError, loadSample, type Analysis } from '../lib/api';
import { labels } from '../lib/i18n';
import { useLanguage } from './AppShell';
import LoanResults from './LoanResults';

export default function LoanChecker() {
  const language = useLanguage();
  const [file, setFile] = useState<File>();
  const cameraInput = useRef<HTMLInputElement>(null);
  const contractInput = useRef<HTMLInputElement>(null);
  const [result, setResult] = useState<Analysis>();
  const [status, setStatus] = useState<'loading' | 'error' | 'unavailable' | 'unsupportedContract' | 'unreadableContract' | 'sampleLoaded'>();
  const copy = labels[language];
  const loading = status === 'loading';

  function selectContract(event: ChangeEvent<HTMLInputElement>) {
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
      if (!sample && error instanceof ApiError) {
        if (error.status === 400) {
          setStatus('unsupportedContract');
          return;
        }
        if (error.status === 422) {
          setStatus('unreadableContract');
          return;
        }
        if ([404, 405].includes(error.status) || error.status >= 500) {
          setStatus('unavailable');
          return;
        }
      }
      setStatus('error');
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
      <p><Link href="/statements">{copy.scanBankStatementLink}</Link></p>
      <form onSubmit={handleSubmit}>
        <p className="photo-help">{copy.contractHelp}</p>
        <input ref={cameraInput} type="file" accept="image/*" capture="environment" onChange={selectContract} disabled={loading} hidden />
        <input ref={contractInput} type="file" accept=".docx,.jpg,.jpeg,.png,.webp,.bmp" onChange={selectContract} disabled={loading} hidden />
        <div className="photo-actions">
          <button type="button" disabled={loading} onClick={() => cameraInput.current?.click()}>
            {copy.takePhoto}
          </button>
          <button type="button" disabled={loading} onClick={() => contractInput.current?.click()}>
            {copy.chooseContract}
          </button>
        </div>
        <p className="file-status" role="status">
          {file ? <>{copy.selectedFile} <bdi>{file.name}</bdi></> : copy.noFile}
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
