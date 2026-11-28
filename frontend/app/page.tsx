'use client';

import Link from 'next/link';
import { useLanguage } from '../components/AppShell';
import LoanDashboard from '../components/LoanDashboard';
import { sampleDashboard } from '../lib/dashboard';
import { labels } from '../lib/i18n';

export default function HomePage() {
  const language = useLanguage();
  const copy = labels[language];

  return (
    <>
      <h1>{copy.pageTitle}</h1>
      <p>{copy.sampleDashboard}</p>
      <LoanDashboard data={sampleDashboard} language={language} />
      <Link className="primary-link" href="/scan">{copy.openScan}</Link>
    </>
  );
}
