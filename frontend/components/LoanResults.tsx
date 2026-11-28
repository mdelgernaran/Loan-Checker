import type { Analysis, LocalizedText } from '../lib/api';
import { labels, type Language } from '../lib/i18n';

const verdictSymbols = { red: '!', amber: '?', green: '✓' };

function translated(item: LocalizedText, language: Language) {
  return typeof item === 'string' ? item : item[language] ?? <span lang="en">{item.en}</span>;
}

export default function LoanResults({ result, language }: { result: Analysis; language: Language }) {
  const copy = labels[language];
  const currency = new Intl.NumberFormat(language, { style: 'currency', currency: 'THB' });
  const percent = new Intl.NumberFormat(language, { style: 'percent', maximumFractionDigits: 2 });
  const reasons = result.reasons ?? [];
  const options = result.safer_options ?? [];
  const warnings = result.warnings ?? [];
  const notes = result.verdict ? warnings : [...reasons, ...warnings];
  const total = result.total_repayment_baht ?? result.scheduled_repayment_baht ?? result.stated_repayment_baht ?? null;
  let totalLabel = copy.total;
  if (result.total_repayment_baht === null) {
    if (result.scheduled_repayment_baht != null) totalLabel = copy.scheduledRepayment;
    else if (result.stated_repayment_baht != null) totalLabel = copy.statedRepayment;
  }

  return (
    <section id="results" aria-labelledby="results-heading">
      <h2 id="results-heading">{totalLabel}</h2>
      <p id="total">{total === null ? copy.notAvailable : currency.format(total)}</p>
      {result.verdict ? (
        <section className="verdict-card" data-level={result.verdict} aria-labelledby="verdict">
          <div className="verdict-header">
            <span className="verdict-symbol" aria-hidden="true">{verdictSymbols[result.verdict]}</span>
            <div>
              <h3 id="verdict">{result.review_required ? copy.reviewRequired : copy[result.verdict]}</h3>
              <p>{result.review_required ? copy.reviewRequiredSummary : copy.verdictSummary[result.verdict]}</p>
            </div>
          </div>
          <div className="verdict-explanation">
            <h4>{copy.whyThisRating}</h4>
            {reasons.length > 0 ? (
              <ul>{reasons.map((item, index) => <li key={index}>{translated(item, language)}</li>)}</ul>
            ) : <p>{copy.noReasons}</p>}
          </div>
        </section>
      ) : (
        <section className="verdict-card" data-level="unassessed" aria-labelledby="verdict">
          <div className="verdict-header"><h3 id="verdict">{copy.unassessed}</h3></div>
          <div className="verdict-explanation"><p>{copy.unassessedSummary}</p></div>
        </section>
      )}
      <p>{copy.rate} {result.effective_annual_rate_percent === null
        ? copy.notAvailable : percent.format(result.effective_annual_rate_percent / 100)}</p>
      {notes.length > 0 && (
        <details open={result.review_required || result.verdict === null}>
          <summary>{copy.analysisNotes}</summary>
          <ul>{notes.map((item, index) => <li key={index}>{translated(item, language)}</li>)}</ul>
        </details>
      )}
      <h3>{copy.options}</h3>
      {options.length > 0 ? (
        <ul>{options.map((item, index) => <li key={index}>{translated(item, language)}</li>)}</ul>
      ) : <p>{copy.noOptions}</p>}
    </section>
  );
}
