'use client';

import Link from 'next/link';
import { useLanguage, useProfile } from '../../components/AppShell';
import { labels } from '../../lib/i18n';
import StatementDetails from '../../components/StatementDetails';

export default function ProfilePage() {
  const language = useLanguage();
  const copy = labels[language];
  const { name, setName, statement, setStatement } = useProfile();

  return (
    <>
      <h1>{copy.profile}</h1>
      <p>{copy.sessionProfile}</p>
      <label className="profile-name">
        {copy.displayName}
        <input type="text" autoComplete="name" maxLength={100} value={name ?? statement?.details.account_holder ?? ''}
          onChange={event => setName(event.currentTarget.value)} />
      </label>
      <section className="dashboard-card statement-preview" aria-labelledby="profile-balance">
        <h2 id="profile-balance">{copy.statementDetails}</h2>
        {statement ? (
          <>
            {statement.sample && <p>{copy.sampleStatement}</p>}
            <StatementDetails statement={statement.details} language={language} />
            <button type="button" onClick={() => setStatement(undefined)}>{copy.clearStatement}</button>
          </>
        ) : <p>{copy.noStatement}</p>}
      </section>
      <Link className="primary-link" href="/statements">{copy.statementTitle}</Link>
    </>
  );
}
