import type { CSSProperties } from 'react';
import type { LoanDashboard as DashboardData } from '../lib/dashboard';
import { labels, type Language } from '../lib/i18n';

export default function LoanDashboard({ data, language, fromStatement = false }: { data: DashboardData; language: Language; fromStatement?: boolean }) {
  const copy = labels[language];
  const currency = new Intl.NumberFormat(language, { style: 'currency', currency: 'THB' });
  const repayment = data.activeLoans.reduce((sum, loan) => sum + loan.nextMonthRepaymentBaht, 0);
  const balance = data.bankBalanceBaht;
  const share = balance !== null && balance > 0 ? repayment / balance : null;
  const percent = new Intl.NumberFormat(language, { style: 'percent', maximumFractionDigits: 1 });
  const ringFill = share === null ? 0 : Math.min(share, 1);

  return (
    <div className="loan-dashboard">
      <section className="dashboard-card" aria-labelledby="repayment-heading">
        <h2 id="repayment-heading">{copy.nextMonthRepayment}</h2>
        {share !== null && (
          <div className="repayment-ring" style={{ '--repayment-fill': ringFill * 100 + '%' } as CSSProperties}>
            <div className="repayment-ring-label">
              <strong>{percent.format(share)}</strong>
              <span>{copy.ofBankBalance}</span>
            </div>
          </div>
        )}
        <dl className="dashboard-amounts">
          <div><dt>{copy.nextMonthDue}</dt><dd>{currency.format(repayment)}</dd></div>
          <div><dt>{fromStatement ? copy.statementBalance : copy.bankBalance}</dt><dd>{balance === null ? copy.notAvailable : currency.format(balance)}</dd></div>
          {repayment > 0 && balance !== null && repayment > balance && (
            <div><dt>{copy.repaymentShortfall}</dt><dd>{currency.format(repayment - balance)}</dd></div>
          )}
        </dl>
      </section>

      <section aria-labelledby="active-loans-heading">
        <h2 id="active-loans-heading">{copy.activeLoans}</h2>
        {data.activeLoans.length === 0 ? <p>{copy.noActiveLoans}</p> : (
          <ul className="active-loans">
            {data.activeLoans.map(loan => (
              <li key={loan.id} className="dashboard-card">
                <h3>{loan.name[language]}</h3>
                <dl className="dashboard-amounts">
                  <div><dt>{copy.outstanding}</dt><dd>{currency.format(loan.outstandingBaht)}</dd></div>
                  <div><dt>{copy.nextMonthDue}</dt><dd>{currency.format(loan.nextMonthRepaymentBaht)}</dd></div>
                </dl>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
