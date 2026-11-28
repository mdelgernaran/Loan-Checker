import type { Analysis, LocalizedText } from '../lib/api';
import { labels, type Language } from '../lib/i18n';

function translated(item: LocalizedText, language: Language) {
  return typeof item === 'string' ? item : item[language] ?? <span lang="en">{item.en}</span>;
}

export default function LoanResults({ result, language }: { result: Analysis; language: Language }) {
  const copy = labels[language];
  const currency = new Intl.NumberFormat(language, { style: 'currency', currency: 'THB' });
  const percent = new Intl.NumberFormat(language, { style: 'percent', maximumFractionDigits: 2 });
  const reasons = result.reasons ?? [];
  const options = result.safer_options ?? [];

  return (
    <section id="results" aria-labelledby="results-heading">
      <h2 id="results-heading">{copy.total}</h2>
      <p id="total">{currency.format(result.total_repayment_baht)}</p>
      <p id="verdict" data-level={result.verdict}>{copy[result.verdict]}</p>
      {reasons.length > 0 ? (
        <ul>{reasons.map((item, index) => <li key={index}>{translated(item, language)}</li>)}</ul>
      ) : <p>{copy.noReasons}</p>}
      <p>{copy.rate} {percent.format(result.effective_annual_rate_percent / 100)}</p>
      <h3>{copy.options}</h3>
      {options.length > 0 ? (
        <ul>{options.map((item, index) => <li key={index}>{translated(item, language)}</li>)}</ul>
      ) : <p>{copy.noOptions}</p>}
    </section>
  );
}
