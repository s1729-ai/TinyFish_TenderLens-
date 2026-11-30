import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { LandingPage } from './pages/LandingPage';
import { AuthPage } from './pages/AuthPage';
import { DashboardPage } from './pages/DashboardPage';
import { TenderDiscoveryPage } from './pages/TenderDiscoveryPage';
import { TenderDetailsPage } from './pages/TenderDetailsPage';
import { DocumentAnalyzerPage } from './pages/DocumentAnalyzerPage';
import { VendorIntelligencePage } from './pages/VendorIntelligencePage';
import { ComplianceCheckerPage } from './pages/ComplianceCheckerPage';
import { TenderComparisonPage } from './pages/TenderComparisonPage';
import { MonitoringPage } from './pages/MonitoringPage';
import { SettingsPage } from './pages/SettingsPage';

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/auth" element={<AuthPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/discover" element={<TenderDiscoveryPage />} />
          <Route path="/tenders/:tenderId" element={<TenderDetailsPage />} />
          <Route path="/analyzer" element={<DocumentAnalyzerPage />} />
          <Route path="/vendors" element={<VendorIntelligencePage />} />
          <Route path="/compliance" element={<ComplianceCheckerPage />} />
          <Route path="/compare" element={<TenderComparisonPage />} />
          <Route path="/monitoring" element={<MonitoringPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
