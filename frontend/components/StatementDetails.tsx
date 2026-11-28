import type { BankStatement } from '../lib/api';
import { labels, type Language } from '../lib/i18n';
import { formatStatementDate } from '../lib/profile';

export default function StatementDetails({ statement, language }: { statement: BankStatement; language: Language }) {
  const copy = labels[language];
  const currency = new Intl.NumberFormat(language, { style: 'currency', currency: 'THB' });
  const { closing_balance_baht: balance, balance_as_of: date } = statement;
  const amounts = [
    [copy.statementBalance, balance],
    [copy.incomeFound, statement.total_income_baht],
    [copy.spendingFound, statement.total_spending_baht],
    [copy.netChange, statement.net_change_baht],
  ] as const;

  return (
    <>
      {balance === undefined && <p>{copy.noStatementBalance}</p>}
      {statement.transactions_found === 0 && <p>{copy.noTransactions}</p>}
      <dl className="dashboard-amounts">
        {amounts.map(([label, amount]) => amount !== undefined && (
          <div key={label}><dt>{label}</dt><dd>{currency.format(amount)}</dd></div>
        ))}
        {date && <div><dt>{copy.statementDate}</dt><dd>{formatStatementDate(date, language)}</dd></div>}
        {statement.bank_name && <div><dt>{copy.bankName}</dt><dd>{statement.bank_name}</dd></div>}
        {statement.account_holder && <div><dt>{copy.accountHolder}</dt><dd>{statement.account_holder}</dd></div>}
      </dl>
    </>
  );
}
