export type LocalizedText = string | { en: string; th?: string };

export type Analysis = {
  total_repayment_baht: number;
  effective_annual_rate_percent: number;
  verdict: 'red' | 'amber' | 'green';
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

  const data: Analysis | null = await response.json();
  if (!data || !Number.isFinite(data.total_repayment_baht) ||
      !Number.isFinite(data.effective_annual_rate_percent) ||
      !['red', 'amber', 'green'].includes(data.verdict) ||
      !validList(data.reasons) || !validList(data.safer_options)) {
    throw new Error('Unexpected analysis response');
  }
  return data;
}

function validList(value: unknown): boolean {
  return value === undefined || (Array.isArray(value) && value.every(item =>
    typeof item === 'string' || (item && typeof item.en === 'string' &&
      (item.th === undefined || typeof item.th === 'string'))
  ));
}

export function analyzeContract(file: File) {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, '') ?? '';
  const body = new FormData();
  body.append('file', file);
  return requestAnalysis(`${baseUrl}/api/analyze`, { method: 'POST', body });
}

export function loadSample() {
  return requestAnalysis('/demo/sample-result.json');
}

export type BankStatement = {
  closing_balance_baht: number;
  balance_as_of: string;
  bank_name?: string;
  account_holder?: string;
};

export async function analyzeBankStatement(file: File): Promise<BankStatement> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, '') ?? '';
  const body = new FormData();
  body.append('file', file);
  const response = await fetch(`${baseUrl}/api/bank-statements/analyze`, { method: 'POST', body });
  if (!response.ok) throw new ApiError(response.status);

  const data: BankStatement | null = await response.json();
  if (!data || !Number.isFinite(data.closing_balance_baht) ||
      typeof data.balance_as_of !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(data.balance_as_of) ||
      !validStatementDate(data.balance_as_of) ||
      (data.bank_name !== undefined && typeof data.bank_name !== 'string') ||
      (data.account_holder !== undefined && typeof data.account_holder !== 'string')) {
    throw new Error('Unexpected bank statement response');
  }
  const { closing_balance_baht, balance_as_of, bank_name, account_holder } = data;
  return { closing_balance_baht, balance_as_of, bank_name, account_holder };
}

function validStatementDate(value: string) {
  const date = new Date(value);
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}
