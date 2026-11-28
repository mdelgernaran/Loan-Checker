'use client';

import Link from 'next/link';
import { useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import { useLanguage, useProfile } from '../../components/AppShell';
import { analyzeBankStatement, ApiError } from '../../lib/api';
import { labels } from '../../lib/i18n';
import { formatStatementDate, sampleStatement, type SavedStatement } from '../../lib/profile';

export default function StatementsPage() {
  const language = useLanguage();
  const copy = labels[language];
  const { setStatement } = useProfile();
  const [file, setFile] = useState<File>();
  const [preview, setPreview] = useState<SavedStatement>();
  const [status, setStatus] = useState<'loading' | 'unavailable' | 'error' | 'statementSaved'>();
  const camera = useRef<HTMLInputElement>(null);
  const upload = useRef<HTMLInputElement>(null);
  const loading = status === 'loading';
  const currency = new Intl.NumberFormat(language, { style: 'currency', currency: 'THB' });

  function selectFile(event: ChangeEvent<HTMLInputElement>) {
    const selected = event.currentTarget.files?.[0];
    event.currentTarget.value = '';
    if (selected && selected.size > 0) {
      setFile(selected);
      setPreview(undefined);
      setStatus(undefined);
    }
  }

  async function scanStatement(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || loading) return;
    setStatus('loading');
    setPreview(undefined);
    try {
      setPreview({ details: await analyzeBankStatement(file), sample: false });
      setStatus(undefined);
    } catch (error) {
      setStatus(error instanceof ApiError && [404, 405].includes(error.status) ? 'unavailable' : 'error');
    }
  }

  return (
    <>
      <h1>{copy.statementTitle}</h1>
      <p>{copy.statementHelp}</p>
      <form onSubmit={scanStatement}>
        <input ref={camera} type="file" accept="image/*" capture="environment" onChange={selectFile} disabled={loading} hidden />
        <input ref={upload} type="file" accept="image/*,application/pdf,.pdf" onChange={selectFile} disabled={loading} hidden />
        <div className="photo-actions">
          <button type="button" disabled={loading} onClick={() => camera.current?.click()}>{copy.takePhoto}</button>
          <button type="button" disabled={loading} onClick={() => upload.current?.click()}>{copy.chooseStatement}</button>
        </div>
        <p className="file-status" role="status">
          {file ? <>{copy.selectedFile} <bdi>{file.name}</bdi></> : copy.noFile}
        </p>
        <button type="submit" disabled={!file || loading}>{copy.scanStatement}</button>
        <button type="button" disabled={loading} onClick={() => {
          setPreview({ details: sampleStatement, sample: true });
          setStatus(undefined);
        }}>{copy.sample}</button>
      </form>
      {status && <p role="status">{status === 'unavailable' ? copy.statementUnavailable : copy[status]}</p>}
      {status === 'statementSaved' && <Link href="/profile">{copy.profile}</Link>}
      {preview && (
        <section className="dashboard-card statement-preview" aria-labelledby="statement-review">
          <h2 id="statement-review">{copy.reviewStatement}</h2>
          {preview.sample && <p>{copy.sampleStatement}</p>}
          <dl className="dashboard-amounts">
            <div><dt>{copy.statementBalance}</dt><dd>{currency.format(preview.details.closing_balance_baht)}</dd></div>
            <div><dt>{copy.statementDate}</dt><dd>{formatStatementDate(preview.details.balance_as_of, language)}</dd></div>
            {preview.details.bank_name && <div><dt>{copy.bankName}</dt><dd>{preview.details.bank_name}</dd></div>}
            {preview.details.account_holder && <div><dt>{copy.accountHolder}</dt><dd>{preview.details.account_holder}</dd></div>}
          </dl>
          <button type="button" onClick={() => {
            setStatement(preview);
            setPreview(undefined);
            setFile(undefined);
            setStatus('statementSaved');
          }}>{copy.useBalance}</button>
        </section>
      )}
    </>
  );
}
