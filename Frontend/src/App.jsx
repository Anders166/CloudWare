import { Route, Routes, useLocation } from "react-router-dom";
import Header from "./components/Header";
import Footer from "./components/Footer";
import WhatsAppButton from "./components/WhatsAppButton";
import ChatBot from "./components/ChatBot";
import ProtectedRoute from "./components/auth/ProtectedRoute";
import AdminLayout from "./components/admin/AdminLayout";
import {
  AdminIndex,
  AdminPermissionRoute,
  AdminRoute,
  CustomerPanelRoute,
} from "./components/admin/AdminRoute";
import Index from "./pages/Index";
import Nosotros from "./pages/Nosotros";
import Contacto from "./pages/Contacto";
import NotFound from "./pages/NotFound";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Account from "./pages/Account";
import RecoverPassword from "./pages/RecoverPassword";
import ResetPassword from "./pages/ResetPassword";
import AdminDashboard from "./pages/admin/AdminDashboard";
import AdminRoles from "./pages/admin/AdminRoles";
import AdminUsers from "./pages/admin/AdminUsers";
import AdminOrders from "./pages/admin/AdminOrders";
import AdminSalesReport from "./pages/admin/AdminSalesReport";
import AdminCatalog from "./components/admin/AdminCatalog";
import Products from "./pages/Products";
import ProductDetail from "./pages/ProductDetail";
import Services from "./pages/Services";
import ServiceDetail from "./pages/ServiceDetail";
import ShoppingCart from "./pages/ShoppingCart";
import Checkout from "./pages/Checkout";
import PaymentResult from "./pages/PaymentResult";
import SimulatorPayment from "./pages/SimulatorPayment";

const App = () => {
  const location = useLocation();
  const isAdminSection = location.pathname.startsWith("/admin");

  return (
    <>
      {!isAdminSection && <Header />}
      <Routes>
        <Route path="/admin" element={<AdminRoute />}>
          <Route element={<AdminLayout />}>
            <Route index element={<AdminIndex />} />
            <Route
              path="cuenta"
              element={<CustomerPanelRoute><Account embedded /></CustomerPanelRoute>}
            />
            <Route path="resumen" element={<AdminPermissionRoute permission="dashboard:read"><AdminDashboard /></AdminPermissionRoute>} />
            <Route path="usuarios" element={<AdminPermissionRoute permission="users:read"><AdminUsers /></AdminPermissionRoute>} />
            <Route path="clientes" element={<AdminPermissionRoute permission="clients:read"><AdminCatalog resource="clients" /></AdminPermissionRoute>} />
            <Route path="servicios" element={<AdminPermissionRoute permission="services:read"><AdminCatalog resource="services" /></AdminPermissionRoute>} />
            <Route path="productos" element={<AdminPermissionRoute permission="products:read"><AdminCatalog resource="products" /></AdminPermissionRoute>} />
            <Route path="pedidos" element={<AdminPermissionRoute permission="orders:read"><AdminOrders /></AdminPermissionRoute>} />
            <Route path="reporte-ventas" element={<AdminPermissionRoute permission="reports:read"><AdminSalesReport /></AdminPermissionRoute>} />
            <Route path="roles" element={<AdminPermissionRoute permission="roles:read"><AdminRoles /></AdminPermissionRoute>} />
          </Route>
        </Route>
        <Route path="/" element={<Index />} />
        <Route path="/productos" element={<Products />} />
        <Route path="/productos/:productId" element={<ProductDetail />} />
        <Route path="/servicios" element={<Services />} />
        <Route path="/servicios/:serviceId" element={<ServiceDetail />} />
        <Route path="/carrito" element={<ShoppingCart />} />
        <Route path="/checkout" element={<Checkout />} />
        <Route path="/pago/resultado" element={<PaymentResult />} />
        <Route path="/pago/simular" element={<SimulatorPayment />} />
        <Route path="/nosotros" element={<Nosotros />} />
        <Route path="/contacto" element={<Contacto />} />
        <Route path="/login" element={<Login />} />
        <Route path="/registro" element={<Register />} />
        <Route path="/recuperar-contrasena" element={<RecoverPassword />} />
        <Route path="/restablecer-contrasena" element={<ResetPassword />} />
        <Route path="/cuenta" element={<ProtectedRoute><Account /></ProtectedRoute>} />
        <Route path="*" element={<NotFound />} />
      </Routes>
      {!isAdminSection && <WhatsAppButton />}
      {!isAdminSection && <ChatBot />}
      {!isAdminSection && <Footer />}
    </>
  );
};

export default App;
