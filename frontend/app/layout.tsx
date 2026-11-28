import type { Metadata, Viewport } from 'next';
import type { ReactNode } from 'react';
import AppShell from '../components/AppShell';
import './globals.css';

export const viewport: Viewport = { viewportFit: 'cover' };
export const metadata: Metadata = { title: 'Loan Checker' };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body><AppShell>{children}</AppShell></body>
    </html>
  );
}
