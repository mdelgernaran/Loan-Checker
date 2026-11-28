'use client';

import Link from 'next/link';
import { useLanguage, useProfile } from '../components/AppShell';
import LoanDashboard from '../components/LoanDashboard';
import { sampleDashboard } from '../lib/dashboard';
import { formatStatementDate } from '../lib/profile';
import { labels } from '../lib/i18n';

export default function HomePage() {
  const language = useLanguage();
  const copy = labels[language];

  const { statement } = useProfile();
  const balance = statement?.details.closing_balance_baht;
  const balanceDate = statement?.details.balance_as_of;
  const dashboard = statement ? { ...sampleDashboard, bankBalanceBaht: balance ?? null } : sampleDashboard;

  return (
    <>
      <h1>{copy.pageTitle}</h1>
      <p>{statement ? copy.sampleLoans : copy.sampleDashboard}</p>
      {statement && balanceDate && (
        <p>{statement.sample ? copy.sampleBalanceAsOf : copy.balanceAsOf} {formatStatementDate(balanceDate, language)}</p>
      )}
      <LoanDashboard data={dashboard} language={language} fromStatement={Boolean(statement)} />
      <Link className="primary-link" href="/scan">{copy.openScan}</Link>
    </>
  );
}
