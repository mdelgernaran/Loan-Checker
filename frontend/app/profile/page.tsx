'use client';

import Link from 'next/link';
import { useLanguage, useProfile } from '../../components/AppShell';
import { labels } from '../../lib/i18n';
import { formatStatementDate } from '../../lib/profile';

export default function ProfilePage() {
  const language = useLanguage();
  const copy = labels[language];
  const { name, setName, statement, setStatement } = useProfile();
  const currency = new Intl.NumberFormat(language, { style: 'currency', currency: 'THB' });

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
        <h2 id="profile-balance">{copy.statementBalance}</h2>
        {statement ? (
          <>
            {statement.sample && <p>{copy.sampleStatement}</p>}
            <dl className="dashboard-amounts">
              <div><dt>{copy.statementBalance}</dt><dd>{currency.format(statement.details.closing_balance_baht)}</dd></div>
              <div><dt>{copy.statementDate}</dt><dd>{formatStatementDate(statement.details.balance_as_of, language)}</dd></div>
              {statement.details.bank_name && <div><dt>{copy.bankName}</dt><dd>{statement.details.bank_name}</dd></div>}
            </dl>
            <button type="button" onClick={() => setStatement(undefined)}>{copy.clearStatement}</button>
          </>
        ) : <p>{copy.noStatement}</p>}
      </section>
      <Link className="primary-link" href="/statements">{copy.statementTitle}</Link>
    </>
  );
}
