import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './app/App.tsx';
import { applyPreferences, usePreferences } from './stores/preferences.ts';
import './styles/index.css';

// The API answers one web address, and sign-in fails without a clear reason at the other name.
if (import.meta.env.DEV && window.location.hostname === 'localhost') {
  window.location.hostname = '127.0.0.1';
}

// Apply the saved theme before the first paint, so dark-mode users see no light flash.
const saved = usePreferences.getState();
applyPreferences(saved.theme, saved.reducedMotion);

const root = document.getElementById('root');
if (root === null) throw new Error('Missing #root element in index.html');

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
