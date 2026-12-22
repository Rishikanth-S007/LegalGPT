import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import Workspace from './pages/Workspace';

// /local-law is the address the live portfolio already links to, so it stays.
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/local-law" replace />} />
        <Route path="/local-law" element={<Workspace tab="legal" />} />
        <Route path="/scholarship" element={<Workspace tab="scholarship" />} />
        <Route path="*" element={<Navigate to="/local-law" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
