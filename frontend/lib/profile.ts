import type { BankStatement } from './api';
import type { Language } from './i18n';

export type SavedStatement = {
  details: BankStatement;
  sample: boolean;
};

export const sampleStatement: BankStatement = {
  closing_balance_baht: 18000,
  balance_as_of: '2026-11-25',
};

export function formatStatementDate(value: string, language: Language) {
  return new Intl.DateTimeFormat(language, { dateStyle: 'medium', timeZone: 'UTC' }).format(new Date(value));
}
