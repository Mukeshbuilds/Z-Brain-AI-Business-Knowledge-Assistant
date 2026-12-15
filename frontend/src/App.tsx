import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ProtectedRoute } from './components/ProtectedRoute';
import { AdminLayout } from './components/AdminLayout';
import { EmployeeLayout } from './components/EmployeeLayout';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { ForgotPasswordPage } from './pages/ForgotPasswordPage';
import { AdminDashboardPage } from './pages/AdminDashboardPage';
import { AdminDocumentsPage } from './pages/AdminDocumentsPage';
import { AdminSettingsPage } from './pages/AdminSettingsPage';
import { EmployeeDashboardPage } from './pages/EmployeeDashboardPage';
import { EmployeeDocumentsPage } from './pages/EmployeeDocumentsPage';
import { EmployeeConversationsPage } from './pages/EmployeeConversationsPage';
import { EmployeeProfilePage } from './pages/EmployeeProfilePage';
import { ChatPage } from './pages/ChatPage';

function RoleRedirect() {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (!user) return <Navigate to="/login" replace />;
  return (
    <Navigate
      to={user.role === 'organization_admin' ? '/admin/dashboard' : '/employee/dashboard'}
      replace
    />
  );
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />

          {/* Organization Admin Portal */}
          <Route element={<ProtectedRoute allowedRole="organization_admin" />}>
            <Route path="/admin" element={<AdminLayout />}>
              <Route index element={<Navigate to="/admin/dashboard" replace />} />
              <Route path="dashboard" element={<AdminDashboardPage />} />
              <Route path="documents" element={<AdminDocumentsPage />} />
              <Route path="departments/:deptCode" element={<AdminDocumentsPage />} />
              <Route path="settings" element={<AdminSettingsPage />} />
              <Route path="profile" element={<EmployeeProfilePage />} />
            </Route>
          </Route>

          {/* Employee Portal */}
          <Route element={<ProtectedRoute allowedRole="employee" />}>
            <Route path="/employee" element={<EmployeeLayout />}>
              <Route index element={<Navigate to="/employee/dashboard" replace />} />
              <Route path="dashboard" element={<EmployeeDashboardPage />} />
              <Route path="chat" element={<ChatPage />} />
              <Route path="documents" element={<EmployeeDocumentsPage />} />
              <Route path="conversations" element={<EmployeeConversationsPage />} />
              <Route path="profile" element={<EmployeeProfilePage />} />
            </Route>
          </Route>

          <Route path="/" element={<RoleRedirect />} />
          <Route path="*" element={<RoleRedirect />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
