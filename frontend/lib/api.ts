export type LocalizedText = string | { en: string; th?: string };

export type Analysis = {
  total_repayment_baht: number | null;
  scheduled_repayment_baht?: number | null;
  stated_repayment_baht?: number | null;
  effective_annual_rate_percent: number | null;
  verdict: 'red' | 'amber' | 'green' | null;
  review_required?: boolean;
  warnings?: LocalizedText[];
  reasons?: LocalizedText[];
  safer_options?: LocalizedText[];
};

export class ApiError extends Error {
  constructor(public readonly status: number) {
    super(`Request failed (${status})`);
  }
}

async function requestAnalysis(url: string, init?: RequestInit): Promise<Analysis> {
  const response = await fetch(url, init);
  if (!response.ok) throw new ApiError(response.status);

  const data = await response.json();
  if (!data || (data.verdict !== null && !['red', 'amber', 'green'].includes(data.verdict)) ||
      !validList(data.reasons) || !validList(data.safer_options) || !validList(data.warnings)) {
    throw new Error('Unexpected analysis response');
  }
  return {
    total_repayment_baht: decimal(data.total_repayment_baht),
    scheduled_repayment_baht: decimal(data.scheduled_repayment_baht ?? null),
    stated_repayment_baht: decimal(data.stated_repayment_baht ?? null),
    effective_annual_rate_percent: decimal(data.effective_annual_rate_percent),
    verdict: data.verdict,
    review_required: data.review_required === true,
    reasons: data.reasons,
    safer_options: data.safer_options,
    warnings: data.warnings,
  };
}

function decimal(value: unknown): number | null {
  if (value === null) return null;
  const number = typeof value === 'string' && /^-?\d+(?:\.\d+)?$/.test(value)
    ? Number(value)
    : value;
  if (typeof number !== 'number' || !Number.isFinite(number)) {
    throw new Error('Unexpected decimal value');
  }
  return number;
}

function validList(value: unknown): boolean {
  return value === undefined || (Array.isArray(value) && value.every(item =>
    typeof item === 'string' || (item && typeof item.en === 'string' &&
      (item.th === undefined || typeof item.th === 'string'))
  ));
}

export function analyzeContract(file: File) {
  const body = new FormData();
  body.append('file', file);
  return requestAnalysis('/api/analyze', { method: 'POST', body });
}

export function loadSample() {
  return requestAnalysis('/demo/sample-result.json');
}

export type BankStatement = {
  closing_balance_baht?: number;
  balance_as_of?: string;
  total_income_baht?: number;
  total_spending_baht?: number;
  net_change_baht?: number;
  transactions_found?: number;
  bank_name?: string;
  account_holder?: string;
};

export async function analyzeBankStatement(file: File): Promise<BankStatement> {
  const body = new FormData();
  body.append('file', file);
  const response = await fetch('/api/analyze-statement', { method: 'POST', body });
  if (!response.ok) throw new ApiError(response.status);

  const data: BankStatement | null = await response.json();
  if (!data || ![data.total_income_baht, data.total_spending_baht, data.net_change_baht]
      .every(Number.isFinite) || !Number.isSafeInteger(data.transactions_found) ||
      (data.transactions_found ?? -1) < 0) {
    throw new Error('Unexpected bank statement response');
  }

  const { total_income_baht, total_spending_baht, net_change_baht, transactions_found } = data;
  const statement: BankStatement = {
    total_income_baht, total_spending_baht, net_change_baht, transactions_found,
  };
  if (typeof data.closing_balance_baht === 'number' && Number.isFinite(data.closing_balance_baht) &&
      typeof data.balance_as_of === 'string' && validStatementDate(data.balance_as_of)) {
    statement.closing_balance_baht = data.closing_balance_baht;
    statement.balance_as_of = data.balance_as_of;
  }
  if (typeof data.bank_name === 'string') statement.bank_name = data.bank_name;
  if (typeof data.account_holder === 'string') statement.account_holder = data.account_holder;
  return statement;
}

function validStatementDate(value: string) {
  const date = new Date(value);
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}
