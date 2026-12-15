import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './App.tsx';
import './index.css';

const root = document.getElementById('root');
if (root === null) throw new Error('Missing #root element in index.html');

createRoot(root).render(
  <StrictMode>
    <App apiBaseUrl={import.meta.env.VITE_API_BASE_URL ?? undefined} />
  </StrictMode>,
);
