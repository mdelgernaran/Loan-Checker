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
  const dashboard = statement
    ? { ...sampleDashboard, bankBalanceBaht: statement.details.closing_balance_baht }
    : sampleDashboard;

  return (
    <>
      <h1>{copy.pageTitle}</h1>
      <p>{statement ? copy.sampleLoans : copy.sampleDashboard}</p>
      {statement && (
        <p>{statement.sample ? copy.sampleBalanceAsOf : copy.balanceAsOf} {formatStatementDate(statement.details.balance_as_of, language)}</p>
      )}
      <LoanDashboard data={dashboard} language={language} fromStatement={Boolean(statement)} />
      <Link className="primary-link" href="/scan">{copy.openScan}</Link>
    </>
  );
}
