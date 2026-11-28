import type { Language } from './i18n';

export type ActiveLoan = {
  id: string;
  name: Record<Language, string>;
  outstandingBaht: number;
  nextMonthRepaymentBaht: number;
};

export type LoanDashboard = {
  bankBalanceBaht: number | null;
  activeLoans: ActiveLoan[];
};

export const sampleDashboard: LoanDashboard = {
  bankBalanceBaht: 15000,
  activeLoans: [
    {
      id: 'motorbike',
      name: { en: 'Motorbike loan', th: 'สินเชื่อรถจักรยานยนต์' },
      outstandingBaht: 18000,
      nextMonthRepaymentBaht: 3200,
    },
    {
      id: 'personal',
      name: { en: 'Personal loan', th: 'สินเชื่อส่วนบุคคล' },
      outstandingBaht: 9600,
      nextMonthRepaymentBaht: 2800,
    },
  ],
};
