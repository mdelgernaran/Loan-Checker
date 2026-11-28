import type { NextConfig } from 'next';

const backendUrl = (process.env.FASTAPI_BASE_URL ?? 'http://127.0.0.1:8000').replace(/\/+$/, '');

const config: NextConfig = {
  allowedDevOrigins: process.env.NEXT_ALLOWED_DEV_ORIGINS?.split(',').map(host => host.trim()).filter(Boolean),
  experimental: { proxyClientMaxBodySize: '25mb' },
  async rewrites() {
    return ['/api/analyze', '/api/analyze-statement'].map(source => ({
      source,
      destination: `${backendUrl}${source}`,
    }));
  },
};

export default config;
