// Post-deploy check. Use the visitor's public client and timeout, never curator
// credentials. Do not print response bodies, public keys or archive content.
import { readFileSync } from 'node:fs';
import { JSDOM } from './dom-tests/node_modules/jsdom/lib/api.js';

const site = new URL('../museum-static/', import.meta.url);
const read = path => readFileSync(new URL(path, site), 'utf8');
const dom = new JSDOM(read('index.html'), {
  url: process.env.MUSEUM_PUBLIC_URL,
  runScripts: 'outside-only',
});
const { window } = dom;
let outcome = 'no visitor request';
try {
  window.eval(read('admin/cms-config.js'));
  const { url, publishableKey } = window.IDP_CMS_CONFIG;
  if (!/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(url) ||
      !/^sb_publishable_[A-Za-z0-9_-]+$/.test(publishableKey)) {
    throw new Error('Missing or invalid public Museum configuration');
  }
  // Native fetch expects a Node AbortSignal, including on timeout.
  window.AbortController = AbortController;
  window.fetch = async (input, options) => {
    const endpoint = new URL(input);
    if (endpoint.origin !== url || endpoint.pathname !== '/rest/v1/museum_publications' ||
        options.headers.apikey !== publishableKey) {
      throw new Error('Unexpected public Museum endpoint');
    }
    outcome = 'network error or visitor timeout';
    const origin = window.location.origin;
    const response = await fetch(endpoint, {
      headers: { apikey: publishableKey, Origin: origin },
      signal: options.signal, cache: 'no-store', redirect: 'error',
    });
    outcome = 'HTTP ' + response.status;
    if (response.ok && !['*', origin].includes(response.headers.get('access-control-allow-origin'))) {
      outcome = 'origin not allowed';
      throw new Error(outcome);
    }
    return response;
  };
  window.eval(read('admin/public-overlay.js'));
  await window.IDP_CMS_PUBLIC_READY;
  if (window.IDP_CMS_PUBLIC_STATUS !== 'loaded') {
    throw new Error('Museum visitor check failed (' + outcome +
      '). Check editorial project status and the public publication/withdrawal read.');
  }
  console.log('Museum visitor publication and withdrawal check passed.');
} finally {
  window.close();
}
