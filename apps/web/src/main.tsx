import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './app/App.tsx';
import { applyPreferences, usePreferences } from './stores/preferences.ts';
import './styles/index.css';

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
